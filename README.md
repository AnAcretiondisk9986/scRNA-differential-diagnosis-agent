# scRNA-Differential-Diagnosis-Agent

**Neuro-Symbolic Active Differential-Diagnosis Agents for Single-Cell RNA-seq Cell Type Annotation: A Multi-Organ Blinded Stress-Test Benchmark across Fast and Flagship SOTA LLMs**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Overview**: An open-source, reproducible scRNA-seq cell-type annotation benchmark and lightweight **Pi Agent** neuro-symbolic framework spanning **3 human organs (`N = 91` globally blinded clusters: Blood PBMC 3k, Baron 2016 Pancreas, and strict zero-shot held-out MacParland 2018 Liver)** across **6 LLM backbones (3 Fast-tier + 3 Flagship SOTA, `2,184` agent runs with `0` errors)**, **4 classical bioinformatics baselines**, **6-model `mLLMCelltype` consensus**, and **`scDblFinder` statistical doublet detection**.

---

## 1. Motivation & Core Mechanistic Discoveries

Static scRNA-seq annotation methods and one-shot passive LLMs (`GPTCelltype` / `mLLMCelltype`) suffer from severe structural failure modes when confronted with real-world cluster perturbations (technical marker dropout, heterotypic doublets, and high-mitochondrial/noise artifacts):

1. **Passive LLM & Multi-Model Consensus Hallucination**: Even flagship SOTA models (`GPT-6.2 Astra`, `GPT-6.2 Sol`, `Claude Opus 5.5`) and a **6-model `mLLMCelltype` consensus ensemble** (`0.736` pooled) hallucinate single cell-type labels on **`81.8%–90.9%`** of heterotypic doublets when limited to static Top-20 marker lists (`19–22/31` negative-control hallucinations).
2. **Genome-Annotation Missingness Misattribution (`TRAC` in hg19)**: Agentic LLMs querying absence of canonical negative markers misattribute reference-genome omissions (`0` rows in PBMC 3k `hg19`) to biological absence. Adding explicit `NOT_IN_DATASET_GENOME` vs. biological `ABSENT` reporting eliminates false `TRAC` citations (`3/3 -> 0/3`), yet fails to stop doublet overrides (`3/6 = 50%`) because abundant background lineages attenuate differential detection (`pct_out(CD3D) = 52%`, capping `diff_pct <= 0.32`).
3. **Cross-Model & Cross-Tier *Tool-Alert Override Bias***: When deterministic lineage-conflict alerts are provided as soft prompt hints (Arm 3), LLMs across **both Fast and Flagship SOTA tiers** rationalize away explicit `doublet_conflict_alert: true` flags (`DeepSeek V4.1 Flash: 63.6%`, `Claude Haiku 5.5: 40.9%`, **`Claude Opus 5.5 SOTA: 22.7%`**). Programmatic Stage-1 symbolic gating (**Arm 4 Neuro-Symbolic Guardrail**) enforces **`0.0%` override (`0/22` doublets, `0/9` noise/MT)** model-agnostically while cutting tool calls by 18%–28%.
4. **Zero-Handcoded-Gene Tissue-Adaptive Lineage Panels (`bio_tools.py` v2.2 Frozen)**: Dynamically mined from `CellMarker 2.0` + `PanglaoDB` using pan-tissue ubiquitousness exclusion (`u_glob <= 0.10`) and `>= 3×` cross-compartment exclusivity—generalizing **zero-shot** to held-out human **Liver** with **`100%` doublet recall (`8/8`), `100%` noise recall (`3/3`), and `100%` valid specificity (`20/20`)** across `125/180` hyperparameter grid configurations (`median 95.6%`, `97.8% >= 90%`).
5. **Complementarity with `scDblFinder` & Tool #5 Single-Cell Co-Expression Diagnostic**: Droplet-level `scDblFinder` (Cluster-Aware, `thr = 0.50`) misses **`27.3%` (`6/22`)** of asymmetric-UMI/solid-organ doublets (`Liver 62.5%`) and **`100%` (`0/9`)** of noise/MT artifacts. Once a cluster is flagged, **Tool #5** (ambient-robust intracellular conditional co-expression) separates **physical heterotypic doublets** (remove) from **under-clustered mixtures** (re-cluster) with **`AUROC = 0.985`** and **`97.9%` (`190/194`)** accuracy.

