November 27, 2026

Editor-in-Chief
*Computers in Biology and Medicine* (Elsevier)

**Manuscript Title:** Neuro-Symbolic Guardrails Prevent Doublet Hallucination and Tool-Alert Override in Single-Cell RNA-seq Annotation

Dear Editor-in-Chief,

I am pleased to submit our original research manuscript, *"Neuro-Symbolic Guardrails Prevent Doublet Hallucination and Tool-Alert Override in Single-Cell RNA-seq Annotation"*, for consideration as a Full-Length Original Research Article in *Computers in Biology and Medicine*.

Automated cell-type annotation in single-cell RNA sequencing (scRNA-seq) is rapidly shifting toward large language models (LLMs) such as GPTCelltype and multi-model consensus frameworks. However, existing evaluations predominantly test clean, unperturbed clusters and overlook whether passive LLMs or tool-using agents can abstain safely on heterotypic doublets, technical marker dropout, and dying-cell artifacts under strict blinding. In this work, we construct a globally blinded 3-organ human scRNA-seq stress-test benchmark ($N = 91$ clusters across Blood, Pancreas, and a held-out Liver cohort evaluated under frozen panel-mining rules; 21,801 cells across 10 donors) evaluating 42 method configurations (24 LLM arms across 6 fast and flagship models + 18 external/composite baselines including 6-model static consensus; 2,184 blinded LLM runs with 0 API/JSON parse errors; 3,822 scored predictions), and further perform multi-detector benchmarking (`scDblFinder`, `Scrublet`, `scds`), donor-stratified validation across the 10 individual donors, and zero-retuning external cluster-gating validation on **28,814 real wet-lab PBMCs** from two orthogonal experimental doublet cohorts (genetic SNP Demuxlet `GSE96583` and antibody-oligo Cell Hashing `GSE108313`).

This study contributes four advances closely aligned with the scope of *Computers in Biology and Medicine*:

1. **Failure of Passive Scaling and 6-Model Static Consensus on Doublets:** Both single-turn passive LLMs (0.670–0.753) and 6-model static consensus (0.736 majority vote, distinct from the multi-round iterative discussion protocol of mLLMCelltype) hallucinate single-cell labels on 81.8%–90.9% of in-silico heterotypic doublets, while entropy gating (0.670) induces 23.3% (14/60) false abstentions on valid clusters.
2. **Characterization of Two Unrecognized Agentic Failure Modes:** Trace analysis and causal ablation uncover *Genome-Annotation Missingness Misattribution* (conflating missing reference-genome rows such as `TRAC` in hg19 with biological absence) and cross-tier *Tool-Alert Override Bias*, wherein even flagship models (Claude Opus 5.5: 22.7% [95% CI 7.8%–45.4%]; Claude Haiku 5.5: 40.9%; DeepSeek V4.1 Flash: 63.6%) rationalize away explicit deterministic doublet warnings.
3. **Database-Mined Neuro-Symbolic Gating with Frozen-Rule Cross-Organ Transfer:** Dynamically mining tissue-adaptive mutually exclusive lineage panels from CellMarker 2.0 and PanglaoDB ($u_{\text{glob}} \le 0.10$, $\ge 3\times$ exclusivity, zero manually curated lineage marker-gene lists) and enforcing a deterministic Stage-1 guardrail eliminates alert overrides across all six tested backbones (0/31 negative-control hallucinations; doublet recall 100.0% [95% CI 84.6%–100.0%]), yields observed fast-tier scores of 0.951–0.962 alongside flagship scores of 0.912–0.967 (`Claude Opus 5.5`: 0.912, `GPT-6.2 Sol`: 0.962, `GPT-6.2 Astra`: 0.967; no formal tier-equivalence test conducted), and transfers under frozen rules to held-out Liver (0.952–1.000; 54-comparison cluster-blocked permutation FDR $q \le 0.0024$ vs. all four classical baselines and 6-model static consensus, invariant under strict-synonym sensitivity checks).
4. **Multi-Detector Complementarity, Routine Unsupervised Wet-Lab Validation, and Exploratory Tool #5 Review Indicator:** Head-to-head against `scDblFinder`, `Scrublet`, and `scds`, frozen symbolic gating catches asymmetric-UMI/solid-organ doublets and 100% of noise/MT controls on the 91-cluster suite, retains 98.2% (53/54) within-donor doublet recall in donor-stratified validation across the 10 individual donors (while candidly quantifying solid-organ single-donor ambient RNA effects at 72.5% [50/69] valid specificity; 75.3% [58/77] pooled with Blood PBMC), and generalizes without retuning to `GSE96583` Demuxlet and `GSE108313` Cell Hashing PBMCs: across all 30 routine unsupervised `res = 0.80` clusters, frozen gating detects 100.0% (3/3) of $\ge 50\%$ doublet clusters and 100.0% (2/2) of real HTO-negative/MT artifacts (vs. 1/3 and 0/2 for default statistical detectors), while transparently documenting operating limits on 25%–50% doublet clusters (0/4), pure-singlet specificity (72.7% [8/11] vs. 100.0% [11/11] for default droplet detectors), and mixed-partner Louvain doublet clouds (1/5 vs. 5/5). For Stage-1-flagged clusters, our ambient-robust co-expression diagnostic (Tool #5) serves strictly as an exploratory manual-review indicator (never for automated cluster deletion), achieving synthetic AUROC 0.985 and 3/4 real solid-organ Louvain specificity while exhibiting 0/1 Stage-1-flagged and 6/10 (60.0%; 40.0% false-doublet flags) blind Jaccard-deduplicated specificity on real PBMC coarse singlet mixtures.

We confirm that this manuscript is original, has not been published previously, and is not under consideration elsewhere. The manuscript is submitted to *Computers in Biology and Medicine* under the subscription (non-APC) publication track. This study exclusively analyzes de-identified, publicly available human scRNA-seq cohorts (10x Genomics PBMC 3k, NCBI GEO GSE84133, EMBL-EBI E-HCAD-9, NCBI GEO GSE96583, NCBI GEO GSE108313), requiring no new institutional review board approval. The author declares no competing financial or personal interests. All source code, frozen tool definitions (`bio_tools.py` v2.2), SHA-256 provenance manifests, raw LLM audit traces, and reproducible scripts are openly archived under the MIT License at https://github.com/AnAcretiondisk9986/scRNA-differential-diagnosis-agent/releases/tag/v2.3.0 (release `v2.3.0`).

**Suggested Reviewer Expertise Areas (no conflicts of interest):**
* Single-cell transcriptomics cell-type annotation and automated benchmarking
* Statistical doublet detection and single-cell quality control methodology
* Neuro-symbolic biomedical AI agents and LLM safety/abstention in bioinformatics

Thank you for your time and consideration. I look forward to your editorial evaluation.

Sincerely,

**Yingkun Huang**  
Wenzhou Medical University, Wenzhou, China  
Email: HuangYingkun0822@wmu.edu.cn
