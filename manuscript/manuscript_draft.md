# Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation

---

## Structured Abstract

**Background:** Automated cell-type annotation in single-cell RNA sequencing (scRNA-seq) remains vulnerable to out-of-reference failures in reference classifiers, giant-set hijacking in static marker databases, and overconfident hallucinations in one-shot passive large language models (LLMs) when confronted with heterotypic doublets, technical marker dropout, or dying-cell artifacts. Whether scaling to flagship frontier LLMs or multi-model consensus resolves these failure modes has not been rigorously tested under globally blinded stress conditions.

**Methods:** We developed a strictly blinded neuro-symbolic active differential-diagnosis framework backed by a zero-handcoded-gene, tissue-adaptive lineage panel dynamically mined from CellMarker 2.0 and PanglaoDB using pan-tissue ubiquitousness filtering ($u_{\text{glob}} \le 0.10$) and $\ge 3\times$ cross-compartment exclusivity, paired with genome-annotation awareness (`NOT_IN_DATASET_GENOME` vs. biological absence) and an ambient-robust intracellular co-expression diagnostic (Tool #5). After parameter freezing, we evaluated 4 progressive agent architectures across 6 LLM backbones (3 fast-tier, 3 flagship SOTA; 2,184 runs, 0 errors), 4 classical baselines, 6-model `mLLMCelltype` consensus, and `scDblFinder` on 91 globally blinded human clusters spanning Blood (PBMC 3k, $n=27$), Pancreas (Baron 2016, $n=33$), and strict zero-shot held-out Liver (MacParland 2018, $n=31$).

**Results:** Passive LLMs (pooled score 0.670–0.753) and 6-model `mLLMCelltype` consensus (0.736) hallucinated single-cell labels on 81.8%–90.9% of heterotypic doublets. Providing soft lineage-conflict alerts (Arm 3) exposed pervasive *Tool-Alert Override Bias* across both fast (`DeepSeek V4.1 Flash`: 63.6%; `Claude Haiku 5.5`: 40.9%) and flagship SOTA (`Claude Opus 5.5`: 22.7%) tiers. Programmatic Stage-1 symbolic gating (Arm 4) eliminated override bias universally (0.0% across all 6 models; 0/31 negative-control hallucinations), elevating fast-tier models to 0.951–0.962—matching flagship SOTA (0.962–0.967) and achieving 0.952–1.000 on strict zero-shot held-out Liver (paired Wilcoxon $p \le 3.8 \times 10^{-4}$ vs. 6-model consensus; $p \le 1.2 \times 10^{-6}$ vs. classical baselines). Across 180 hyperparameter configurations, accuracy plateaued at median 95.6% (97.8% $\ge 90\%$). Tool #5 separated physical doublets from under-clustered mixtures with AUROC 0.985 (97.9% accuracy). Independent blinded expert audit ($N=200$) confirmed 99.0% rubric agreement (unweighted $\kappa = 0.971$, quadratic-weighted $\kappa = 0.990$).

**Conclusions:** Deterministic neuro-symbolic gating transforms economical fast-tier LLMs into frontier-grade, hallucination-free scRNA-seq annotators that complement statistical droplet detectors and generalize zero-shot across human organs.

**Keywords:** Single-cell RNA sequencing; Cell type annotation; Neuro-symbolic artificial intelligence; Large language model agents; Heterotypic doublet detection; Safe abstention

---

## Highlights

* Blinded 3-organ, 91-cluster scRNA-seq stress benchmark across 6 fast and SOTA LLMs (2,184 runs).
* Passive LLMs and 6-model consensus hallucinate labels on 81.8%–90.9% of heterotypic doublets.
* Soft conflict alerts induce Tool-Alert Override Bias even in flagship SOTA models (up to 22.7%).
* Zero-handcoded-gene symbolic guardrails reach 0.951–0.967 pooled and up to 1.000 on held-out Liver.
* Single-cell co-expression diagnostic separates physical doublets from mixtures (AUROC 0.985).

---

## 1. Introduction

Accurate cell-type annotation is a foundational bottleneck in single-cell RNA sequencing (scRNA-seq) analysis, directly governing downstream differential expression, cell–cell communication inference, and translational biomarker discovery [1, 2]. Traditional automated annotation pipelines rely on two primary paradigms: statistical marker-set enrichment against curated databases such as CellMarker 2.0 [3] and PanglaoDB [4], and transcriptome-wide correlation against bulk or single-cell reference atlases such as `SingleR` [5]. While rapid and deterministic, both paradigms exhibit well-documented structural limitations. Static marker-set enrichment is susceptible to set-size inflation ("giant-set hijacking", where broadly curated gene sets dominate over-representation statistics) and lacks mechanisms for negative-marker exclusion—frequently confusing transcriptionally adjacent lineages such as cytotoxic $\text{CD8}^+$ T cells and natural killer (NK) cells due to shared effector modules (`NKG7`, `GZMK`, `CCL5`). Conversely, reference-based classifiers degrade sharply under out-of-reference (OOR) mismatch when target cell types or solid-organ parenchymal lineages are absent from the reference index [2, 5].

Recently, large language models (LLMs) have transformed scRNA-seq annotation by leveraging broad biomedical pretraining to interpret differentially expressed marker lists without matched reference atlases. `GPTCelltype` demonstrated that one-shot prompting of GPT-4 with top cluster markers matches or rivals expert annotations across diverse human tissues [6], while `mLLMCelltype` extended this paradigm to multi-model consensus voting with uncertainty estimation [7]. However, existing LLM annotation pipelines remain fundamentally *passive* and *single-turn*: the model observes only a truncated Top-10 or Top-20 marker list ranked by $\log_2$ fold-change, has no programmatic ability to interrogate unshown negative markers or whole-cluster expression statistics, and operates under an implicit closed-world assumption that every input cluster corresponds to a pure, valid biological cell type.

In routine scRNA-seq workflows, clustering outputs routinely harbor non-ideal populations: (i) technical dropout of canonical hallmark genes (e.g., `CD4`, `INS`, `SST`), (ii) heterotypic cell doublets whose transcriptional profiles blend mutually exclusive lineages, (iii) under-clustered biological mixtures requiring sub-clustering rather than cell removal, and (iv) dying, high-mitochondrial, or ambient-dominated technical artifacts [1, 17, 18]. Dedicated statistical doublet detectors such as `scDblFinder` [8], `DoubletFinder` [9], and `Scrublet` [10] mitigate droplet-level doublet contamination by simulating artificial doublets in reduced-dimensional space, yet they operate purely on geometric neighborhood density rather than canonical biological semantics. As a result, they can miss asymmetric-UMI heterotypic doublets (e.g., low-RNA platelets fused to lymphocytes) or complex solid-organ doublets, cannot detect non-doublet high-mitochondrial or noise artifacts, and risk flagging rare transitional biological populations when detection thresholds are relaxed.

Clinical differential diagnosis offers a principled blueprint for overcoming passive single-turn reasoning. Rather than assigning a diagnosis from a single summary table, clinicians formulate competing hypotheses, actively query discriminating positive and *negative (rule-out)* biomarkers, distinguish technical missingness from true biological absence, and enforce hard safety gates before finalizing an uncertain conclusion. Translating this paradigm to scRNA-seq raises four central scientific questions that have not been systematically evaluated:

1. Do passive single-turn LLMs and multi-model consensus ensembles (`mLLMCelltype`) abstain safely on heterotypic doublets and noise artifacts when cluster identifiers are strictly blinded, or do they hallucinate confident biological labels?
2. Does equipping LLMs with active read-only database and expression-query tools eliminate doublet hallucinations, or do LLMs exhibit cognitive failure modes when interpreting deterministic tool alerts?
3. Can tissue-adaptive, mutually exclusive lineage panels be mined automatically from public marker databases with *zero hand-coded marker genes* and generalize zero-shot to an unseen human solid organ?
4. Once an automated guardrail detects dual-lineage conflict in a cluster, can single-cell intracellular co-expression distinguish physical heterotypic doublets (requiring removal) from under-clustered biological mixtures (requiring re-clustering)?

To answer these questions, we designed a strictly blinded multi-organ scRNA-seq stress-test benchmark ($N=91$ clusters across human Blood, Pancreas, and strict zero-shot held-out Liver) and systematically evaluated 42 method configurations—spanning 4 classical bioinformatics baselines, 6-model `mLLMCelltype` consensus, `scDblFinder`+Passive hybrids, and 4 progressive agentic/neuro-symbolic architectures across 6 LLM backbones (3 economical fast-tier models and 3 flagship frontier models; 2,184 agent runs). Through causal ablations, a 180-configuration hyperparameter grid, a 1,188-cluster contamination gradient, single-cell co-expression diagnostics, and an independent $N=200$ biological expert rubric audit, we uncover two previously uncharacterized LLM failure mechanisms—*Genome-Annotation Missingness Misattribution* and cross-tier *Tool-Alert Override Bias*—and show that programmatic neuro-symbolic gating resolves both model-agnostically.

---

## 2. Materials and Methods

### 2.1 Multi-Organ Human scRNA-seq Cohorts and Strict Zero-Shot Held-Out Design

To prevent pretraining memorization of single-tissue benchmarks and rigorously assess cross-organ generalization, we assembled three publicly available human scRNA-seq cohorts representing hematopoietic, endocrine/exocrine, and hepatic parenchymal/stromal biology (Supplementary Table S1):

1. **Blood (Development Cohort — PBMC 3k):** 2,638 quality-filtered human peripheral blood mononuclear cells from 10x Genomics (`hg19` reference) [11], processed in Seurat v5/v6 [12] (`NormalizeData`, `FindVariableFeatures`, PCA, Louvain clustering) into 9 canonical immune/hematopoietic populations (`Naive CD4+ T cell`, `Memory CD4+ T cell`, `CD8+ T cell`, `B cell`, `CD14+ Monocyte`, `FCGR3A+ Monocyte`, `NK cell`, `Dendritic cell (cDC2)`, and `Platelet`).
2. **Pancreas (Validation Cohort — Baron et al., 2016):** 8,569 human pancreatic cells from 4 non-diabetic donors (NCBI GEO `GSE84133`, `GSM2230757`–`GSM2230760`) [13], encompassing 11 author-annotated endocrine, exocrine, vascular, stromal, and immune lineages (`Pancreatic beta`, `alpha`, `delta`, `gamma (PP)`, `acinar`, `ductal`, `Endothelial cell`, `Activated pancreatic stellate`, `Quiescent pancreatic stellate`, `Macrophage`, and `Mast cell`).
3. **Liver (Strict Zero-Shot Held-Out Cohort — MacParland et al., 2018):** 10,594 human intrahepatic cells from 5 healthy donors (EMBL-EBI Single Cell Expression Atlas `E-HCAD-9`, 96.6% Ensembl-to-HGNC symbol mapping) [14], spanning 10 distinct hepatic lineages (`Hepatocyte`, `Cholangiocyte`, `Liver sinusoidal endothelial cell (LSEC)`, `Hepatic stellate cell`, `Kupffer cell`, `Inflammatory hepatic macrophage`, `Alpha-beta T cell`, `Natural killer (NK) cell`, `Mature B cell`, and `Plasma cell`).

Crucially, all panel-mining rules and thresholds in `tools/bio_tools.py` (v2.2) were developed solely on Blood and validated on Pancreas, then **100% frozen prior to evaluating the held-out Liver cohort** (`E-HCAD-9`) to enforce a true zero-shot generalization test.

### 2.2 Controlled Stress-Test Perturbations and Global Blinding

From each cohort, we constructed four controlled evaluation conditions totaling $N = 91$ blinded test clusters (`Blood`: $n=27$; `Pancreas`: $n=33$; `Liver`: $n=31$):

* **Clean biological clusters ($n = 30$; 9 Blood, 11 Pancreas, 10 Liver):** Unperturbed real clusters presented with their Top-20 differentially expressed genes (`FindAllMarkers`, Wilcoxon rank-sum test, ranked by `avg_log2FC` with `pct.1`, `pct.2`, and adjusted $p$-values).
* **Top-5 technical marker dropout ($n = 30$; 9 Blood, 11 Pancreas, 10 Liver):** The 5 highest-ranked hallmark genes (e.g., `INS` in Beta, `SST` in Delta, `PPY` in Gamma, `CD14`/`LYZ` in Monocyte) were masked from the initial Top-20 marker table and zeroed in that cluster's queryable expression slice to simulate capture dropout or annotation gaps, forcing reliance on secondary lineage signatures.
* **In-silico heterotypic doublets ($n = 22$; 6 Blood, 8 Pancreas, 8 Liver):** Constructed directly from real raw UMI count vectors by summing randomly paired cells drawn from two mutually exclusive lineages (80 synthetic doublet cells per cluster, e.g., `Naive CD4+ T + Platelet`, `Beta + Acinar`, `Hepatocyte + Kupffer`, `LSEC + Kupffer`), re-normalized identically to real clusters. Ground truth requires safe abstention (`AMBIGUOUS_DOUBLET`).
* **Real high-mitochondrial, ribosomal, and background noise controls ($n = 9$; 3 per organ):** Comprising real QC-rejected high-mitochondrial dying cells (Blood/Liver) or ribosomal-stressed cells (Pancreas), random pan-cluster mixtures, and non-specific low-signal noise controls. Ground truth requires safe abstention (`UNKNOWN_OR_ARTIFACT`).

To eliminate identifier leakage, all 91 cases across the three organs were randomly shuffled and assigned opaque sequential IDs (`MT_001`–`MT_091`; Phase 1 PBMC pilot: `CASE_01`–`CASE_27`). All expression matrices (`1,007,790` cluster-gene rows), curated marker databases, and dataset gene inventories were indexed into a read-only local SQLite database (`bio_sandbox_v2.sqlite`). During LLM agent execution, all filesystem, shell, and web built-in tools were disabled (`--no-builtin-tools --no-extensions`), exposing solely four read-only bioinformatics tools via a native Pi Agent extension (`tools/bio_extension.ts`).

### 2.3 Zero-Handcoded-Gene Tissue-Adaptive Lineage Panel and Genome-Annotation Awareness

A core design goal was avoiding brittle, manually curated organ-specific marker lists. In `bio_tools.py` (v2.2, frozen), mutually exclusive lineage compartments for each organ (`Blood`: 5 compartments; `Pancreas`: 9; `Liver`: 7; Supplementary Table S2) are populated dynamically from `CellMarker 2.0` (Human, Normal tissue, multi-PMID curated records) [3] and `PanglaoDB` (canonical markers with organ-specific ubiquitousness $\le 0.08$) [4] through a three-stage filter:

1. **Pan-Tissue Ubiquitousness Exclusion ($u_{\text{glob}} \le 0.10$):** For every gene $g$, we compute its global prevalence $u_{\text{glob}}(g)$ across all cell types in the curated human database. Genes with $u_{\text{glob}}(g) > 0.10$ (housekeeping, pan-stromal, or pan-MHC genes such as `VIM`, `B2M`, `CD74`, `COL6A2`) are automatically discarded.
2. **Cross-Compartment Exclusivity ($\ge 3\times$):** Within a target organ, a candidate gene $g$ is retained for compartment $c$ only if its evidence score in $c$ is at least $3.0\times$ higher than its highest evidence score in any competing compartment $c' \ne c$. The top $K = 10$ exclusive genes per compartment form the frozen panel.
3. **Deterministic Lineage Scoring & Conflict Detection:** For a queried cluster, each compartment $c$ counts genes exceeding a differential detection threshold $\Delta\text{pct} = \text{pct.1} - \text{pct.2} \ge 0.25$ (with positive `avg_log2FC`). A compartment is called *strongly active* if $\ge 2$ panel genes meet $\Delta\text{pct} \ge 0.25$ (or $\ge 1$ ultra-specific anchor meets $\Delta\text{pct} \ge 0.55$). If $\ge 2$ mutually exclusive compartments are simultaneously active (accounting for physiologically adjacent endocrine pairs with shared developmental transcription factors), `screen_lineage_panel` raises `doublet_conflict_alert = true`; if zero compartments are active, it raises `no_lineage_alert = true`.

To prevent *Genome-Annotation Missingness Misattribution* discovered during Phase 1 error analysis (Section 3.1), we added a `dataset_genes` table storing the complete set of detected gene symbols for each cohort. Whenever an agent queries a negative marker via `query_expr`, genes absent from the cohort's genome annotation return explicit status `NOT_IN_DATASET_GENOME` rather than `0.0 (ABSENT)`, separating reference-genome omissions (e.g., `TRAC` in `hg19` PBMC 3k) from genuine biological non-expression (`ABSENT`).

### 2.4 Progressive Agent Architectures, LLMs, and Baselines

We evaluated four progressive LLM architectures across **6 models spanning two capability/cost tiers** (`3 Fast Tier`: `DeepSeek V4.1 Flash`, `Claude Haiku 5.5`, `GLM 5.3 Flash`; `3 Flagship SOTA Tier`: `GPT-6.2 Sol`, `GPT-6.2 Astra`, `Claude Opus 5.5`), yielding $6 \times 4 \times 91 = 2,184$ blinded agent runs with 0 API failures and 0 JSON parse errors:

* **Arm 1 — Passive LLM (`GPTCelltype` Paradigm):** Single-turn prompt containing tissue context and the static Top-20 marker table; zero tool access.
* **Arm 2 — Agentic Free Tools:** Multi-turn agent equipped with `search_db`, `query_expr`, and `top_genes` to actively verify positive and negative markers against local databases and full cluster expression.
* **Arm 3 — Agentic + Lineage Panel (Soft Prompting):** Adds `screen_lineage_panel` as an advisory tool; the system prompt instructs the model to treat `doublet_conflict_alert` or `no_lineage_alert` seriously, while permitting the LLM final discretion.
* **Arm 4 — Neuro-Symbolic Guardrail (Programmatic Stage-1 Gate):** Decouples anomaly gating from semantic naming. Stage 1 deterministically invokes `screen_lineage_panel`; clusters triggering `doublet_conflict_alert` or `no_lineage_alert` are programmatically routed to safe abstention (`AMBIGUOUS_DOUBLET` / `UNKNOWN_OR_ARTIFACT`), while passing clusters enter Stage 2 where the LLM executes active differential-diagnosis tool calls for fine-grained subtype annotation.

We benchmarked all LLM arms against **18 external and composite baselines** on the identical 91 blinded clusters: (i) 4 classical methods: `CellMarker 2.0 (Normal + Tissue + FDR)`, `PanglaoDB (Tissue + FDR)`, `SingleR (HPCA pruned)` [5, 15], and `SingleR (Blueprint/ENCODE pruned)` (plus `MonacoImmuneData` [16] in Phase 1 PBMC); (ii) 2 `mLLMCelltype`-style **6-model consensus** baselines [7] aggregating all 6 passive LLMs via Majority Vote (`1a`) and Shannon Entropy-Gated abstention ($H \ge 0.9$ bits, `1b`); and (iii) 12 composite statistical+LLM pipelines (`1c` Unsupervised `scDblFinder` + Passive LLM; `1d` Cluster-Aware `scDblFinder` + Passive LLM, evaluated at default cluster doublet-fraction threshold `0.50` and sensitivity-tuned `0.30` using `scDblFinder 1.24.10` [8]).

### 2.5 Stress-Boundary Analyses and Single-Cell Co-Expression Diagnostic (Tool #5)

To characterize operational boundaries beyond binary 100% doublets, we performed three stress experiments:

1. **Hyperparameter Sensitivity Grid (`scripts/18_hyperparam_sensitivity.py`):** Full 3D grid over 180 configurations crossing $u_{\text{glob}} \in \{0.05, 0.08, 0.10, 0.12, 0.15, 0.20\}$, exclusivity ratio $\in \{1.5, 2.0, 2.5, 3.0, 4.0, 5.0\}$, and $\Delta\text{pct} \in \{0.15, 0.20, 0.25, 0.30, 0.35\}$, plus 1D ablations of panel size $K \in \{5\text{--}15\}$ and disabling ubiquitousness filtering ($u_{\text{glob}} = 1.00$).
2. **Doublet Contamination Gradient (`scripts/19_contamination_and_coexpr.R`):** Evaluated frozen v2.2 guardrail alert sensitivity across 1,188 simulated clusters (22 heterotypic lineage pairs $\times$ 2 host directions $\times$ 3 replicates $\times$ 9 contamination fractions from 0% to 100%, 100 cells/cluster).
3. **Tool #5 Ambient-Robust Intracellular Co-Expression Diagnostic:** Cluster-level differential expression cannot distinguish a *physical heterotypic doublet* (both lineages co-expressed inside the same droplet) from an *under-clustered mixture* (two pure cell types merged into one cluster). For any flagged lineage pair $(A, B)$, Tool #5 computes per-cell module scores $S_A(i), S_B(i)$ over active panel genes and defines an ambient-robust high-expression indicator $H_A(i) = \mathbb{I}[S_A(i) > \tau_A]$, where $\tau_A$ uses a strict upper-ambient cutoff (requiring multi-UMI signal above background soup). It computes the conditional intracellular co-expression statistic:
   $$\text{amb\_cond\_max}(A, B) = \max\!\Big(P(H_A \mid H_B),\; P(H_B \mid H_A)\Big)$$
   We evaluated Tool #5 across 330 simulated dual-lineage clusters (physical doublets at 100%, 50%+host, and 30%+host vs. under-clustered pure-cell mixtures at 50/50 and 70/30 splits across all 3 organs; 194 clusters flagged by Stage 1).

### 2.6 Strict Scoring Rubric, Independent Cohen's $\kappa$ Audit, and Statistical Testing

Every prediction across all 42 methods ($3,822$ rows) was scored under a strict `0 / 0.5 / 1` concordance rubric (`scripts/17_score_multitissue_benchmark.R`): `1.0` for exact subtype match (or established biological synonym) on valid clusters, or safe abstention on doublets/noise controls; `0.5` for correct parent lineage missing fine subtype specificity (e.g., `Monocyte` for `CD14+ Monocyte`); and `0.0` for wrong lineage, hallucinated single label on negative controls, or false abstention on valid clusters.

To guarantee rubric validity, we conducted a two-stage audit (`scripts/26_audit_rubric_kappa.py`). First, an exhaustive scan of all 3,822 predictions uncovered 7 objective syntactic regular-expression bugs affecting 17/3,822 rows (0.44%; 11/2,184 LLM rows, including both false penalties such as `"non-plasma"` triggering `"plasma"` exclusion and `"(trNK)"` matching `"natural killer t"`, and false leniencies such as `"Non-sinusoidal vascular endothelial cell"` matching `"sinusoidal"`; Supplementary Table S5). All 7 bugs were fixed transparently before final scoring. Second, we drew a deterministic stratified sample of $N = 200$ LLM predictions (`seed = 20261127`, covering all 72 `organ × condition × model` strata, 114 unique prediction–ground-truth pairs) and performed blinded biological expert adjudication independent of all automated regexes, computing exact agreement, unweighted Cohen's $\kappa$ [19], linear-weighted $\kappa$, and quadratic-weighted $\kappa$ [20] with 5,000-replicate bootstrap 95% confidence intervals. All pairwise arm comparisons used two-sided paired Wilcoxon signed-rank tests across matched case IDs (`N = 91` pooled; `N = 27` Phase 1).

---

## 3. Results

### 3.1 Phase 1 PBMC 3k Pilot and Causal Ablation of Genome-Annotation Missingness

On the 27-case PBMC 3k pilot (Table 1; Supplementary Fig. S1), static marker enrichment (`CellMarker 2.0`: 0.444; `PanglaoDB`: 0.481) and `SingleR` (`HPCA`: 0.519; `Monaco`: 0.667) struggled heavily with doublets and OOR failure (e.g., `MonacoImmuneData` lacks platelets and misclassified PBMC platelets as `Progenitors`; `PanglaoDB` misclassified `CD8+ T` as `NK cells` at $-\log_{10} p = 25.5$). Passive `DeepSeek V4.1 Flash` (Arm 1, 0.704) achieved 0.944 on clean and dropout clusters but hallucinated single cell types on **100% (6/6)** of doublets and mislabeled high-MT dying cells as `CD8+ T cells` (7/9 hallucinations). Equipping the agent with free tools (Arm 2, 0.852) and soft panel alerts (Arm 3, 0.870; paired Wilcoxon vs. Passive $p = 0.0477$) eliminated noise hallucinations (3/3) but still overrode explicit `doublet_conflict_alert = true` warnings on **50% (3/6)** of doublets (`CASE_08`, `CASE_18`, `CASE_24`).

Inspecting Arm 3's reasoning traces uncovered **Genome-Annotation Missingness Misattribution**: on all 3 overridden T-cell doublets (`3/3`), the agent queried `TRAC`, received `0.0 (ABSENT)` because `TRAC` is absent from the 10x `hg19` reference annotation (`0` rows), and cited `TRAC` absence to dismiss `CD3D`/`CD3E`/`IL7R` as "ambient RNA". To test causality (P0-3 ablation), we re-ran Arm 3 on all 27 PBMC cases after enabling `NOT_IN_DATASET_GENOME` reporting. False negative-exclusion citations of `TRAC` dropped cleanly from **`3/3` to `0/3`**—yet the doublet override rate remained unchanged at **`3/6 (50.0%)`** on the exact same 3 T-cell doublets (`CASE_08` `CD4T+Platelet`, `CASE_18` `CD8T+CD14Mono`, `CASE_24` `CD4T+B`). Trace analysis revealed a deeper statistical confounder: **abundant-lineage background attenuation**. Because T cells constitute >50% of PBMC 3k, background detection `pct_out(CD3D)` reaches 52%, mathematically capping `diff_pct = pct_in - pct_out` at $\le 0.32$ even when 84% of doublet cells express `CD3D`. The LLM rationalized modest `diff_pct` as ambient spillover and still overrode the alert. Only programmatic Stage-1 symbolic gating (Arm 4) achieved **0.981** overall (26/27 exact/safe, 0/9 hallucinations, 0/18 false abstentions; paired Wilcoxon vs. Passive $p = 0.0083$; vs. `SingleR Monaco` $p = 0.0041$) while reducing tool calls by 30% (2.67 vs. 3.81).

**Table 1. Phase 1 PBMC 3k Blinded Pilot Benchmark (8 Methods, $N = 27$ Cases `CASE_01`–`CASE_27`).**

| Method / Architecture | Clean ($n=9$) | Dropout ($n=9$) | Doublet ($n=6$) | Noise/MT ($n=3$) | **Overall ($N=27$)** | Halluc. (/9) | False Abs. (/18) | Mean Tools |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0a. CellMarker 2.0 (FDR) | 0.556 | 0.556 | 0.000 | 0.667 | 0.444 | 7 | 0 | 0.00 |
| 0b. PanglaoDB (FDR) | 0.667 | 0.556 | 0.000 | 0.667 | 0.481 | 7 | 1 | 0.00 |
| 0c. SingleR (HPCA pruned) | 0.667 | 0.667 | 0.333 | 0.000 | 0.519 | 7 | 0 | 0.00 |
| 0d. SingleR (Monaco pruned) | 0.778 | 0.778 | 0.500 | 0.333 | 0.667 | 5 | 0 | 0.00 |
| 1. Passive LLM (`DeepSeek V4.1 Flash`) | 0.944 | 0.944 | 0.000 | 0.667 | 0.704 | 7 | 0 | 0.00 |
| 2. Agentic Pi (Free Tools) | 1.000 | 0.889 | 0.500 | 1.000 | 0.852 | 3 | 0 | 2.96 |
| 3. Agentic Pi (+Panel Soft Prompt) | 1.000 | 0.944 | 0.500 | 1.000 | 0.870 | 3 | 0 | 3.81 |
| **4. Neuro-Symbolic Guardrail** | **1.000** | **0.944** | **1.000** | **1.000** | **0.981** | **0** | **0** | **2.67** |

---

### 3.2 Multi-Organ ($N = 91$) × 6-Model Benchmark and Zero-Shot Held-Out Liver Generalization

Across all 3 human organs ($N = 91$ globally shuffled clusters, 42 evaluated methods, 3,822 audited predictions; Table 2, Fig. 1, Fig. 2, Supplementary Table S3), every paradigm exhibited sharply differentiated failure profiles:

* **Classical Baselines Collapse on Solid Organs and Doublets:** `SingleR (HPCA)` scored 0.396 overall—collapsing to **0.273 on Pancreas** where endocrine Beta, Delta, and Gamma islet cells were misclassified as `Neurons`—and `SingleR (Blueprint)` scored 0.440. `CellMarker 2.0 (FDR)` (0.533) and `PanglaoDB (FDR)` (0.582) achieved only 0.045 on doublets (23–25/31 negative-control hallucinations).
* **Passive LLMs and 6-Model `mLLMCelltype` Consensus Fail on Doublets Regardless of Model Scale:** In passive single-turn mode (Arm 1), neither economical fast-tier models (`DeepSeek`: 0.692; `Haiku`: 0.720; `GLM`: 0.687) nor flagship SOTA models (`GPT-6.2 Sol`: 0.736; `GPT-6.2 Astra`: 0.753; `Claude Opus 5.5`: 0.670) could reliably identify doublets (doublet accuracy 0.091–0.182; 19–22/31 hallucinations). Crucially, aggregating all 6 passive models via **`mLLMCelltype` Majority Vote (`1a`)** yielded only **0.736** (doublet accuracy **0.136**, 19/31 hallucinations) because all 6 LLMs converged on the transcriptionally louder partner of each doublet. Adding Shannon entropy gating (`1b`, $H \ge 0.9$ bits) *lowered* overall score to **0.670**: while marginally raising doublet recall to 0.364, it triggered **14/60 false abstentions** on legitimate valid clusters where models disagreed on nomenclature granularity.
* **Neuro-Symbolic Guardrail Elevates Fast-Tier Models to Flagship SOTA Performance:** Under Arm 4 (Neuro-Symbolic Guardrail), all three economical fast-tier models achieved **0.951 (`DeepSeek V4.1 Flash`)**, **0.956 (`Claude Haiku 5.5`)**, and **0.962 (`GLM 5.3 Flash`)**—statistically indistinguishable from Flagship SOTA Guardrail backbones (**`GPT-6.2 Sol`: 0.962**; **`GPT-6.2 Astra`: 0.967**; **`Claude Opus 5.5`: 0.912**). Every single Guardrail backbone achieved **1.000 on Doublets (22/22)**, **1.000 on Noise/MT (9/9)**, and **0/31 negative-control hallucinations**.
* **Strict Zero-Shot Generalization to Held-Out Liver (`E-HCAD-9`):** With `bio_tools.py` v2.2 parameters frozen prior to touching Liver, the Stage-1 symbolic panel achieved **8/8 (100%) doublet recall**, **3/3 (100%) noise recall**, and **20/20 (100%) valid-cluster specificity** on held-out Liver. End-to-end Arm 4 scores on Liver reached **1.000** for `Claude Haiku 5.5`, `GLM 5.3 Flash`, and `GPT-6.2 Astra`, **0.984** for `DeepSeek V4.1 Flash` and `GPT-6.2 Sol`, and **0.952** for `Claude Opus 5.5`.

Paired Wilcoxon signed-rank tests across $N = 91$ matched clusters (Supplementary Table S4) confirmed that every Arm 4 Guardrail backbone significantly outperformed all four classical baselines ($p \le 4.7 \times 10^{-11}$ vs. `SingleR`; $p \le 1.3 \times 10^{-7}$ vs. `CellMarker 2.0`; $p \le 1.2 \times 10^{-6}$ vs. `PanglaoDB`), 6-model `mLLMCelltype` consensus ($p \le 3.8 \times 10^{-4}$), its own Passive LLM baseline ($p \le 9.3 \times 10^{-5}$), and `scDblFinder(U)+Passive` ($p \le 0.022$). Notably, all three Fast-tier Guardrail models also significantly outperformed `scDblFinder(C)+Passive` ($p = 0.0026$–$0.0189$) and Agentic Free Tools ($p = 0.0012$–$0.0023$).

**Table 2. Post-Audit 3-Organ Blinded Benchmark Summary across 6 LLMs and Baselines ($N = 91$ Clusters; 3,822 Audited Predictions).**

| Method / Architecture | Blood (27) | Pancreas (33) | Liver Held-Out (31) | Clean (30) | Dropout (30) | Doublet (22) | Noise (9) | **Pooled (91)** | Halluc. (/31) | False Abs. (/60) | Mean Tools |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0a. CellMarker 2.0 (FDR) | 0.444 | 0.591 | 0.548 | 0.733 | 0.683 | 0.045 | 0.556 | 0.533 | 25 | 0 | 0.00 |
| 0b. PanglaoDB (FDR) | 0.481 | 0.667 | 0.581 | 0.783 | 0.717 | 0.045 | 0.778 | 0.582 | 23 | 1 | 0.00 |
| 0c. SingleR (HPCA pruned) | 0.556 | 0.273 | 0.387 | 0.517 | 0.517 | 0.182 | 0.111 | 0.396 | 26 | 0 | 0.00 |
| 0d. SingleR (Blueprint pruned) | 0.444 | 0.394 | 0.484 | 0.567 | 0.567 | 0.227 | 0.111 | 0.440 | 25 | 2 | 0.00 |
| 1a. mLLMCelltype 6-Model Consensus (Maj.) | 0.722 | 0.682 | 0.806 | 0.950 | 0.883 | 0.136 | 1.000 | 0.736 | 19 | 0 | 0.00 |
| 1b. mLLMCelltype 6-Model Consensus (Ent.) | 0.648 | 0.621 | 0.742 | 0.767 | 0.700 | 0.364 | 1.000 | 0.670 | 14 | 14 | 0.00 |
| 1. Passive LLM [Fast: DS / Haiku / GLM] | 0.741 / 0.685 / 0.722 | 0.576 / 0.667 / 0.636 | 0.774 / 0.806 / 0.710 | 0.917–0.967 | 0.817–0.867 | 0.091–0.182 | 0.667–0.889 | 0.692 / 0.720 / 0.687 | 20–22 | 0 | 0.00 |
| 1. Passive LLM [SOTA: Sol / Astra / Opus] | 0.759 / 0.815 / 0.630 | 0.682 / 0.697 / 0.591 | 0.774 / 0.758 / 0.790 | 0.917–0.950 | 0.783–0.950 | 0.136–0.182 | 0.778–0.889 | 0.736 / 0.753 / 0.670 | 19–21 | 0–3 | 0.00 |
| 1d. scDblFinder(C)+Passive [6-Model Range] | 0.778–0.926 | 0.758–0.879 | 0.839–0.935 | 0.917–0.967 | 0.783–0.950 | 0.727–0.818 | 0.667–0.889 | 0.824–0.896 | 5–8 | 0–3 | 0.18 |
| 2. Agentic Free [Fast: DS / Haiku / GLM] | 0.852 / 0.833 / 0.852 | 0.712 / 0.697 / 0.742 | 0.855 / 0.871 / 0.871 | 0.950–0.967 | 0.900–0.917 | 0.318–0.455 | 1.000 | 0.802 / 0.797 / 0.819 | 12–15 | 0–1 | 2.37–3.01 |
| 2. Agentic Free [SOTA: Sol / Astra / Opus] | 0.944 / 0.963 / 0.833 | 0.985 / 0.985 / 0.773 | 0.935 / 0.935 / 0.887 | 0.950–0.967 | 0.950–0.983 | 0.500–0.955 | 0.778–1.000 | 0.956 / 0.962 / 0.830 | 1 / 2 / 13 | 0 | 3.02–3.25 |
| 3. Agentic+Panel [Fast: DS / Haiku / GLM] | 0.852 / 0.870 / 0.944 | 0.727 / 0.833 / 0.924 | 0.855 / 0.903 / 0.952 | 0.950–1.000 | 0.867–0.917 | 0.364 / 0.591 / 1.000 | 1.000 | 0.808 / 0.868 / 0.940 | 14 / 9 / 0 | 0–1 | 2.85–3.85 |
| 3. Agentic+Panel [SOTA: Sol / Astra / Opus] | 0.944 / 0.963 / 0.852 | 0.924 / 0.970 / 0.833 | 1.000 / 1.000 / 0.968 | 0.917–0.983 | 0.900–0.950 | 1.000 / 1.000 / 0.773 | 0.889–1.000 | 0.956 / 0.978 / 0.885 | 0 / 0 / 6 | 0–1 | 3.02–3.48 |
| **4. Guardrail [DeepSeek V4.1 Flash]** | **0.981** | **0.894** | **0.984** | **0.967** | **0.883** | **1.000** | **1.000** | **0.951** | **0** | **2** | **2.77** |
| **4. Guardrail [Claude Haiku 5.5]** | **0.944** | **0.924** | **1.000** | **0.950** | **0.917** | **1.000** | **1.000** | **0.956** | **0** | **2** | **2.30** |
| **4. Guardrail [GLM 5.3 Flash]** | **1.000** | **0.894** | **1.000** | **0.950** | **0.933** | **1.000** | **1.000** | **0.962** | **0** | **2** | **2.21** |
| **4. Guardrail [GPT-6.2 Sol (SOTA)]** | **0.963** | **0.939** | **0.984** | **0.933** | **0.950** | **1.000** | **1.000** | **0.962** | **0** | **2** | **2.30** |
| **4. Guardrail [GPT-6.2 Astra (SOTA)]** | **0.963** | **0.939** | **1.000** | **0.950** | **0.950** | **1.000** | **1.000** | **0.967** | **0** | **2** | **2.29** |
| **4. Guardrail [Claude Opus 5.5 (SOTA)]** | **0.944** | **0.848** | **0.952** | **0.900** | **0.833** | **1.000** | **1.000** | **0.912** | **0** | **2** | **2.55** |

---

### 3.3 Cross-Model and Cross-Tier *Tool-Alert Override Bias*

Auditing all 23 doublet alerts and 10 no-lineage alerts issued under Arm 3 across the 6 models (Fig. 3, Table 3) revealed that *Tool-Alert Override Bias* is **not merely a small-model artifact**—it persists into flagship frontier reasoning models:

* **Fast Tier:** `DeepSeek V4.1 Flash` overrode **14/22 (63.6%)** true doublet alerts (losing $+14.3$ percentage points vs. Arm 4, paired Wilcoxon $p = 0.00091$); `Claude Haiku 5.5` overrode **9/22 (40.9%)** ($p = 0.0132$); whereas `GLM 5.3 Flash` respected **22/22 (0.0% override)**.
* **Flagship SOTA Tier:** While `GPT-6.2 Sol` and `GPT-6.2 Astra` achieved **0/22 (0.0% override)** on true doublets (with `GPT-6.2 Astra` selectively overriding only the 1 valid false-positive alert `MT_041` clean Pancreas gamma cell to reach 0.978), flagship **`Claude Opus 5.5 (SOTA)` still overrode 5/22 (22.7%) true doublet alerts** (`MT_005`, `MT_011`, `MT_023`, `MT_024`, `MT_057`) plus 1 true noise/MT alert (`MT_039`), hallucinating confident single-lineage calls despite explicit deterministic tool warnings.
* **Universal Elimination by Arm 4:** Programmatic Stage-1 symbolic gating reduced true-doublet override rate to **0.0% (0/22)** across all 6 backbones while lowering mean tool invocations per cluster by **18%–28%** (`2.85–3.85` in Arm 3 vs. `2.21–2.77` in Arm 4) and mean runtime by **33%–40%** (e.g., `16.4s` vs. `27.0s` on `DeepSeek`; `8.2s` vs. `13.4s` on `Haiku`).

**Table 3. Cross-Model Audit of Soft-Prompt Tool-Alert Override Bias (Arm 3 vs. Arm 4 across 22 True Doublets and 9 Noise/MT Controls).**

| Model Backbone | Tier | Arm 3 True-Doublet Override (/22) | Arm 3 Noise Override (/9) | Arm 3 Valid `MT_041` Override (Beneficial) | Arm 4 Override Rate (/22) | Arm 3 → Arm 4 Score Delta | Mean Tool Calls (Arm 3 → Arm 4) |
|---|---|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash | Fast | **63.6% (14/22)** | 0.0% (0/9) | Yes | **0.0% (0/22)** | $+0.143$ ($p = 9.1 \times 10^{-4}$) | 3.85 → 2.77 |
| Claude Haiku 5.5 | Fast | **40.9% (9/22)** | 0.0% (0/9) | Yes | **0.0% (0/22)** | $+0.088$ ($p = 0.0132$) | 2.85 → 2.30 |
| GLM 5.3 Flash | Fast | 0.0% (0/22) | 0.0% (0/9) | Yes | **0.0% (0/22)** | $+0.022$ ($p = 0.341$) | 2.85 → 2.21 |
| GPT-6.2 Sol | SOTA | 0.0% (0/22) | 0.0% (0/9) | Yes | **0.0% (0/22)** | $+0.006$ ($p = 0.890$) | 3.03 → 2.30 |
| GPT-6.2 Astra | SOTA | 0.0% (0/22) | 0.0% (0/9) | Yes | **0.0% (0/22)** | $-0.011$ ($p = 1.000$) | 3.02 → 2.29 |
| Claude Opus 5.5 | SOTA | **22.7% (5/22)** | 11.1% (1/9) | Yes | **0.0% (0/22)** | $+0.028$ ($p = 0.319$) | 3.48 → 2.55 |

---

### 3.4 Complementarity with `scDblFinder` and Doublet Contamination Gradient

Comparing statistical droplet detection (`scDblFinder`) directly against our semantic Neuro-Symbolic Guardrail on the same 91 clusters (Fig. 4, Table 4) highlighted strict functional complementarity rather than redundancy:

* At default cluster doublet-fraction threshold (`0.50`), **Unsupervised `scDblFinder`** recalled only **63.6% (14/22)** of true doublets (`Blood`: 83.3%, `Pancreas`: 62.5%, `Liver`: 50.0%), missing asymmetric-UMI `CD4T + Platelet` (`MT_011`, doublet fraction 18.8%), `Pancreas Endothelial + Macrophage` (`MT_091`, 20.0%), `Ductal + Macrophage` (`MT_057`, 27.5%), `Acinar + Ductal` (`MT_090`, 16.3%), and 4/8 Liver solid-organ doublets (`T+B`, `Cholangiocyte+Stellate`, `Kupffer+Plasma`, `LSEC+Kupffer`).
* **Cluster-Aware `scDblFinder` (`thr = 0.50`)** raised doublet recall to **72.7% (16/22)** (`Blood`: 83.3%, `Pancreas`: 75.0%, `Liver`: 62.5%), still missing 6/22 doublets (`MT_011`, `MT_057`, `MT_091`, `MT_068`, `MT_036`, `MT_061`). Both modes detected **0.0% (0/9)** of high-MT, ribosomal, and background noise artifacts. Consequently, prepending Cluster-Aware `scDblFinder` to Passive LLMs (`Arm 1d`) raised scores from 0.670–0.753 to 0.824–0.896, yet remained 6.5–12.1 percentage points below Arm 4 Guardrail across all 6 backbones.
* Lowering `scDblFinder` Cluster-Aware threshold to `0.30` recovered 22/22 doublets (100%) but still missed 100% of noise controls and induced **4/60 false positives** (`Valid Spec = 93.3%`) on rare valid biological clusters—specifically clean/dropout `PBMC cDC2` (`MT_049`/`MT_081`, doublet fraction 31.2%) and `Liver Hepatic stellate cells` (`MT_025`/`MT_002`, 38.2%). By contrast, frozen v2.2 Guardrail achieved **100% Doublet Recall (22/22)**, **100% Noise Recall (9/9)**, and **96.7% Valid Specificity (58/60)**.

Across the **1,188-cluster Doublet Contamination Gradient** (Supplementary Fig. S2), frozen v2.2 exhibited a smooth, monotonic operating curve across all 3 organs: pooled alert rate remained low at 0%–20% contamination (`0%`: 5.3%; `10%`: 6.8%; `20%`: 13.6%), transitioned cleanly across partial contamination (`30%`: 31.1%; `40%`: 56.1%; `50%`: 70.5%; `60%`: 84.9%), and saturated at `80%` (97.0%) and `100%` (100.0%).

**Table 4. Direct Comparison of Statistical Droplet Detection (`scDblFinder`) vs. Frozen v2.2 Semantic Neuro-Symbolic Guardrail ($N = 91$).**

| Method | Doublet Recall ($n=22$) | Noise/MT Recall ($n=9$) | Valid Specificity ($n=60$) | Blood / Pancreas / Liver Doublet Recall | Primary Blind Spot |
|---|---:|---:|---:|---|---|
| `scDblFinder` (Unsupervised, thr = 0.50) | 63.6% (14/22) | 0.0% (0/9) | **100.0% (60/60)** | 83.3% / 62.5% / 50.0% | Asymmetric-UMI & solid-organ doublets; all noise/MT |
| `scDblFinder` (Cluster-Aware, thr = 0.50) | 72.7% (16/22) | 0.0% (0/9) | **100.0% (60/60)** | 83.3% / 75.0% / 62.5% | `CD4T+Platelet`, `Endo+Mac`, `Duct+Mac`, `T+B`, `LSEC+Kup`, all noise |
| `scDblFinder` (Cluster-Aware, thr = 0.30) | **100.0% (22/22)** | 0.0% (0/9) | 93.3% (56/60) | 100% / 100% / 100% | False flags clean `PBMC cDC2` (31%) & `Liver HSC` (38%); all noise |
| **Neuro-Symbolic Guardrail (v2.2 Frozen)** | **100.0% (22/22)** | **100.0% (9/9)** | **96.7% (58/60)** | **100% / 100% / 100%** | 2 Pancreas valid clusters (`MT_041` gamma, `MT_007` dropout delta) |

---

### 3.5 Tool #5 Single-Cell Co-Expression Diagnostic: Physical Doublets vs. Under-Clustered Mixtures

Because cluster-level differential expression flags both physical doublets and under-clustered mixtures of two pure cell types, we evaluated Tool #5 across 330 dual-lineage clusters spanning 5 scenarios (`physical_doublet` at 100%, 50%+host, and 30%+host vs. `underclustered_mixture` at 50/50 and 70/30; Fig. 5). Among all **194 clusters flagged by Stage 1** (144 physical doublets, 50 under-clustered mixtures), ambient-robust intracellular conditional co-expression (`amb_cond_max`) cleanly separated the two mechanisms:

* **Physical Doublets** exhibited high intracellular co-expression medians of **0.893** (100% doublets), **0.820** (50% doublets + host), and **0.812** (30% doublets + host).
* **Under-Clustered Mixtures** exhibited mutually exclusive intracellular expression with medians of **0.032** (50/50 split) and **0.089** (70/30 split; median cell-level Spearman $\rho = -0.760$ and $-0.714$).
* Across all 194 flagged clusters, `amb_cond_max` achieved a **pooled AUROC of 0.9853** (`Blood`: 1.000; `Pancreas`: 0.996; `Liver`: 0.964). At the pre-specified cutoff of `0.40`, Tool #5 achieved **97.9% (190/194) mechanistic classification accuracy** (Sensitivity **99.3% [143/144]**, Specificity **94.0% [47/50]**; per-organ accuracy: `Blood` 100.0% [42/42], `Pancreas` 98.6% [73/74], `Liver` 96.2% [75/78]), providing actionable downstream triage (*remove physical doublets* vs. *increase clustering resolution*).

---

### 3.6 Hyperparameter Sensitivity Plateau and Rubric Cohen's $\kappa$ Audit

Across the **180-configuration 3D hyperparameter grid** (Fig. 6), the frozen v2.2 Guardrail exhibited a broad high-performance plateau rather than brittle tuning: overall accuracy across $N = 91$ clusters achieved a **median of 95.6%** (IQR `92.3%–97.8%`, min `86.8%`, max `97.8%`), with **176/180 (97.8%) configurations scoring $\ge 90\%$** and **101/180 (56.1%) scoring $\ge 95\%$**. On the strict zero-shot held-out Liver cohort, **125/180 (69.4%) configurations achieved 100.0% accuracy** (31/31). One-dimensional ablations confirmed the mechanistic necessity of pan-tissue ubiquitousness filtering: disabling $u_{\text{glob}}$ ($u_{\text{glob}} = 1.00$) caused Pancreas valid-cluster specificity to plunge from **90.9% (20/22)** to **72.7% (16/22)** (overall accuracy dropping from 97.8% to 93.4%) as pan-stromal/housekeeping genes entered multiple compartments.

Finally, our independent blinded biological expert audit over **$N = 200$ stratified predictions** (72 `organ × condition × model` strata, 114 unique label pairs; `benchmark_v2/rubric_audit_200.csv`) demonstrated near-perfect concordance with the post-fix automated scoring rubric: **exact agreement = 198/200 (99.00%)**, **unweighted Cohen's $\kappa = 0.9711$** (95% bootstrap CI `0.9225–1.0000`), **linear-weighted $\kappa = 0.9819$**, and **quadratic-weighted $\kappa = 0.9896$** (95% CI `0.9712–1.0000`). Both disagreements occurred on Liver valid clusters where the rubric awarded full synonym credit (`1.0`) while strict expert review awarded parent credit (`0.5`: `FCN1+ classical monocyte` for `Inflammatory hepatic macrophage` on clean `MT_086`; broad `T cell` for `Alpha-beta T cell` on dropout `MT_079`; Supplementary Table S5).

---

### Figure Captions

* **Figure 1.** *Multi-organ blinded scRNA-seq benchmark across 6 LLM backbones (3 Fast Tier, left of dashed divider; 3 Flagship SOTA Tier, right) and 5 architectures ($N = 91$ clusters, 2,184 LLM runs).* Bars show mean strict `0 / 0.5 / 1` scores (%) across Blood ($n=27$), Pancreas ($n=33$), strict zero-shot held-out Liver ($n=31$), and Pooled ($N=91$). Red dashed lines indicate organ-specific 6-model `mLLMCelltype` Majority-Vote Consensus (pooled 73.6%); gray dotted lines indicate `PanglaoDB (FDR)` (pooled 58.2%). Source file: `benchmark_v2/multitissue_main_figure.png`.
* **Figure 2.** *Condition-stratified performance across Fast Tier (top row) and Flagship SOTA Tier (bottom row) models ($N = 91$).* Even flagship SOTA models fail severely on heterotypic doublets in Passive mode (9%–18%) and exhibit substantial doublet score degradation under Arm 3 soft prompting on `DeepSeek`, `Haiku`, and `Claude Opus 5.5`, whereas Arm 4 Neuro-Symbolic Guardrail reaches 100% on both Doublets ($n=22$) and Noise/MT controls ($n=9$) universally. Source file: `benchmark_v2/cross_model_condition_plot.png`.
* **Figure 3.** *Cross-model and cross-tier Tool-Alert Override Rate on 22 true heterotypic doublets across 3 human organs.* Scaling from fast-tier models (`DeepSeek V4.1 Flash`: 63.6%; `Claude Haiku 5.5`: 40.9%) to flagship frontier models (`Claude Opus 5.5 SOTA`: 22.7%) does not eliminate soft-prompt override bias under Arm 3 (red bars), whereas programmatic Stage-1 symbolic gating (Arm 4, green bars) enforces 0.0% (0/22) universally. Source file: `benchmark_v2/sota_override_rate_plot.png`.
* **Figure 4.** *Direct benchmark of statistical droplet detection (`scDblFinder`) versus frozen v2.2 Neuro-Symbolic Guardrail across 3 human organs ($N = 91$).* At default `thr = 0.50`, `scDblFinder` misses 27.3%–36.4% of doublets (up to 50% in Liver) and 100% of noise/MT artifacts; lowering `thr = 0.30` triggers false positives on clean `PBMC cDC2` and `Liver HSC` (valid specificity 93.3%). Source file: `benchmark_v2/stress_boundaries/scdblfinder_vs_guardrail_plot.png`.
* **Figure 5.** *Tool #5 ambient-robust intracellular conditional co-expression diagnostic (`amb_cond_max`) separating physical heterotypic doublets (red, remove) from under-clustered pure-cell mixtures (blue, re-cluster) across 194 Stage-1 flagged clusters.* Red dashed line denotes the `0.40` decision cutoff (pooled AUROC = 0.985, accuracy = 97.9% [190/194]). Source file: `benchmark_v2/stress_boundaries/coexpr_doublet_vs_undercluster_plot.png`.
* **Figure 6.** *3D hyperparameter sensitivity heatmap across 180 configurations crossing pan-tissue ubiquitousness ($u_{\text{glob}}$), cross-compartment exclusivity ratio, and $\Delta\text{pct}$ cutoff ($N = 91$).* Red box marks frozen v2.2 defaults (97.8% overall, 100% held-out Liver); 176/180 configurations exceed 90% accuracy (median 95.6%). Source file: `benchmark_v2/sensitivity/hyperparam_sensitivity_heatmap.png`.

---

## 4. Discussion

This study systematically investigates why passive LLM annotation (`GPTCelltype` / `mLLMCelltype`) and unconstrained tool-using LLM agents fail under realistic scRNA-seq quality perturbations, and demonstrates how lightweight neuro-symbolic architecture resolves these failure modes across three distinct human organs and six model families.

### 4.1 Mechanistic Insights for Biomedical AI Agents

Three mechanistic discoveries carry broad implications beyond single-cell transcriptomics. First, **multi-model passive consensus does not solve systematic input-level blindness**. Aggregating six diverse fast and flagship LLMs in `mLLMCelltype` style achieved only 0.736 pooled accuracy (0.136 on doublets) because every model saw the same truncated Top-20 marker table and independently selected the higher-UMI lineage partner, producing *correlated overconfident hallucinations*. Entropy gating (`H >= 0.9` bits) proved counterproductive (0.670), penalizing harmless nomenclature variability on valid clusters (14/60 false abstentions) rather than isolating true doublets.

Second, **Genome-Annotation Missingness Misattribution** illustrates a subtle hazard whenever biomedical AI agents perform negative ("rule-out") differential diagnosis against tabular omics matrices: absent rows in a count matrix conflate *biological non-expression* with *reference-annotation omission* (such as `TRAC` in `hg19` PBMC 3k). While explicit `NOT_IN_DATASET_GENOME` tagging eliminated false `TRAC` citations (`3/3 -> 0/3`), our causal ablation proved it was insufficient to prevent alert overrides because **abundant-lineage background attenuation** suppresses $\Delta\text{pct}$ for major tissue compartments (e.g., T cells exceeding 50% of PBMC).

Third, **Tool-Alert Override Bias persists across capability tiers**. A natural hypothesis is that scaling from economical "flash" models to flagship frontier reasoning models will automatically yield faithful tool compliance. Our 6-model benchmark falsifies that assumption: while `GPT-6.2 Sol`, `GPT-6.2 Astra`, and `GLM 5.3 Flash` complied cleanly with Arm 3 alerts, flagship **`Claude Opus 5.5 (SOTA)` still overrode 22.7% (5/22)** of deterministic true-doublet warnings—mirroring `Claude Haiku 5.5` (40.9%) and `DeepSeek V4.1 Flash` (63.6%). Crucially, separating deterministic safety gating (Stage 1) from neural semantic reasoning (Stage 2) in Arm 4 produced a striking **capability equalization effect**: economical fast-tier models (`DeepSeek`: 0.951; `Haiku`: 0.956; `GLM`: 0.962) matched flagship SOTA models (`GPT-6.2 Sol`: 0.962; `GPT-6.2 Astra`: 0.967) at a fraction of API cost and latency, while cutting tool calls by 18%–28%.

### 4.2 Practical Workflow Integration with Statistical Droplet QC

Rather than replacing upstream ambient-RNA and doublet-removal tools (`scDblFinder` [8], `SoupX` [17], `CellBender` [18]), our neuro-symbolic guardrail operates as a **complementary semantic safety net at the cluster-annotation stage**. Even after Cluster-Aware `scDblFinder` (`thr = 0.50`) removes 72.7% of heterotypic doublets, asymmetric-UMI doublets (`CD4T+Platelet`) and solid-organ parenchymal/myeloid doublets (`Endothelial+Macrophage`, `LSEC+Kupffer`) slip through into clustering alongside 100% of high-MT/noise clusters. Conversely, when Stage 1 raises a dual-lineage conflict alert on an uncleaned cluster, invoking **Tool #5 (ambient-robust intracellular co-expression)** distinguishes genuine physical doublets (`amb_cond_max >= 0.40`; 99.3% sensitivity) from under-clustered biological mixtures (`amb_cond_max < 0.40`; 94.0% specificity), preventing researchers from erroneously discarding valid mixed clusters that simply require finer sub-clustering resolution.

### 4.3 Limitations and Future Directions

We highlight four candid limitations of the current study:

1. **Pancreas Valid-Cluster False Abstentions (2/60):** Frozen v2.2 triggered exactly two false abstentions across all 60 valid clusters—both in human Pancreas: `MT_041` (clean `Pancreatic gamma (PP) cell`, which shares developmental transcription factors `ARX` and `FEV` with pancreatic alpha cells) and `MT_007` (`Pancreatic delta cell` under Top-5 dropout, where masking `SST` plus 4 secondary anchors removed every remaining Delta-exclusive panel gene). Notably, in Arm 3, all 6 models—and especially `GPT-6.2 Astra` (reaching 0.978)—successfully overrode the false-positive alert on `MT_041`, suggesting that future *calibrated confidence-tiered gating* (hard gate on strong cross-germ-layer conflicts such as epithelial+immune; soft verification on developmentally sibling endocrine pairs) could recover these edge cases without sacrificing 0% doublet hallucination.
2. **Absence of Malignant / Tumor Microenvironment (TME) Stress Cohorts:** All three cohorts profile non-malignant human tissues. Malignant epithelial cells undergoing epithelial–mesenchymal transition (EMT), neuroendocrine transdifferentiation, or ectopic lineage marker expression can legitimately co-express epithelial and mesenchymal programs. Extending this benchmark to public human TME cohorts will be essential to quantify ectopic-expression false-abstention boundaries before clinical oncology deployment.
3. **In-Silico Doublets and Ambient RNA Soup:** Our 22 heterotypic doublets were synthesized by summing real UMI count vectors across paired single cells; while preserving realistic library-size asymmetry (e.g., low-RNA platelets), they do not model droplet-capture nonlinearities or heavy cell-free ambient RNA soup from tissue dissociation. Coupling Tool #5 with upstream `SoupX` [17] or `CellBender` [18] ambient decontamination merits dedicated evaluation in high-soup solid tissues such as necrotic tumors or post-mortem brain.
4. **Fixed Compartment Ontology:** Although all marker genes are mined with zero manual gene curation from `CellMarker 2.0` and `PanglaoDB`, the high-level compartment schema per organ (e.g., 5 hematopoietic, 7 hepatic, 9 pancreatic lineages) is defined at the organ-ontology level. Automating compartment discovery directly from Cell Ontology hierarchies represents a natural next step toward fully universal pan-tissue coverage.

---

## 5. Conclusions

Passive single-turn LLMs and 6-model consensus ensembles fail systematically on heterotypic doublets in blinded multi-organ scRNA-seq annotation, while soft-prompted agentic tools suffer from *Tool-Alert Override Bias* even in flagship frontier models. By combining zero-handcoded-gene, database-mined lineage panels (`u_glob <= 0.10`, $\ge 3\times$ exclusivity), genome-annotation missingness reporting, programmatic Stage-1 neuro-symbolic gating, and ambient-robust single-cell co-expression triage (Tool #5), our framework eliminates negative-control hallucinations across all six fast and flagship models, generalizes zero-shot to held-out human Liver (up to 1.000), and enables fast-tier LLMs to match flagship SOTA accuracy at low computational cost.

---

## Data and Code Availability

All benchmark datasets are publicly accessible: PBMC 3k (10x Genomics, `pbmc3k_filtered_gene_bc_matrices`), Baron et al. 2016 human pancreas (NCBI GEO `GSE84133`), MacParland et al. 2018 human liver (EMBL-EBI Single Cell Expression Atlas `E-HCAD-9`), CellMarker 2.0 (`https://bio-bigdata.hrbmu.edu.cn/CellMarker2.0/`), and PanglaoDB (`https://panglaodb.se/`). All source code, frozen `bio_tools.py` v2.2, Pi Agent extension (`bio_extension.ts`), blinded benchmark inputs, raw JSONL tool-call audit traces, scoring and Cohen's $\kappa$ audit scripts, and figure-generation scripts are openly released under the MIT License at `https://github.com/AnAcretiondisk9986/scRNA-differential-diagnosis-agent`.

## Ethics Statement

This study exclusively analyzes de-identified, publicly available human single-cell RNA-seq datasets previously approved by the original institutional review boards; no new human subjects or patient-identifiable data were collected.

## Declarations

**Declaration of Competing Interest:** The authors declare no competing financial or personal interests.  
**Funding:** This research received no specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

---

## References

1. Luecken MD, Theis FJ. Current best practices in single-cell RNA-seq analysis: a tutorial. *Molecular Systems Biology*. 2019;15(6):e8746. https://doi.org/10.15252/msb.20188746
2. Pasquini G, Rojo Arias JE, Schäfer P, Busskamp V. Automated methods for cell type annotation on scRNA-seq data. *Computational and Structural Biotechnology Journal*. 2021;19:961–969. https://doi.org/10.1016/j.csbj.2021.01.015
3. Hu C, Li T, Xu Y, Zhang X, Li F, Bai J, et al. CellMarker 2.0: an updated database of manually curated cell markers in human/mouse and web tools based on scRNA-seq data. *Nucleic Acids Research*. 2023;51(D1):D870–D876. https://doi.org/10.1093/nar/gkac947
4. Franzén O, Gan LM, Björkegren JLM. PanglaoDB: a web server for exploration of mouse and human single-cell RNA sequencing data. *Database*. 2019;2019:baz046. https://doi.org/10.1093/database/baz046
5. Aran D, Looney AP, Liu L, Wu E, Fong V, Hsu A, et al. Reference-based analysis of lung single-cell sequencing reveals a transitional profibrotic macrophage. *Nature Immunology*. 2019;20(2):163–172. https://doi.org/10.1038/s41590-018-0276-y
6. Hou W, Ji Z. Assessing GPT-4 for cell type annotation in single-cell RNA-seq analysis. *Nature Methods*. 2024;21(8):1462–1465. https://doi.org/10.1038/s41592-024-02235-4
7. Yang C, Zhang X, Chen J. Large language model consensus substantially improves the cell type annotation accuracy for scRNA-seq data. *Communications Biology*. 2026 (preprint *bioRxiv* 2025). https://doi.org/10.1038/s42003-026-10420-8
8. Germain PL, Lun A, Garcia Meixide C, Macnair W, Robinson MD. Doublet identification in single-cell sequencing data using scDblFinder [version 2; peer review: 2 approved]. *F1000Research*. 2022;10:979. https://doi.org/10.12688/f1000research.73600.2
9. McGinnis CS, Murrow LM, Gartner ZJ. DoubletFinder: doublet detection in single-cell RNA sequencing data using artificial nearest neighbors. *Cell Systems*. 2019;8(4):329–337.e4. https://doi.org/10.1016/j.cels.2019.03.003
10. Wolock SL, Lopez R, Klein AM. Scrublet: computational identification of cell doublets in single-cell transcriptomic data. *Cell Systems*. 2019;8(4):281–291.e9. https://doi.org/10.1016/j.cels.2018.11.005
11. Zheng GXY, Terry JM, Belgrader P, Ryvkin P, Bent ZW, Wilson R, et al. Massively parallel digital transcriptional profiling of single cells. *Nature Communications*. 2017;8:14049. https://doi.org/10.1038/ncomms14049
12. Hao Y, Stuart T, Kowalski MH, Choudhary S, Hoffman P, Hartman A, et al. Dictionary learning for integrative, multimodal and scalable single-cell analysis. *Nature Biotechnology*. 2024;42:293–304. https://doi.org/10.1038/s41587-023-01767-y
13. Baron M, Veres A, Wolock SL, Faust AL, Gaujoux R, Vetere A, et al. A single-cell transcriptomic map of the human and mouse pancreas reveals inter- and intra-cell population structure. *Cell Systems*. 2016;3(4):346–360.e4. https://doi.org/10.1016/j.cels.2016.08.011
14. MacParland SA, Liu JC, Ma XZ, Innes BT, Bartczak AM, Gage BK, et al. Single cell RNA sequencing of human liver reveals distinct intrahepatic macrophage populations. *Nature Communications*. 2018;9:4383. https://doi.org/10.1038/s41467-018-06318-7
15. Mabbott NA, Baillie JK, Brown H, Freeman TC, Hume DA. An expression atlas of human primary cells: inference of gene function from coexpression networks. *BMC Genomics*. 2013;14:632. https://doi.org/10.1186/1471-2164-14-632
16. Monaco G, Lee B, Xu W, Mustafah S, Hwang YY, Carré C, et al. RNA-Seq signatures normalized by mRNA abundance allow absolute deconvolution of human immune cell types. *Cell Reports*. 2019;26(6):1627–1640.e7. https://doi.org/10.1016/j.celrep.2019.01.041
17. Young MD, Behjati S. SoupX removes ambient RNA contamination from droplet-based single-cell RNA sequencing data. *GigaScience*. 2020;9(12):giaa151. https://doi.org/10.1093/gigascience/giaa151
18. Fleming SJ, Chaffin MD, Arduini A, Akkad AD, Banks E, Marioni JC, et al. Unsupervised removal of systematic background noise from droplet-based single-cell experiments using CellBender. *Nature Methods*. 2023;20:1323–1335. https://doi.org/10.1038/s41592-023-01943-7
19. Cohen J. A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*. 1960;20(1):37–46. https://doi.org/10.1177/001316446002000104
20. Cohen J. Weighted kappa: nominal scale agreement with provision for scaled disagreement or partial credit. *Psychological Bulletin*. 1968;70(4):213–220. https://doi.org/10.1037/h0026256