---

## 2. Main Multi-Organ Benchmark Results (`N = 91`, 6 Models, 2,184 LLM Runs)

![3-Organ Blinded Benchmark across 6 Models](benchmark_v2/multitissue_main_figure.png)

All 42 methods (`3,822` scored predictions) were evaluated under a **strict `0 / 0.5 / 1` subtype-concordance + safe-abstention rubric** ([`scripts/17_score_multitissue_benchmark.R`](scripts/17_score_multitissue_benchmark.R)), independently audited against blinded biological expert adjudication across `N = 200` stratified predictions ([`scripts/26_audit_rubric_kappa.py`](scripts/26_audit_rubric_kappa.py): **99.0% exact agreement**, **unweighted Cohen's κ = 0.971**, **quadratic-weighted κ = 0.990**).

| Method / Architecture (`N = 91`) | Blood (27) | Pancreas (33) | **Liver Held-Out (31)** | Clean (30) | Dropout (30) | Doublet (22) | Noise (9) | **Pooled Score** | Halluc (/31) | False Abs (/60) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0a. CellMarker 2.0 (FDR)` | 0.444 | 0.591 | 0.548 | 0.733 | 0.683 | 0.045 | 0.556 | **0.533** | 25 | 0 |
| `0b. PanglaoDB (FDR)` | 0.481 | 0.667 | 0.581 | 0.783 | 0.717 | 0.045 | 0.778 | **0.582** | 23 | 1 |
| `0c. SingleR (HPCA pruned)` | 0.556 | 0.273 | 0.387 | 0.517 | 0.517 | 0.182 | 0.111 | **0.396** | 26 | 0 |
| `0d. SingleR (Blueprint pruned)` | 0.444 | 0.394 | 0.484 | 0.567 | 0.567 | 0.227 | 0.111 | **0.440** | 25 | 2 |
| `1a. mLLMCelltype 6-Model Consensus (Majority)` | 0.722 | 0.682 | 0.806 | 0.950 | 0.883 | 0.136 | 1.000 | **0.736** | 19 | 0 |
| `1b. mLLMCelltype 6-Model Consensus (Entropy)` | 0.648 | 0.621 | 0.742 | 0.767 | 0.700 | 0.364 | 1.000 | **0.670** | 14 | 14 |
| `1. Passive LLM` (Fast: DS / Haiku / GLM) | 0.741 / 0.685 / 0.722 | 0.576 / 0.667 / 0.636 | 0.774 / 0.806 / 0.710 | 0.917–0.967 | 0.817–0.867 | 0.091–0.182 | 0.667–0.889 | **0.692 / 0.720 / 0.687** | 20–22 | 0 |
| `1. Passive LLM` (SOTA: Sol / Astra / Opus) | 0.759 / 0.815 / 0.630 | 0.682 / 0.697 / 0.591 | 0.774 / 0.758 / 0.790 | 0.917–0.950 | 0.783–0.950 | 0.136–0.182 | 0.778–0.889 | **0.736 / 0.753 / 0.670** | 19–21 | 0–3 |
| `1d. scDblFinder(C)+Passive` (6-Model Range) | 0.778–0.926 | 0.758–0.879 | 0.839–0.935 | 0.917–0.967 | 0.783–0.950 | 0.727–0.818 | 0.667–0.889 | **0.824–0.896** | 5–8 | 0–3 |
| `2. Agentic Free` (Fast / SOTA) | 0.833–0.852 / 0.833–0.963 | 0.697–0.742 / 0.773–0.985 | 0.855–0.871 / 0.887–0.935 | 0.950–0.967 | 0.900–0.983 | 0.318–0.955 | 0.778–1.000 | **0.797–0.819 / 0.830–0.962** | 1–15 | 0–1 |
| `3. Agentic+Panel` (Fast / SOTA) | 0.852–0.944 / 0.852–0.963 | 0.727–0.924 / 0.833–0.970 | 0.855–0.952 / 0.968–1.000 | 0.917–1.000 | 0.867–0.950 | 0.364–1.000 | 0.889–1.000 | **0.808–0.940 / 0.885–0.978** | 0–14 | 0–1 |
| **`4. Guardrail [DeepSeek V4.1 Flash]`** | **0.981** | **0.894** | **0.984** | **0.967** | **0.883** | **1.000** | **1.000** | **0.951** | **0** | **2** |
| **`4. Guardrail [Claude Haiku 5.5]`** | **0.944** | **0.924** | **1.000** | **0.950** | **0.917** | **1.000** | **1.000** | **0.956** | **0** | **2** |
| **`4. Guardrail [GLM 5.3 Flash]`** | **1.000** | **0.894** | **1.000** | **0.950** | **0.933** | **1.000** | **1.000** | **0.962** | **0** | **2** |
| **`4. Guardrail [GPT-6.2 Sol (SOTA)]`** | **0.963** | **0.939** | **0.984** | **0.933** | **0.950** | **1.000** | **1.000** | **0.962** | **0** | **2** |
| **`4. Guardrail [GPT-6.2 Astra (SOTA)]`** | **0.963** | **0.939** | **1.000** | **0.950** | **0.950** | **1.000** | **1.000** | **0.967** | **0** | **2** |
| **`4. Guardrail [Claude Opus 5.5 (SOTA)]`** | **0.944** | **0.848** | **0.952** | **0.900** | **0.833** | **1.000** | **1.000** | **0.912** | **0** | **2** |

> **Key Takeaway**: Equipping economical **Fast-tier Flash models** (`DeepSeek V4.1 Flash`, `Claude Haiku 5.5`, `GLM 5.3 Flash`) with our deterministic Stage-1 Neuro-Symbolic Guardrail reaches **`0.951–0.962`**, matching Flagship SOTA Guardrail (`0.962–0.967`) and significantly outperforming every classical baseline (`p <= 1.2e-6`), 6-model `mLLMCelltype` consensus (`p <= 3.8e-4`), and Passive LLM (`p <= 9.3e-5`).

### Diagnostic & Stress-Boundary Visualizations

<p align="center">
  <img src="benchmark_v2/cross_model_condition_plot.png" width="49%" />
  <img src="benchmark_v2/sota_override_rate_plot.png" width="49%" />
</p>
<p align="center">
  <img src="benchmark_v2/stress_boundaries/scdblfinder_vs_guardrail_plot.png" width="49%" />
  <img src="benchmark_v2/stress_boundaries/coexpr_doublet_vs_undercluster_plot.png" width="49%" />
</p>
<p align="center">
  <img src="benchmark_v2/sensitivity/hyperparam_sensitivity_heatmap.png" width="49%" />
  <img src="benchmark_v2/stress_boundaries/doublet_contamination_gradient_plot.png" width="49%" />
</p>

---

## 3. Repository Structure

```text
├── LICENSE                                  # MIT License
├── README.md
├── PROJECT_HANDOFF.md                       # Detailed experimental log & invariants
├── pi-bio-run.ps1                           # Isolated Pi launcher (PI_CODING_AGENT_DIR=.pi-bio-agent)
├── manuscript/
│   ├── manuscript_draft.md                  # Full IMRaD manuscript (0-APC Hybrid journal format)
│   └── supplementary_materials.md           # Supplementary Methods, Tables S1–S5, Figures S1–S3
├── tools/
│   ├── bio_tools.py                         # Frozen v2.2 zero-handcoded-gene SQLite bioinformatics CLI
│   ├── bio_extension.ts                     # Native Pi extension (4 read-only bio tools)
│   ├── blind_benchmark.py                   # Randomized opaque ID blinding (Phase 1)
│   ├── build_sqlite_db.py                   # Phase 1 SQLite indexer
│   ├── build_multitissue_db.py              # Phase 2 3-organ SQLite builder (MT_001..MT_091)
│   └── download_cohorts.py                  # Public GEO / EBI cohort downloader
├── scripts/
│   ├── 01–13_*.R / .py                      # Phase 1 PBMC 3k pipeline, baselines & 27-case runner/scorer
│   ├── 14–16_*.R                            # Pancreas (Baron 2016) & Liver (MacParland 2018) cohort builders
│   ├── 17_score_multitissue_benchmark.R     # Audited 0/0.5/1 scorer & paired Wilcoxon tests (N = 91)
│   ├── 18_hyperparam_sensitivity.py         # 180-config 3D + 1D hyperparameter sensitivity grid
│   ├── 19_contamination_and_coexpr.R        # 1,188-cluster contamination gradient & Tool #5 co-expression
│   ├── 20–21_*scdblfinder*.R                # scDblFinder unsupervised & cluster-aware evaluation
│   ├── 22_run_p0_suite.ps1                  # Reproducible multi-model benchmark execution driver
│   ├── 23_eval_consensus_and_overrides.py   # 6-model mLLMCelltype consensus & override audit
│   ├── 24–25_plot_*.R                       # Publication-grade 300-dpi ggplot2 (3.5.2) figure scripts
│   └── 26_audit_rubric_kappa.py             # Stratified 200-prediction independent expert Cohen's κ audit
├── benchmark/                               # Phase 1 PBMC 3k 27-case data, P0-3 ablation, scores & plots
├── benchmark_v2/                            # Phase 2 3-organ 91-case runs, scores, sensitivity & stress CSVs/PNGs
└── results/                                 # PBMC 3k canonical UMAP/DotPlot figures & marker tables
```

---

## 4. Full Reproduction Guide

### Prerequisites
* **R ≥ 4.5** with `Seurat 6.0`, `data.table`, `ggplot2 == 3.5.2` (pin for Seurat 6.0 compatibility), `openxlsx`, `SingleR`, `celldex`, `scDblFinder`, `bluster`
* **Python ≥ 3.11** (`numpy`, `pandas`; `bio_tools.py` itself uses stdlib only)
* **Node.js ≥ 22.19** (to run isolated [Pi](https://github.com/earendil-works/pi) from TypeScript source)

### Step 1: Download Free Public Datasets
Place official public files under `data/` (or run `python tools/download_cohorts.py`):
1. **PBMC 3k (Blood)**: 10x Genomics `pbmc3k_filtered_gene_bc_matrices.tar.gz` -> `data/filtered_gene_bc_matrices/hg19/`
2. **Baron et al. 2016 (Pancreas)**: NCBI GEO `GSE84133` (`GSM2230757`–`GSM2230760`) -> `data/Pancreas_Baron_GSE84133/`
3. **MacParland et al. 2018 (Liver)**: EMBL-EBI Single Cell Expression Atlas `E-HCAD-9` -> `data/Liver_Aizarani_EHCAD9/`
4. **Marker Databases**: `CellMarker 2.0` (`Cell_marker_Human.xlsx`) & `PanglaoDB` (`PanglaoDB_markers_27_Mar_2020.tsv.gz`)

### Step 2: Build Cohorts, SQLite Sandbox & Classical/scDblFinder Baselines
```powershell
Rscript --vanilla scripts/02_analysis.R
Rscript --vanilla scripts/10_build_agent_sandbox.R
Rscript --vanilla scripts/15_build_pancreas_cohort.R
Rscript --vanilla scripts/15c_build_liver_cohort.R
python tools/build_multitissue_db.py

Rscript --vanilla scripts/16_eval_classical_multitissue.R
Rscript --vanilla scripts/21_eval_scdblfinder_multitissue.R
```

### Step 3: Run 6-Model Blinded Benchmark, Consensus, Sensitivity & Audit
```powershell
# Configure your API key in environment (never commit keys)
python scripts/11_run_pi_benchmark.py --benchmark-dir benchmark_v2 --mode passive           --model <provider/model>
python scripts/11_run_pi_benchmark.py --benchmark-dir benchmark_v2 --mode agentic           --model <provider/model>
python scripts/11_run_pi_benchmark.py --benchmark-dir benchmark_v2 --mode agentic_panel     --model <provider/model>
python scripts/11_run_pi_benchmark.py --benchmark-dir benchmark_v2 --mode agentic_guardrail --model <provider/model>

python scripts/23_eval_consensus_and_overrides.py
python scripts/18_hyperparam_sensitivity.py
Rscript --vanilla scripts/19_contamination_and_coexpr.R
Rscript --vanilla scripts/17_score_multitissue_benchmark.R
python scripts/26_audit_rubric_kappa.py
Rscript --vanilla scripts/24_plot_p1_robustness_figures.R
Rscript --vanilla scripts/24b_plot_scdblfinder_comparison.R
Rscript --vanilla scripts/25_plot_main_multitissue_figure.R
python scripts/27_build_submission_package.py
```

### Manuscript & Ready-to-Submit Packages
* **Markdown Drafts**: `manuscript/manuscript_draft.md` & `manuscript/supplementary_materials.md`
* **Official Elsevier LaTeX (`elsarticle`)**: `manuscript/submission/latex_elsarticle/` (`manuscript_elsarticle.tex` single-column review + `manuscript_elsarticle_twocol.tex` 5p two-column journal proof + `supplementary_elsarticle.tex` + `references.bib` + Tectonic-compiled PDFs)
* **Official HenriquesLab `bioRxiv` Two-Column LaTeX**: `manuscript/submission/biorxiv_latex/` (`zHenriquesLab-StyleBioRxiv.cls`, `zHenriquesLab-StyleBib.bst`, `manuscript_biorxiv.tex`) -> compiled PDFs in `manuscript/submission/biorxiv_preprint/`
* **Elsevier Word (`.docx`)**: `manuscript/submission/word_elsevier/` (`Title_Page.docx`, `Highlights.docx`, `Manuscript_Elsevier.docx`, `Supplementary_Materials_Elsevier.docx`, `Cover_Letter_CBM.docx`)
* **Submission Guide**: `manuscript/submission/SUBMISSION_CHECKLIST.md`

---

## 5. References

* Hou W, Ji Z. *Assessing GPT-4 for cell type annotation in single-cell RNA-seq analysis* (`GPTCelltype`). **Nature Methods** 21, 1462–1465 (2024). https://doi.org/10.1038/s41592-024-02235-4
* Yang C, Zhang X, Chen J. *Large language model consensus substantially improves the cell type annotation accuracy for scRNA-seq data* (`mLLMCelltype`). **Communications Biology** (2026) / bioRxiv (2025). https://doi.org/10.1038/s42003-026-10420-8
* Germain PL, Lun A, Garcia Meixide C, Macnair W, Robinson MD. *Doublet identification in single-cell sequencing data using `scDblFinder`*. **F1000Research** 10, 979 (2022). https://doi.org/10.12688/f1000research.73600.2
* Aran D et al. *Reference-based analysis of lung single-cell sequencing reveals a transitional profibrotic macrophage* (`SingleR`). **Nature Immunology** 20, 163–172 (2019).
* Hu C et al. *CellMarker 2.0: an updated database of manually curated cell markers in human/mouse and web tools based on scRNA-seq data*. **Nucleic Acids Research** 51, D870–D876 (2023).
* Franzén O, Gan LM, Björkegren JLM. *PanglaoDB: a web server for exploration of mouse and human single-cell RNA sequencing data*. **Database** 2019, baz046 (2019).
* Baron M et al. *A single-cell transcriptomic map of the human and mouse pancreas reveals inter- and intra-cell population structure*. **Cell Systems** 3, 346–360 (2016).
* MacParland SA et al. *Single cell RNA sequencing of human liver reveals distinct intrahepatic macrophage populations*. **Nature Communications** 9, 4383 (2018).
* Hao Y et al. *Dictionary learning for integrative, multimodal and scalable single-cell analysis* (Seurat v5). **Nature Biotechnology** 42, 293–304 (2024).
