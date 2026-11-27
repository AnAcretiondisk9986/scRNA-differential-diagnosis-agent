[Date: YYYY-MM-DD]

Editor-in-Chief
*Computers in Biology and Medicine* (Elsevier)

**Manuscript Title:** Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation

Dear Editor-in-Chief,

We are pleased to submit our original research manuscript, *"Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation"*, for consideration as a Full-Length Original Research Article in *Computers in Biology and Medicine*.

Automated cell-type annotation in single-cell RNA sequencing (scRNA-seq) is rapidly shifting toward large language models (LLMs) such as `GPTCelltype` and multi-model ensembles (`mLLMCelltype`). However, existing evaluations predominantly test clean, unperturbed clusters and overlook whether passive LLMs or tool-using agents can abstain safely on heterotypic doublets, technical marker dropout, and dying-cell artifacts under strict blinding. In this work, we construct a globally blinded 3-organ human scRNA-seq stress-test benchmark ($N = 91$ clusters across Blood, Pancreas, and a strict zero-shot held-out Liver cohort; 21,801 cells) and systematically evaluate 42 method configurations across 6 LLM backbones spanning economical fast-tier (`DeepSeek V4.1 Flash`, `Claude Haiku 5.5`, `GLM 5.3 Flash`) and flagship frontier (`GPT-6.2 Sol`, `GPT-6.2 Astra`, `Claude Opus 5.5`) tiers (2,184 blinded agent runs, 0 errors).

Our study contributes four advances well aligned with the scope of *Computers in Biology and Medicine*:

1. **Failure of Passive Scaling and Multi-Model Consensus on Doublets:** Both single-turn passive LLMs (0.670–0.753) and 6-model `mLLMCelltype` consensus (0.736) hallucinate single-cell labels on 81.8%–90.9% of heterotypic doublets, while entropy gating (0.670) induces 14/60 false abstentions on valid clusters.
2. **Characterization of Two Unrecognized Agentic Failure Modes:** Trace analysis and causal ablation uncover *Genome-Annotation Missingness Misattribution* (conflating missing reference-genome rows such as `TRAC` in `hg19` with biological absence) and cross-tier *Tool-Alert Override Bias*, wherein even flagship frontier models (`Claude Opus 5.5`: 22.7%; `Claude Haiku 5.5`: 40.9%; `DeepSeek V4.1 Flash`: 63.6%) rationalize away explicit deterministic doublet warnings.
3. **Zero-Handcoded-Gene Neuro-Symbolic Gating with Zero-Shot Organ Transfer:** Dynamically mining tissue-adaptive mutually exclusive lineage panels from CellMarker 2.0 and PanglaoDB ($u_{\text{glob}} \le 0.10$, $\ge 3\times$ exclusivity, zero manual gene curation) and enforcing a deterministic Stage-1 guardrail eliminates negative-control hallucinations universally (0/31 across all 6 backbones), boosts fast-tier LLMs to 0.951–0.962—matching flagship SOTA models (0.962–0.967)—and achieves 0.952–1.000 on strict zero-shot held-out human Liver (paired Wilcoxon $p \le 3.8 \times 10^{-4}$ vs. 6-model consensus; median 95.6% across 180 hyperparameter configurations).
4. **Actionable Complementarity with `scDblFinder` and Mechanistic Doublet Triage (Tool #5):** Compared directly against `scDblFinder` (63.6%–72.7% doublet recall, 0% noise recall at default threshold), semantic gating captures asymmetric-UMI and solid-organ doublets plus 100% of noise artifacts. For flagged clusters, our ambient-robust intracellular conditional co-expression diagnostic (Tool #5) separates physical heterotypic doublets (remove) from under-clustered mixtures (re-cluster) with AUROC = 0.985 (97.9% accuracy). An independent blinded expert audit ($N = 200$) confirms 99.0% concordance with our scoring rubric (unweighted $\kappa = 0.971$, quadratic-weighted $\kappa = 0.990$).

We confirm that this manuscript is original, has not been published previously, and is not under consideration elsewhere. All authors have approved the manuscript and agree with submission to *Computers in Biology and Medicine* under the subscription (non-APC) publication model. This study exclusively analyzes de-identified, publicly available human scRNA-seq cohorts (10x Genomics PBMC 3k, NCBI GEO `GSE84133`, EMBL-EBI `E-HCAD-9`), requiring no new institutional review board approval. The authors declare no competing financial or personal interests. All source code, frozen tool definitions (`bio_tools.py` v2.2), raw LLM audit traces, and reproducible scripts are openly archived under the MIT License at https://github.com/AnAcretiondisk9986/scRNA-differential-diagnosis-agent (release `v2.0.0`).

**Suggested Reviewer Expertise Areas (no conflicts of interest):**
* Single-cell transcriptomics cell-type annotation and automated benchmarking
* Statistical doublet detection and single-cell quality control methodology
* Neuro-symbolic biomedical AI agents and LLM safety/abstention in bioinformatics

Thank you for your time and consideration. We look forward to your editorial evaluation.

Sincerely,

**[Corresponding Author Name]**  
[Title / Position]  
[Department, Institution]  
[City, Country]  
Email: [corresponding.email@institution.edu]  
ORCID: [0000-0000-0000-0000]
