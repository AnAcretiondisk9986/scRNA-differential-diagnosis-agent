November 27, 2026

Editor-in-Chief
*Computers in Biology and Medicine* (Elsevier)

**Manuscript Title:** Neuro-Symbolic Guardrails Prevent Doublet Hallucination and Tool-Alert Override in Single-Cell RNA-seq Annotation

Dear Editor-in-Chief,

I am pleased to submit our original research manuscript, *"Neuro-Symbolic Guardrails Prevent Doublet Hallucination and Tool-Alert Override in Single-Cell RNA-seq Annotation"*, for consideration as a Full-Length Original Research Article in *Computers in Biology and Medicine*.

Automated cell-type annotation in single-cell RNA sequencing (scRNA-seq) is rapidly shifting toward large language models (LLMs) such as GPTCelltype and multi-model consensus ensembles (mLLMCelltype). However, existing evaluations predominantly test clean, unperturbed clusters and overlook whether passive LLMs or tool-using agents can abstain safely on heterotypic doublets, technical marker dropout, and dying-cell artifacts under strict blinding. In this work, we construct a globally blinded 3-organ human scRNA-seq stress-test benchmark ($N = 91$ clusters across Blood, Pancreas, and a held-out Liver cohort evaluated under frozen panel-mining rules; 21,801 cells across 10 donors) evaluating 42 method configurations (24 LLM arms across 6 fast and flagship models + 18 external/composite baselines; 2,184 blinded LLM runs with 0 API/JSON parse errors; 3,822 scored predictions), and further perform multi-detector benchmarking (`scDblFinder`, `Scrublet`, `scds`) plus zero-retuning external validation on **28,814 real wet-lab PBMCs** from two orthogonal experimental doublet cohorts (genetic SNP Demuxlet `GSE96583` and antibody-oligo Cell Hashing `GSE108313`).

This study contributes four advances closely aligned with the scope of *Computers in Biology and Medicine*:

1. **Failure of Passive Scaling and Multi-Model Consensus on Doublets:** Both single-turn passive LLMs (0.670–0.753) and 6-model mLLMCelltype consensus (0.736) hallucinate single-cell labels on 81.8%–90.9% of in-silico heterotypic doublets, while entropy gating (0.670) induces 23.3% (14/60) false abstentions on valid clusters.
2. **Characterization of Two Unrecognized Agentic Failure Modes:** Trace analysis and causal ablation uncover *Genome-Annotation Missingness Misattribution* (conflating missing reference-genome rows such as `TRAC` in hg19 with biological absence) and cross-tier *Tool-Alert Override Bias*, wherein even flagship models (Claude Opus 5.5: 22.7% [95% CI 7.8%–45.4%]; Claude Haiku 5.5: 40.9%; DeepSeek V4.1 Flash: 63.6%) rationalize away explicit deterministic doublet warnings.
3. **Database-Mined Neuro-Symbolic Gating with Frozen-Rule Cross-Organ Transfer:** Dynamically mining tissue-adaptive mutually exclusive lineage panels from CellMarker 2.0 and PanglaoDB ($u_{\text{glob}} \le 0.10$, $\ge 3\times$ exclusivity, zero manually curated lineage marker-gene lists) and enforcing a deterministic Stage-1 guardrail eliminates alert overrides across all six tested backbones (0/31 negative-control hallucinations; doublet recall 100.0% [95% CI 84.6%–100.0%]), boosts fast-tier LLMs to 0.951–0.962—matching flagship models (0.962–0.967)—and transfers under frozen rules to held-out Liver (0.952–1.000; cluster-blocked permutation FDR $q \le 0.0021$ vs. 6-model consensus and classical baselines, invariant under strict-synonym sensitivity checks).
4. **Multi-Detector Complementarity, Wet-Lab Experimental Validation, and Mechanistic Triage (Tool #5):** Head-to-head against `scDblFinder`, `Scrublet`, and `scds`, frozen symbolic gating catches asymmetric-UMI/solid-organ doublets and 100% of noise/MT controls on the 91-cluster suite, retains 98.2% (53/54) within-donor doublet recall across 10 individual donors (while candidly quantifying single-donor solid-organ ambient RNA effects at 75.3% valid specificity), and generalizes without retuning to `GSE96583` Demuxlet and `GSE108313` Cell Hashing PBMCs (92.3% real singlet specificity, 90.9% real heterotypic doublet-pair recall, 100% [3/3] unsupervised doublet-cluster detection, and 100% [2/2] real HTO-negative/MT artifact detection vs. 0/2 for default statistical detectors). For flagged clusters, our formal ambient-robust co-expression diagnostic (Tool #5) separates physical doublets from under-clustered mixtures with AUROC = 0.985 (synthetic), 0.952 (real solid-organ Louvain), and 0.905 (95% CI 0.790–1.000; 14/14 sensitivity) on 100% real wet-lab data.

We confirm that this manuscript is original, has not been published previously, and is not under consideration elsewhere. The manuscript is submitted to *Computers in Biology and Medicine* under the subscription (non-APC) publication track. This study exclusively analyzes de-identified, publicly available human scRNA-seq cohorts (10x Genomics PBMC 3k, NCBI GEO GSE84133, EMBL-EBI E-HCAD-9, NCBI GEO GSE96583, NCBI GEO GSE108313), requiring no new institutional review board approval. The author declares no competing financial or personal interests. All source code, frozen tool definitions (`bio_tools.py` v2.2), SHA-256 provenance manifests, raw LLM audit traces, and reproducible scripts are openly archived under the MIT License at https://github.com/AnAcretiondisk9986/scRNA-differential-diagnosis-agent (release `v2.2.0`).

**Suggested Reviewer Expertise Areas (no conflicts of interest):**
* Single-cell transcriptomics cell-type annotation and automated benchmarking
* Statistical doublet detection and single-cell quality control methodology
* Neuro-symbolic biomedical AI agents and LLM safety/abstention in bioinformatics

Thank you for your time and consideration. I look forward to your editorial evaluation.

Sincerely,

**Yingkun Huang**  
Wenzhou Medical University, Wenzhou, China  
Email: HuangYingkun0822@wmu.edu.cn
