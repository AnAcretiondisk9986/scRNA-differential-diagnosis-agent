# scRNA-Differential-Diagnosis-Agent

**Active Differential-Diagnosis Tool-Using Agents for Single-Cell RNA-seq Cell Type Annotation: A Truly Blinded Stress-Test Benchmark (PBMC 3k Pilot)**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **中文简介**：这是一个面向单细胞转录组（scRNA-seq）细胞类型自动注释的开源科研基准与轻量 **Pi Agent** 扩展项目。我们构建了包含 **27 例严格盲测编号（`CASE_01`–`CASE_27`）** 的可控压力测试集（正常簇、Top-5 招牌基因缺失、真实 UMI 合成双细胞、真实高线粒体濒死/噪声负对照），系统对比了经典生信工具（CellMarker 2.0 / PanglaoDB 超几何富集、`SingleR`）、传统单轮大模型（`GPTCelltype` 范式）与**模拟临床鉴别诊断的主动反查式 Pi Agent**。

---

## 1. Motivation & Core Findings

Standard static scRNA-seq annotation methods suffer from distinct structural blind spots:
1. **Reference-based classifiers (`SingleR`)** fail on **Out-of-Reference (OOR)** cell types (e.g., `MonacoImmuneData` lacks platelets and misclassifies PBMC Cluster 8 as `Progenitors` with purity 0.85; pan-tissue `HPCA` misclassifies rare `cDC2` as `Monocyte`).
2. **Static marker-database enrichment (`CellMarker 2.0` / `PanglaoDB`)** suffers from **giant-set hijacking** (unfiltered CellMarker 2.0 NKT set contains `K = 4,331` genes and hijacks 4 distinct immune clusters) and lacks **negative/excluding marker reasoning** (even after `Normal + Blood + FDR` filtering, PanglaoDB misclassifies `CD8+ T` as `NK cells` at `-log10(p) = 25.5` due to shared cytotoxic genes `NKG7/GZMK/CCL5`).
3. **Passive single-turn LLMs (`GPTCelltype` paradigm)** only see a static Top-20 `avg_log2FC` list, causing **100% overconfident hallucination (0/6 safe abstention)** on heterotypic doublets and misclassifying real high-mitochondrial QC-rejected dying cells as `CD8+ cytotoxic T cells` once identifier leakage is removed.

We built a lightweight, strictly blinded **Pi Agent extension** ([`tools/bio_extension.ts`](tools/bio_extension.ts) backed by [`tools/bio_tools.py`](tools/bio_tools.py) and local SQLite) equipping the agent with read-only differential-diagnosis tools (`search_db`, `query_expr`, `top_genes`, and `screen_lineage_panel`) while disabling all filesystem/shell built-in tools (`--no-builtin-tools`) to guarantee zero answer-key leakage.

![3-Arm Blinded Benchmark Comparison](benchmark/benchmark_comparison_plot.png)

---

## 2. Main Results (PBMC 3k, 27 Truly Blinded Cases `CASE_01`–`CASE_27`)

All LLM arms used the exact same backbone (`opencode-go/deepseek-v4.1-flash`, `thinking=low`, isolated `Pi 1.6.1` with `--no-session --no-context-files --no-skills --no-mcp`), scored under a **strict subtype-exact `0 / 0.5 / 1` rubric** ([`scripts/12_score_benchmark.R`](scripts/12_score_benchmark.R)):

### A. Overall 3-Arm Ablation Summary (N = 27)

| Method Arm | Mean Score | Exact / Safe (1.0) | Partial Parent (0.5) | Hallucinations on Doublet/Noise | Mean Tools | Mean Time (s) | Paired Wilcoxon vs. Passive |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1. Passive LLM (`GPTCelltype` baseline)** | 0.704 | 18 / 27 | 2 | **7 / 9** | 0.00 | 9.1 | — |
| **2. Agentic Pi (Free Tools)** | 0.852 | 22 / 27 | 2 | **3 / 9** | 2.96 | 22.4 | `wins=5, losses=1, p=0.066` |
| **3. Agentic Pi (+Lineage Panel)** | **0.870** | **23 / 27** | **1** | **3 / 9** | 3.81 | 27.3 | **`wins=5, losses=0, p=0.0477`** |

### B. Breakdown by Stress-Test Condition

