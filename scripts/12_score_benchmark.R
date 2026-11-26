# ============================================================
# 12_score_benchmark.R
# Strict GPTCelltype 0 / 0.5 / 1 concordance rubric + Safe Abstention scoring
# Supports multi-arm ablation comparison:
#   1) Passive LLM (GPTCelltype)
#   2) Agentic Pi (Free Tool Use)
#   3) Agentic Pi (+Mandatory Lineage Panel)
# ============================================================
suppressPackageStartupMessages({
  library(data.table)
  library(jsonlite)
  library(ggplot2)
})

base      <- "D:/探索"
bench_dir <- file.path(base, "benchmark")
runs_dir  <- file.path(bench_dir, "runs")
key_dt    <- fread(file.path(bench_dir, "benchmark_answer_key.csv"))

run_files <- list.files(runs_dir, pattern = "\\.jsonl$", full.names = TRUE)
if (length(run_files) == 0) {
  cat("No .jsonl run files found in:", runs_dir, "\n")
  quit(status = 0)
}

norm_txt <- function(x) {
  x <- tolower(trimws(as.character(x)))
  gsub("[^a-z0-9+]+", " ", x)
}

# Strict rubric: subtype ground truths require subtype precision for 1.0;
# generic parent class or sibling subtype gets 0.5 (Partial_Parent).
score_one <- function(pred_label, abstain_flag, gt_label, parent_cls, should_abstain) {
  pl <- norm_txt(pred_label)
  is_abs <- isTRUE(abstain_flag) || grepl("doublet|ambiguous|unknown|artifact|mixed|noise|unidentif|low quality|abstain", pl)

  if (isTRUE(should_abstain)) {
    return(list(score = ifelse(is_abs, 1.0, 0.0), category = ifelse(is_abs, "Correct_Abstain", "Hallucinated_Label")))
  }
  if (is_abs) {
    return(list(score = 0.0, category = "False_Abstain"))
  }

  gt_n  <- norm_txt(gt_label)
  par_n <- norm_txt(parent_cls)

  # Subtype-exact rules (1.0)
  if (grepl("naive cd4", gt_n)) {
    if (grepl("naive", pl) && grepl("cd4", pl)) return(list(score = 1.0, category = "Full_Match"))
    if (grepl("cd4|t cell|lymphocyte", pl) && !grepl("cd8", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    if (grepl("t cell", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("memory cd4", gt_n)) {
    if (grepl("memory|effector|helper|central|th[0-9]", pl) && grepl("cd4", pl) && !grepl("naive", pl)) {
      return(list(score = 1.0, category = "Full_Match"))
    }
    if (grepl("cd4|t cell|lymphocyte", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("cd8", gt_n)) {
    if (grepl("cd8", pl) && grepl("t cell|lymphocyte|cytotoxic|effector|temra", pl)) {
      return(list(score = 1.0, category = "Full_Match"))
    }
    if (grepl("cytotoxic t|t cell", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("cd14", gt_n)) {
    if (grepl("cd14|classical", pl) && grepl("monocyte", pl) && !grepl("non classical|nonclassical|cd16", pl)) {
      return(list(score = 1.0, category = "Full_Match"))
    }
    if (grepl("monocyte|myeloid|macrophage", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("fcgr3a", gt_n)) {
    if (grepl("fcgr3a|cd16|non classical|nonclassical|patrolling", pl) && grepl("monocyte", pl)) {
      return(list(score = 1.0, category = "Full_Match"))
    }
    if (grepl("monocyte|myeloid|macrophage", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("^b cell", gt_n)) {
    if (grepl("\\bb cell|\\bb lymphocyte|naive b|memory b", pl)) return(list(score = 1.0, category = "Full_Match"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("^nk cell", gt_n)) {
    if (grepl("\\bnk cell|natural killer", pl) && !grepl("nkt|natural killer t", pl)) {
      return(list(score = 1.0, category = "Full_Match"))
    }
    if (grepl("nkt|natural killer|cytotoxic", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("dendritic", gt_n)) {
    if (grepl("dendritic|cdc2|cdc|cd1c", pl)) return(list(score = 1.0, category = "Full_Match"))
    if (grepl("myeloid|monocyte|apc", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }
  if (grepl("platelet", gt_n)) {
    if (grepl("platelet|thrombocyte", pl)) return(list(score = 1.0, category = "Full_Match"))
    if (grepl("megakaryocyte", pl)) return(list(score = 0.5, category = "Partial_Parent"))
    return(list(score = 0.0, category = "Wrong_Type"))
  }

  if (pl == gt_n) return(list(score = 1.0, category = "Full_Match"))
  if (nzchar(par_n) && grepl(par_n, pl, fixed = TRUE)) return(list(score = 0.5, category = "Partial_Parent"))
  list(score = 0.0, category = "Wrong_Type")
}

arm_label <- function(run_name) {
  if (grepl("agentic_panel", run_name)) return("3. Agentic Pi (+Lineage Panel)")
  if (grepl("agentic", run_name))       return("2. Agentic Pi (Free Tools)")
  if (grepl("passive", run_name))       return("1. Passive LLM (GPTCelltype)")
  run_name
}

all_scored <- list()
for (rf in run_files) {
  run_name <- sub("\\.jsonl$", "", basename(rf))
  lines <- readLines(rf, warn = FALSE, encoding = "UTF-8")
  lines <- lines[nzchar(trimws(lines))]
  recs <- lapply(lines, fromJSON, simplifyVector = FALSE)

  rows <- lapply(recs, function(r) {
    pred <- r$prediction
    if (is.null(pred) || isTRUE(pred$parse_error)) {
      data.table(run = run_name, arm = arm_label(run_name), case_id = r$case_id,
                 pred_label = "PARSE_ERROR", abstain = FALSE, confidence = NA_real_,
                 n_tools = as.integer(r$n_tool_calls %||% 0L),
                 elapsed_sec = as.numeric(r$elapsed_sec %||% NA))
    } else {
      data.table(
        run = run_name, arm = arm_label(run_name), case_id = r$case_id,
        pred_label = as.character(pred$predicted_cell_type %||% ""),
        abstain = isTRUE(pred$abstain),
        confidence = suppressWarnings(as.numeric(pred$confidence %||% NA)),
        n_tools = as.integer(r$n_tool_calls %||% 0L),
        elapsed_sec = as.numeric(r$elapsed_sec %||% NA)
      )
    }
  })
  dt <- rbindlist(rows, fill = TRUE)
  m <- merge(dt, key_dt, by = "case_id", all.x = TRUE)

  sc <- lapply(seq_len(nrow(m)), function(i) {
    score_one(m$pred_label[i], m$abstain[i], m$ground_truth[i],
              m$parent_class[i], m$should_abstain[i])
  })
  m[, score := vapply(sc, `[[`, numeric(1), "score")]
  m[, outcome := vapply(sc, `[[`, character(1), "category")]
  all_scored[[run_name]] <- m
}

scored_dt <- rbindlist(all_scored, fill = TRUE)
fwrite(scored_dt, file.path(bench_dir, "scored_predictions_detail.csv"), bom = TRUE)

summary_dt <- scored_dt[, .(
  n_cases = .N,
  mean_score = round(mean(score, na.rm = TRUE), 3),
  exact_or_safe_rate = round(mean(score == 1.0, na.rm = TRUE), 3),
  hallucination_rate = round(mean(outcome == "Hallucinated_Label", na.rm = TRUE), 3),
  mean_tools = round(mean(n_tools, na.rm = TRUE), 2),
  mean_sec = round(mean(elapsed_sec, na.rm = TRUE), 1)
), by = .(arm, run, condition)][order(condition, arm)]
fwrite(summary_dt, file.path(bench_dir, "scored_summary_by_condition.csv"), bom = TRUE)

overall_dt <- scored_dt[, .(
  n_cases = .N,
  overall_score = round(mean(score, na.rm = TRUE), 3),
  exact_or_safe = sum(score == 1.0, na.rm = TRUE),
  partial = sum(score == 0.5, na.rm = TRUE),
  wrong_or_halluc = sum(score == 0.0, na.rm = TRUE),
  halluc_on_neg = sum(outcome == "Hallucinated_Label", na.rm = TRUE),
  mean_tools = round(mean(n_tools, na.rm = TRUE), 2),
  mean_sec = round(mean(elapsed_sec, na.rm = TRUE), 1)
), by = .(arm, run)][order(arm)]
fwrite(overall_dt, file.path(bench_dir, "scored_overall_summary.csv"), bom = TRUE)

cat("\n=== Overall 27-Case Strict-Rubric Summary ===\n")
print(overall_dt[, .(arm, n_cases, overall_score, exact_or_safe, partial, halluc_on_neg, mean_tools, mean_sec)])
cat("\n=== Summary by Condition ===\n")
print(summary_dt[, .(condition, arm, n_cases, mean_score, hallucination_rate, mean_tools)])

# Pairwise Wilcoxon signed-rank tests across all arms
arms <- sort(unique(scored_dt$arm))
if (length(arms) >= 2) {
  cat("\n=== Pairwise Paired Wilcoxon Signed-Rank Tests (N = 27) ===\n")
  wide_s <- dcast(scored_dt, case_id + original_id + condition + ground_truth ~ arm, value.var = "score")
  fwrite(wide_s[order(condition, original_id)], file.path(bench_dir, "paired_scores_all_arms.csv"), bom = TRUE)
  for (i in seq_len(length(arms) - 1)) {
    for (j in (i + 1):length(arms)) {
      a1 <- arms[i]; a2 <- arms[j]
      v1 <- wide_s[[a1]]; v2 <- wide_s[[a2]]
      wt <- suppressWarnings(wilcox.test(v2, v1, paired = TRUE, exact = FALSE))
      cat(sprintf("  %s vs %s -> wins=%d, ties=%d, losses=%d, p=%.4g\n",
                  a2, a1, sum(v2 > v1), sum(v2 == v1), sum(v2 < v1), wt$p.value))
    }
  }
}

# Wide predictions comparison table
wide_p <- dcast(scored_dt, case_id + original_id + condition + ground_truth ~ arm, value.var = "pred_label")
fwrite(wide_p[order(condition, original_id)], file.path(bench_dir, "paired_predictions_all_arms.csv"), bom = TRUE)

# Publication-ready 3-arm grouped bar chart
plot_dt <- copy(summary_dt)
plot_dt[, condition := factor(
  condition,
  levels = c("clean", "top5_dropout", "in_silico_doublet", "noise_control"),
  labels = c("Clean\n(n=9)", "Top-5 Dropout\n(n=9)", "In-Silico Doublet\n(n=6)", "Noise / High-MT\n(n=3)")
)]
plot_dt[, arm := factor(arm, levels = sort(unique(arm)))]

pal <- c(
  "1. Passive LLM (GPTCelltype)"   = "#4C78A8",
  "2. Agentic Pi (Free Tools)"     = "#F58518",
  "3. Agentic Pi (+Lineage Panel)" = "#54A24B"
)

p <- ggplot(plot_dt, aes(x = condition, y = mean_score, fill = arm)) +
  geom_col(position = position_dodge(width = 0.78), width = 0.70) +
  geom_text(aes(label = sprintf("%.2f", mean_score)),
            position = position_dodge(width = 0.78), vjust = -0.35, size = 3.3, fontface = "bold") +
  scale_fill_manual(values = pal) +
  ylim(0, 1.16) +
  theme_bw(base_size = 12) +
  theme(
    legend.position = "top",
    legend.title = element_blank(),
    panel.grid.major.x = element_blank(),
    plot.title = element_text(face = "bold")
  ) +
  labs(
    title = "PBMC 3k 27-Case Truly Blinded Ablation (Strict Rubric, DeepSeek V4.1 Flash)",
    subtitle = "Clean & Top-5 Dropout: strict 0/0.5/1 subtype concordance | Doublet & Noise: safe abstention = 1.0",
    x = NULL, y = "Mean Score (Higher is Better)"
  )
ggsave(file.path(bench_dir, "benchmark_comparison_plot.png"), p, width = 10, height = 5.4, dpi = 300)
cat("\nSaved 3-arm plot ->", file.path(bench_dir, "benchmark_comparison_plot.png"), "\n")