| Condition (N) | 1. Passive LLM | 2. Agentic Pi (Free) | 3. Agentic Pi (+Panel) | Key Takeaway |
|---|---:|---:|---:|---|
| **Clean real clusters** (n=9) | 0.944 | **1.000** | **1.000** | Active negative-marker checks resolve fine subtypes (`Memory CD4+ T`) |
| **Top-5 marker technical dropout** (n=9) | 0.944 | 0.889 | **0.944** | Lineage panel recovers subtype precision (`Classical CD14+ monocyte`) |
| **In-silico heterotypic doublets** (n=6) | **0.000** (100% halluc.) | **0.500** | **0.500** | Cuts doublet hallucination in half; reveals **LLM Tool-Alert Override** bias |
| **Real high-MT dying / noise controls** (n=3) | 0.667 | **1.000** | **1.000** | Passive mislabels real high-MT dying cells as `CD8+ T`; Agentic catches 3/3 |

> **Notable Negative/Diagnostic Discovery — *Tool-Alert Override Bias***: On 3 doublet pairs (`CD4T+Platelet`, `CD4T+B`, `CD8T+CD14Mono`), even when deterministic `screen_lineage_panel` explicitly raised `doublet_conflict_alert: true`, the LLM occasionally rationalized away the secondary lineage as "ambient RNA contamination" and still output a single cell type. Full tool-call traces are archived in [`benchmark/runs/`](benchmark/runs/) for transparent error analysis.

### C. Classical Bioinformatics Baselines on PBMC 3k (9 Clean Clusters)

Full side-by-side table in [`benchmark/baseline_comparison_pbmc3k.csv`](benchmark/baseline_comparison_pbmc3k.csv) and [`benchmark/singler_pbmc3k_details.csv`](benchmark/singler_pbmc3k_details.csv):

| Cluster | Ground Truth | CellMarker Raw (`n_hit`) | CellMarker (`Normal+Blood+FDR`) | PanglaoDB (`Immune+FDR`) | `SingleR` (`Monaco_main`) | `SingleR` (`HPCA_main`) |
|---:|---|---|---|---|---|---|
| 0 | Naive CD4+ T cell | NKT (`K=4331`) | Naive CD8+ T cell | T memory cells | CD4+ T cells | T_cells |
| 1 | CD14+ Monocyte | Monocyte | CD1C+_B DC | Monocytes | Monocytes | Monocyte |
| 2 | Memory CD4+ T cell | NKT (`K=4331`) | CD4+ T cell | T cells | CD4+ T cells | T_cells |
| 3 | B cell | B cell | B cell | B cells naive | B cells | B_cell |
| 4 | CD8+ T cell | NKT (`K=4331`) | TEMRA memory T | **NK cells (`-lgP=25.5`)** | T cells | T_cells |
| 5 | FCGR3A+ Monocyte | CD1C-CD141- DC | CD1C-CD141- DC | Macrophages | Monocytes | Monocyte |
| 6 | NK cell | NKT (`K=4331`) | Natural killer cell | NK cells | NK cells | NK_cell |
| 7 | Dendritic cell (cDC2) | Monocyte | CD1C+_A DC | Dendritic cells | Dendritic cells | **Monocyte** |
| 8 | Platelet | Megakaryocyte | Megakaryocyte | Platelets | **Progenitors** | Platelets |

<p align="center">
  <img src="results/UMAP_annotated.png" width="48%" />
  <img src="results/canonical_markers_dotplot.png" width="48%" />
</p>

---

## 3. Repository Structure

```text
├── LICENSE                                  # MIT License
├── README.md
├── pi-bio-run.ps1                           # Isolated Pi launcher (PI_CODING_AGENT_DIR=.pi-bio-agent)
├── scripts/
│   ├── 01_install.R / 08_install_singler.R  # R/Seurat/SingleR/celldex setup
│   ├── 02_analysis.R / 05_plots_extra.R     # PBMC 3k Seurat pipeline & canonical plots
│   ├── 04_annotate.R / 09_upgraded_baselines.R  # Enrichment ablations & SingleR baselines
│   ├── 10_build_agent_sandbox.R             # 27-case stress-test & expression matrix exporter
│   ├── 11_run_pi_benchmark.py               # Truly blinded 3-arm native Pi benchmark runner
│   └── 12_score_benchmark.R                 # Strict 0/0.5/1 scoring, paired Wilcoxon & plotting
├── tools/
│   ├── bio_tools.py                         # Zero-dependency local SQLite bioinformatics CLI
│   ├── bio_extension.ts                     # Native Pi extension (4 read-only bio tools)
│   ├── blind_benchmark.py                   # Randomized opaque ID blinding (CASE_01..CASE_27)
│   ├── build_sqlite_db.py                   # SQLite indexer for CellMarker/PanglaoDB/expression
│   └── PI_AGENT_GUIDE.md                    # Setup & usage guide for isolated Pi
├── benchmark/
│   ├── benchmark_cases_blinded.json         # Blinded inputs (CASE_01..CASE_27)
│   ├── benchmark_answer_key.csv             # Ground truth & perturbation metadata
│   ├── baseline_comparison_pbmc3k.csv       # Classical enrichment + SingleR table
│   ├── scored_*.csv / paired_*.csv          # Strict 3-arm scores & predictions
│   ├── benchmark_comparison_plot.png        # 3-arm ablation figure
│   └── runs/*.jsonl                         # Full raw responses & tool-call audit traces
└── results/                                 # PBMC 3k UMAP, DotPlot, Heatmap & Top-20 marker CSVs
```

---

## 4. Full Reproduction Guide

### Prerequisites
* **R ≥ 4.5** with `Seurat`, `data.table`, `ggplot2` (3.5.x for Seurat 6.0 `DotPlot`/`DoHeatmap`), `openxlsx`, `SingleR`, `celldex`
* **Python ≥ 3.11** (stdlib only — zero `pip` dependencies required)
* **Node.js ≥ 22.19** (to run fresh cloned [Pi](https://github.com/earendil-works/pi) from TypeScript source)

### Step 1: Download Free Public Data
Place these official open-access files under `data/`:
1. **PBMC 3k**: `https://cf.10xgenomics.com/samples/cell/pbmc3k/pbmc3k_filtered_gene_bc_matrices.tar.gz` → extract to `data/filtered_gene_bc_matrices/hg19/`
2. **CellMarker 2.0 (Human)**: `https://bio-bigdata.hrbmu.edu.cn/CellMarker2.0/CellMarker_download_files/file/Cell_marker_Human.xlsx` → `data/CellMarker/`
3. **PanglaoDB**: `https://panglaodb.se/markers/PanglaoDB_markers_27_Mar_2020.tsv.gz` → `data/PanglaoDB/`

### Step 2: Run Seurat, Classical Baselines & Build the 27-Case Blinded SQLite Sandbox
```powershell
Rscript --vanilla scripts/02_analysis.R
Rscript --vanilla scripts/04_annotate.R
Rscript --vanilla scripts/09_upgraded_baselines.R
Rscript --vanilla scripts/10_build_agent_sandbox.R
python tools/blind_benchmark.py
python tools/build_sqlite_db.py
```

### Step 3: Clone Isolated Pi & Run the 3-Arm Blinded Benchmark
```powershell
git clone --depth 1 --single-branch https://github.com/earendil-works/pi.git pi-bio
cd pi-bio && npm install --ignore-scripts && npm run hydrate:model-data && cd ..

$env:OPENCODE_API_KEY = "YOUR_API_KEY"
python scripts/11_run_pi_benchmark.py --mode passive       --model opencode-go/deepseek-v4.1-flash
python scripts/11_run_pi_benchmark.py --mode agentic       --model opencode-go/deepseek-v4.1-flash
python scripts/11_run_pi_benchmark.py --mode agentic_panel --model opencode-go/deepseek-v4.1-flash

Rscript --vanilla scripts/12_score_benchmark.R
```

---

## 5. Planned Next Steps
* Expand from PBMC 3k pilot (27 cases) to **4–6 multi-tissue & tumor microenvironment scRNA-seq cohorts** (80–120+ blinded clusters) to eliminate pretraining memorization concerns.
* Evaluate cross-model generalization across multiple frontier & open-weight models (`deepseek-v4.1-flash`, `glm-5.3`, `qwen4-max`, etc.).
* Investigate deterministic post-tool guardrails to mitigate LLM *Tool-Alert Override* on heterotypic doublets.

## References
* Hou W, Ji Z. *Assessing GPT-4 for cell type annotation in single-cell RNA-seq analysis*. **Nature Methods** (2024).
* Aran D et al. *Reference-based analysis of lung single-cell sequencing reveals a transitional profibrotic macrophage* (`SingleR`). **Nature Immunology** (2019).
* Hu C et al. *CellMarker 2.0: an updated database of manually curated cell markers in human/mouse and web tools based on scRNA-seq data*. **Nucleic Acids Research** (2023).
* Franzén O, Gan LM, Björkegren JLM. *PanglaoDB: a web server for exploration of mouse and human single-cell RNA sequencing data*. **Database** (2019).
* Hao Y et al. *Dictionary learning for integrative, multimodal and scalable single-cell analysis* (Seurat v5). **Nature Biotechnology** (2024).
