# Supplementary Materials

**Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation**

---

## Supplementary Methods

### S1. Zero-Handcoded-Gene Tissue-Adaptive Panel Mining Algorithm (`bio_tools.py` v2.2)

For each organ $T \in \{\text{Blood}, \text{Pancreas}, \text{Liver}, \text{Lung}, \text{Kidney}\}$ with compartment set $\mathcal{C}_T$, candidate gene-compartment evidence scores $E_T(g, c)$ are aggregated automatically from two public marker repositories indexed in local SQLite:

1. **CellMarker 2.0 (Human, Normal tissue):** Each gene–cell-type record matching compartment $c$ contributes weight proportional to independent curated publication count (PMIDs) after restricting to non-malignant (`Normal cell`) records in tissue $T$.
2. **PanglaoDB (Human canonical markers):** Each canonical human marker record matching compartment $c$ with PanglaoDB `ubiquitousness_index <= 0.08` contributes additive curated evidence.
3. **Pan-Tissue Ubiquitousness Filter ($u_{\text{glob}} \le 0.10$):** Let $N_{\text{ct}}(g)$ denote the number of distinct normal human cell types expressing gene $g$ across the entire pan-tissue CellMarker 2.0 database ($N_{\text{total}}$ unique cell types). Any gene with $u_{\text{glob}}(g) = N_{\text{ct}}(g) / N_{\text{total}} > 0.10$ is removed prior to compartment ranking. This automatically eliminates pan-lineage housekeeping, ribosomal, MHC, and pan-mesenchymal confounders (`B2M`, `CD74`, `VIM`, `COL6A2`, `ACTB`, etc.) without manual gene blacklists.
4. **Cross-Compartment Exclusivity Ratio ($\ge 3.0\times$):** Gene $g$ is eligible for compartment $c \in \mathcal{C}_T$ if and only if
   $$\frac{E_T(g, c)}{\max_{c' \in \mathcal{C}_T \setminus \{c\}} E_T(g, c') + \varepsilon} \ge 3.0$$
   Genes passing both filters are ranked by $E_T(g, c)$ and truncated to the top $K = 10$ anchors per compartment.
5. **Cluster-Level Activation & Conflict Gate:** Given a blinded cluster $q$, let $\Delta\text{pct}_q(g) = \text{pct.1}_q(g) - \text{pct.2}_q(g)$ for genes with $\text{avg\_log}_2\text{FC}_q(g) > 0$. Compartment $c$ is declared *active* when either (a) at least 2 panel genes satisfy $\Delta\text{pct}_q(g) \ge 0.25$, or (b) at least 1 ultra-specific anchor satisfies $\Delta\text{pct}_q(g) \ge 0.55$. If $\ge 2$ mutually exclusive compartments are active, `doublet_conflict_alert = true` is raised (routed to `AMBIGUOUS_DOUBLET` in Arm 4); if 0 compartments are active, `no_lineage_alert = true` is raised (routed to `UNKNOWN_OR_ARTIFACT` in Arm 4).

### S2. Sandbox Blinding, Isolation, and Tool Interface Protocol

All LLM runs executed in an isolated Pi Agent (`v1.6.1`) runtime with `--no-builtin-tools --no-extensions --no-session --no-context-files --no-skills --no-mcp -e tools/bio_extension.ts`, blocking shell, file-read, and web access so models can never inspect ground-truth files, filenames, or dataset metadata. Four read-only tools are exposed:

* `search_db(genes, tissue)`: Queries local SQLite indices of CellMarker 2.0 and PanglaoDB.
* `query_expr(case_id, genes)`: Returns exact `avg_log2FC`, `pct.1`, `pct.2`, `p_val_adj`, and explicit genome status (`PRESENT`, biological `ABSENT`, or `NOT_IN_DATASET_GENOME` via `dataset_genes`).
* `top_genes(case_id, n)`: Returns extended ranked differentially expressed genes beyond the initial Top-20 table.
* `screen_lineage_panel(case_id, tissue)`: Executes the frozen v2.2 tissue-adaptive lineage screen and returns active compartments, anchor expression metrics, `doublet_conflict_alert`, and `no_lineage_alert`.

### S3. Tool #5 Ambient-Robust Intracellular Co-Expression Diagnostic

For any cluster flagged with dual-lineage conflict between compartments $(A, B)$, let $\mathcal{G}_A$ and $\mathcal{G}_B$ be the active panel genes ($\Delta\text{pct} \ge 0.25$) for each compartment. For each cell $i$ in the cluster, we compute summed log-normalized (or raw UMI) module scores $S_A(i)$ and $S_B(i)$. To suppress low-level cell-free ambient RNA droplets without requiring external ambient-decontamination priors, cell $i$ is classified as *high-expressing* for compartment $A$ ($H_A(i) = 1$) if $S_A(i)$ exceeds an ambient-robust threshold combining minimum UMI count and upper-tail separation from background droplets. We compute:
$$\text{amb\_cond\_max}(A, B) = \max\!\left(\frac{\sum_i H_A(i) H_B(i)}{\sum_i H_B(i)},\; \frac{\sum_i H_A(i) H_B(i)}{\sum_i H_A(i)}\right)$$
Using the maximum conditional probability (rather than symmetric Jaccard or minimum conditional probability) ensures robustness to *partially contaminated clusters* (e.g., 30% physical doublets embedded inside a 70% pure host population, where $P(H_{\text{host}} \mid H_{\text{guest}}) \approx 0.81$ remains high while Jaccard shrinks). Clusters with $\text{amb\_cond\_max} \ge 0.40$ are classified as **Physical Heterotypic Doublets (remove)**; clusters $< 0.40$ are classified as **Under-Clustered Mixtures (re-cluster)**.

### S4. Reference Numbering Note & Post-Audit Scoring Hygiene

All 42 methods ($3,822$ rows) were scored with `scripts/17_score_multitissue_benchmark.R` after fixing 7 objective syntactic regex edge cases identified during full-corpus inspection (Table S5). All statistical tables, paired Wilcoxon tests, and main/supplementary figures reflect the final post-audit scoring outputs.

---

## Supplementary Tables

### Table S1. Summary of Human scRNA-seq Benchmark Cohorts and Blinded Stress-Test Design ($N = 91$)

| Organ (Split Role) | Dataset & Accession | Donors | Cells | Valid Cell Types | Clean | Top-5 Dropout | In-Silico Doublet | Noise / MT | Total Cases |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Blood** (Development) | 10x Genomics PBMC 3k (`hg19`) | 1 | 2,638 | 9 | 9 | 9 | 6 | 3 | **27** |
| **Pancreas** (Validation) | Baron et al. 2016 (`GSE84133`) | 4 | 8,569 | 11 | 11 | 11 | 8 | 3 | **33** |
| **Liver** (Strict Held-Out Zero-Shot) | MacParland et al. 2018 (`E-HCAD-9`) | 5 | 10,594 | 10 | 10 | 10 | 8 | 3 | **31** |
| **Pooled Total** | **3 Human Organs** | **10** | **21,801** | **30** | **30** | **30** | **22** | **9** | **91** |

---

### Table S2. Frozen v2.2 Zero-Handcoded-Gene Tissue-Adaptive Lineage Panels (`u_glob <= 0.10`, Exclusivity $\ge 3\times$, Top-10 per Compartment)

| Organ | Compartment | Top-8 Automatically Mined Exclusive Anchor Genes (of 10) |
|---|---|---|
| **Blood** (5) | `T_lineage` | `CD4`, `CD8A`, `CD3D`, `CCR7`, `CD3E`, `IL7R`, `SELL`, `TCF7` |
| Blood | `B_lineage` | `CD19`, `MS4A1`, `CD27`, `CD79A`, `CD38`, `CD79B`, `TCL1A`, `MZB1` |
| Blood | `NK_lineage` | `NKG7`, `GNLY`, `KLRF1`, `KLRD1`, `KLRC1`, `GZMB`, `B3GAT1`, `XCL1` |
| Blood | `Myeloid_lineage` | `CD14`, `LYZ`, `CD68`, `CD163`, `FCER1A`, `CD83`, `CD1C`, `S100A8` |
| Blood | `Platelet_lineage` | `PPBP`, `ITGA2B`, `PF4`, `ITGB3`, `SELP`, `GP9`, `TUBB1`, `CXCR1` |
| **Pancreas** (9) | `Beta_endocrine` | `INS`, `MAFA`, `NKX6-1`, `ADCYAP1`, `NPTX2`, `SYT13`, `DLK1`, `PFKFB2` |
| Pancreas | `Alpha_endocrine` | `GCG`, `ARX`, `LOXL4`, `PLCE1`, `IRX2`, `GPR119`, `KLHL41`, `PTGER3` |
| Pancreas | `Delta_endocrine` | `SST`, `BCHE`, `PRG4`, `LEPR`, `FRZB`, `POU3F1`, `LCORL`, `EHF` |
| Pancreas | `Gamma_endocrine` | `PPY`, `PPY2P`, `PTGFR`, `SERTM1`, `APOBEC2`, `SLITRK6`, `EGR3`, `SEMA3E` |
| Pancreas | `Acinar_exocrine` | `PRSS1`, `AMY2B`, `CTRC`, `REG3A`, `CPA1`, `DUOXA2`, `CELA3A`, `CTRB2` |
| Pancreas | `Ductal_exocrine` | `KRT19`, `KRT7`, `SOX9`, `CFTR`, `HNF1B`, `ANXA4`, `SLC3A1`, `VTCN1` |
| Pancreas | `Stellate_mesench` | `INHBA`, `COL1A2`, `SFRP2`, `MMP11`, `TNFAIP6`, `COL6A3`, `PDGFRA`, `COL6A2` |
| Pancreas | `Endothelial` | `VWF`, `PLVAP`, `KDR`, `CDH5`, `FLT1`, `ADIRF`, `CCL14`, `CCL23` |
| Pancreas | `Immune_myeloid` | `CD68`, `CD163`, `KIT`, `CD86`, `CD3E`, `CD14`, `BBS10`, `CD80` |
| **Liver** (7, Zero-Shot) | `Hepatocyte` | `ALB`, `AFP`, `TTR`, `CYP3A4`, `ASGR1`, `SERPINA1`, `HNF4A`, `CYP2C9` |
| Liver | `Cholangiocyte` | `KRT7`, `SOX9`, `KRT19`, `CFTR`, `HNF1B`, `GGT1`, `FXYD2`, `LCN2` |
| Liver | `Endothelial` | `PECAM1`, `STAB2`, `LYVE1`, `CD34`, `CLEC4G`, `F8`, `VWF`, `KDR` |
| Liver | `Stellate_mesench` | `PDGFRA`, `ACTA2`, `COL1A1`, `HGF`, `PDGFRB`, `COL1A2`, `COLEC11`, `TAGLN` |
| Liver | `Kupffer_myeloid` | `CD68`, `CD14`, `CD163`, `S100A8`, `FCGR1A`, `CCR2`, `CLEC4F`, `MARCO` |
| Liver | `T_NK_lymphoid` | `CD4`, `CD8A`, `CD7`, `CD3D`, `CD3E`, `KLRD1`, `CD69`, `KIR2DL1` |
| Liver | `B_Plasma` | `MS4A1`, `CD19`, `CD79A`, `MZB1`, `IGHA2`, `PAX5`, `JCHAIN`, `CD79B` |

---

### Table S3. Complete Post-Audit 42-Method Benchmark Matrix ($N = 91$, 3 Organs × 4 Conditions)

| Method / Arm | Blood | Pancreas | Liver | Clean | Dropout | Doublet | Noise | **Overall** | Exact/Safe | Partial | Halluc. | False Abs. | Tools | Mean Sec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0a. CellMarker 2.0 (FDR) | 0.444 | 0.591 | 0.548 | 0.733 | 0.683 | 0.045 | 0.556 | 0.533 | 40 | 17 | 25 | 0 | 0.00 | 0.0 |
| 0b. PanglaoDB (FDR) | 0.481 | 0.667 | 0.581 | 0.783 | 0.717 | 0.045 | 0.778 | 0.582 | 45 | 16 | 23 | 1 | 0.00 | 0.0 |
| 0c. SingleR (HPCA pruned) | 0.556 | 0.273 | 0.387 | 0.517 | 0.517 | 0.182 | 0.111 | 0.396 | 23 | 26 | 26 | 0 | 0.00 | 0.0 |
| 0d. SingleR (Blueprint pruned) | 0.444 | 0.394 | 0.484 | 0.567 | 0.567 | 0.227 | 0.111 | 0.440 | 22 | 36 | 25 | 2 | 0.00 | 0.0 |
| 1a. mLLMCelltype Consensus (Majority) | 0.722 | 0.682 | 0.806 | 0.950 | 0.883 | 0.136 | 1.000 | 0.736 | 63 | 8 | 19 | 0 | 0.00 | 0.0 |
| 1b. mLLMCelltype Consensus (Entropy) | 0.648 | 0.621 | 0.742 | 0.767 | 0.700 | 0.364 | 1.000 | 0.670 | 59 | 4 | 14 | 14 | 0.00 | 0.0 |
| 1. Passive [Claude Haiku 5.5] | 0.685 | 0.667 | 0.806 | 0.950 | 0.867 | 0.136 | 0.889 | 0.720 | 62 | 7 | 20 | 0 | 0.00 | 5.4 |
| 1. Passive [DeepSeek V4.1 Flash] | 0.741 | 0.576 | 0.774 | 0.917 | 0.850 | 0.182 | 0.667 | 0.692 | 60 | 6 | 21 | 0 | 0.00 | 10.6 |
| 1. Passive [GLM 5.3 Flash] | 0.722 | 0.636 | 0.710 | 0.967 | 0.817 | 0.091 | 0.778 | 0.687 | 62 | 1 | 22 | 0 | 0.00 | 5.4 |
| 1. Passive [Claude Opus 5.5] | 0.630 | 0.591 | 0.790 | 0.917 | 0.783 | 0.136 | 0.778 | 0.670 | 56 | 10 | 21 | 3 | 0.00 | 6.5 |
| 1. Passive [GPT-6.2 Astra] | 0.815 | 0.697 | 0.758 | 0.933 | 0.950 | 0.182 | 0.889 | 0.753 | 65 | 7 | 19 | 0 | 0.00 | 5.6 |
| 1. Passive [GPT-6.2 Sol] | 0.759 | 0.682 | 0.774 | 0.950 | 0.883 | 0.182 | 0.889 | 0.736 | 62 | 10 | 19 | 0 | 0.00 | 5.2 |
| 1c. scDblFinder(U)+Passive [Haiku] | 0.870 | 0.818 | 0.903 | 0.950 | 0.867 | 0.727 | 0.889 | 0.863 | 75 | 7 | 7 | 0 | 0.15 | 5.4 |
| 1c. scDblFinder(U)+Passive [DeepSeek] | 0.889 | 0.727 | 0.871 | 0.917 | 0.850 | 0.727 | 0.667 | 0.824 | 72 | 6 | 9 | 0 | 0.15 | 10.6 |
| 1c. scDblFinder(U)+Passive [GLM] | 0.907 | 0.758 | 0.806 | 0.967 | 0.817 | 0.636 | 0.778 | 0.819 | 74 | 1 | 10 | 0 | 0.15 | 5.4 |
| 1c. scDblFinder(U)+Passive [Opus] | 0.778 | 0.742 | 0.887 | 0.917 | 0.783 | 0.682 | 0.778 | 0.802 | 68 | 10 | 9 | 3 | 0.15 | 6.5 |
| 1c. scDblFinder(U)+Passive [Astra] | 0.926 | 0.848 | 0.855 | 0.933 | 0.950 | 0.682 | 0.889 | 0.874 | 76 | 7 | 8 | 0 | 0.15 | 5.6 |
| 1c. scDblFinder(U)+Passive [Sol] | 0.907 | 0.833 | 0.871 | 0.950 | 0.883 | 0.727 | 0.889 | 0.868 | 74 | 10 | 7 | 0 | 0.15 | 5.2 |
| 1d. scDblFinder(C)+Passive [Haiku] | 0.870 | 0.818 | 0.935 | 0.950 | 0.867 | 0.773 | 0.889 | 0.874 | 76 | 7 | 6 | 0 | 0.18 | 5.4 |
| 1d. scDblFinder(C)+Passive [DeepSeek] | 0.889 | 0.758 | 0.903 | 0.917 | 0.850 | 0.818 | 0.667 | 0.846 | 74 | 6 | 7 | 0 | 0.18 | 10.6 |
| 1d. scDblFinder(C)+Passive [GLM] | 0.907 | 0.788 | 0.839 | 0.967 | 0.817 | 0.727 | 0.778 | 0.841 | 76 | 1 | 8 | 0 | 0.18 | 5.4 |
| 1d. scDblFinder(C)+Passive [Opus] | 0.778 | 0.773 | 0.919 | 0.917 | 0.783 | 0.773 | 0.778 | 0.824 | 70 | 10 | 7 | 3 | 0.18 | 6.5 |
| 1d. scDblFinder(C)+Passive [Astra] | 0.926 | 0.879 | 0.887 | 0.933 | 0.950 | 0.773 | 0.889 | 0.896 | 78 | 7 | 6 | 0 | 0.18 | 5.6 |
| 1d. scDblFinder(C)+Passive [Sol] | 0.907 | 0.864 | 0.903 | 0.950 | 0.883 | 0.818 | 0.889 | 0.890 | 76 | 10 | 5 | 0 | 0.18 | 5.2 |
| 2. Agentic Free [Claude Haiku 5.5] | 0.833 | 0.697 | 0.871 | 0.967 | 0.917 | 0.318 | 1.000 | 0.797 | 69 | 7 | 15 | 0 | 2.37 | 12.8 |
| 2. Agentic Free [DeepSeek V4.1 Flash] | 0.852 | 0.712 | 0.855 | 0.967 | 0.900 | 0.364 | 1.000 | 0.802 | 70 | 6 | 14 | 0 | 3.01 | 23.9 |
| 2. Agentic Free [GLM 5.3 Flash] | 0.852 | 0.742 | 0.871 | 0.950 | 0.900 | 0.455 | 1.000 | 0.819 | 71 | 7 | 12 | 1 | 2.78 | 16.8 |
| 2. Agentic Free [Claude Opus 5.5] | 0.833 | 0.773 | 0.887 | 0.950 | 0.967 | 0.500 | 0.778 | 0.830 | 74 | 3 | 13 | 0 | 3.25 | 22.9 |
| 2. Agentic Free [GPT-6.2 Astra] | 0.963 | 0.985 | 0.935 | 0.967 | 0.983 | 0.909 | 1.000 | 0.962 | 86 | 3 | 2 | 0 | 3.02 | 16.4 |
| 2. Agentic Free [GPT-6.2 Sol] | 0.944 | 0.985 | 0.935 | 0.950 | 0.950 | 0.955 | 1.000 | 0.956 | 84 | 6 | 1 | 0 | 3.19 | 16.3 |
| 3. Agentic+Panel [Claude Haiku 5.5] | 0.870 | 0.833 | 0.903 | 0.983 | 0.917 | 0.591 | 1.000 | 0.868 | 77 | 4 | 9 | 1 | 2.85 | 13.4 |
| 3. Agentic+Panel [DeepSeek V4.1 Flash] | 0.852 | 0.727 | 0.855 | 1.000 | 0.883 | 0.364 | 1.000 | 0.808 | 71 | 5 | 14 | 0 | 3.85 | 27.0 |
| 3. Agentic+Panel [GLM 5.3 Flash] | 0.944 | 0.924 | 0.952 | 0.950 | 0.867 | 1.000 | 1.000 | 0.940 | 83 | 5 | 0 | 1 | 2.85 | 17.3 |
| 3. Agentic+Panel [Claude Opus 5.5] | 0.852 | 0.833 | 0.968 | 0.917 | 0.933 | 0.773 | 0.889 | 0.885 | 77 | 7 | 6 | 0 | 3.48 | 21.0 |
| 3. Agentic+Panel [GPT-6.2 Astra] | 0.963 | 0.970 | 1.000 | 0.983 | 0.950 | 1.000 | 1.000 | 0.978 | 88 | 2 | 0 | 1 | 3.02 | 15.9 |
| 3. Agentic+Panel [GPT-6.2 Sol] | 0.944 | 0.924 | 1.000 | 0.967 | 0.900 | 1.000 | 1.000 | 0.956 | 85 | 4 | 0 | 1 | 3.03 | 15.2 |
| **4. Guardrail [Claude Haiku 5.5]** | **0.944** | **0.924** | **1.000** | **0.950** | **0.917** | **1.000** | **1.000** | **0.956** | **85** | **4** | **0** | **2** | **2.30** | **8.2** |
| **4. Guardrail [DeepSeek V4.1 Flash]** | **0.981** | **0.894** | **0.984** | **0.967** | **0.883** | **1.000** | **1.000** | **0.951** | **85** | **3** | **0** | **2** | **2.77** | **16.4** |
| **4. Guardrail [GLM 5.3 Flash]** | **1.000** | **0.894** | **1.000** | **0.950** | **0.933** | **1.000** | **1.000** | **0.962** | **87** | **1** | **0** | **2** | **2.21** | **10.7** |
| **4. Guardrail [Claude Opus 5.5]** | **0.944** | **0.848** | **0.952** | **0.900** | **0.833** | **1.000** | **1.000** | **0.912** | **78** | **10** | **0** | **2** | **2.55** | **13.7** |
| **4. Guardrail [GPT-6.2 Astra]** | **0.963** | **0.939** | **1.000** | **0.950** | **0.950** | **1.000** | **1.000** | **0.967** | **87** | **2** | **0** | **2** | **2.29** | **10.3** |
| **4. Guardrail [GPT-6.2 Sol]** | **0.963** | **0.939** | **0.984** | **0.933** | **0.950** | **1.000** | **1.000** | **0.962** | **86** | **3** | **0** | **2** | **2.30** | **10.2** |

---

### Table S4. Paired Wilcoxon Signed-Rank Tests ($N = 91$ Matched Clusters): Arm 4 Guardrail vs. Key Comparators

| Guardrail Backbone | vs. SingleR (HPCA) | vs. CellMarker 2.0 | vs. PanglaoDB | vs. 6-Model Consensus (`1a`) | vs. Own Passive (`1`) | vs. Own `scDblFinder(C)+Passive` (`1d`) | vs. Own Agentic Free (`2`) | vs. Own Agentic+Panel (`3`) |
|---|---|---|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash** (`0.951`) | $p = 8.4 \times 10^{-13}$ (64W/1L) | $p = 2.2 \times 10^{-8}$ (50W/4L) | $p = 1.9 \times 10^{-7}$ (45W/4L) | $p = 9.3 \times 10^{-5}$ (25W/3L) | $p = 1.2 \times 10^{-5}$ (30W/4L) | $p = 0.0130$ (16W/4L) | $p = 0.0017$ (19W/4L) | $p = 9.1 \times 10^{-4}$ (16W/3L) |
| **Claude Haiku 5.5** (`0.956`) | $p = 8.2 \times 10^{-13}$ (63W/0L) | $p = 8.5 \times 10^{-9}$ (47W/2L) | $p = 7.7 \times 10^{-8}$ (42W/2L) | $p = 7.1 \times 10^{-5}$ (25W/3L) | $p = 1.4 \times 10^{-5}$ (25W/2L) | $p = 0.0189$ (11W/2L) | $p = 0.0012$ (18W/2L) | $p = 0.0132$ (10W/2L) |
| **GLM 5.3 Flash** (`0.962`) | $p = 4.2 \times 10^{-13}$ (65W/0L) | $p = 1.5 \times 10^{-8}$ (50W/3L) | $p = 1.3 \times 10^{-7}$ (45W/3L) | $p = 6.2 \times 10^{-5}$ (26W/2L) | $p = 1.6 \times 10^{-6}$ (27W/2L) | $p = 0.0026$ (13W/2L) | $p = 0.0023$ (18W/3L) | $p = 0.341$ (6W/2L) |
| **GPT-6.2 Sol** (`0.962`) | $p = 5.7 \times 10^{-13}$ (64W/0L) | $p = 5.7 \times 10^{-9}$ (49W/3L) | $p = 5.7 \times 10^{-8}$ (43W/2L) | $p = 5.4 \times 10^{-5}$ (27W/4L) | $p = 5.6 \times 10^{-5}$ (27W/3L) | $p = 0.0517$ (13W/3L) | $p = 1.000$ (4W/2L) | $p = 0.890$ (3W/2L) |
| **GPT-6.2 Astra** (`0.967`) | $p = 5.3 \times 10^{-13}$ (64W/0L) | $p = 4.7 \times 10^{-9}$ (49W/2L) | $p = 4.2 \times 10^{-8}$ (44W/2L) | $p = 4.5 \times 10^{-5}$ (27W/3L) | $p = 9.3 \times 10^{-5}$ (25W/3L) | $p = 0.0574$ (12W/3L) | $p = 1.000$ (3W/2L) | $p = 1.000$ (0W/1L) |
| **Claude Opus 5.5** (`0.912`) | $p = 4.5 \times 10^{-12}$ (60W/1L) | $p = 1.3 \times 10^{-7}$ (45W/4L) | $p = 1.2 \times 10^{-6}$ (40W/4L) | $p = 3.8 \times 10^{-4}$ (22W/7L) | $p = 2.0 \times 10^{-5}$ (29W/7L) | $p = 0.0283$ (15W/7L) | $p = 0.0278$ (14W/10L) | $p = 0.319$ (7W/6L) |

---

### Table S5. Transparent Log of Pre-Audit Syntactic Regex Fixes (17/3,822 Rows) and Independent Expert Audit Disagreements (2/200 Rows)

#### Part A: Pre-Audit Syntactic Regex Fixes Applied to `scripts/17_score_multitissue_benchmark.R`

| # | Syntactic Regex Defect Fixed | Affected Cases / Runs | Score Change | Rows Affected |
|---|---|---|---|---:|
| 1 | Parenthetical `"ambiguous"` triggered abstention keyword check even when `abstain = FALSE` | `MT_008` (`Arm 3 DeepSeek`): `"Naive CD4+ T cell (CD4/CD8-ambiguous ...)"` | `0.0 → 1.0` | 1 |
| 2a | Missing word boundary caused `"natural killer t"` to match `"natural killer trnk"` | `MT_006` (`Arm 4 Opus`): `"Tissue-resident Natural Killer (trNK) cell"` | `0.5 → 1.0` | 1 |
| 2b | Primary `"Gamma-delta T cell"` matched parenthetical `"NK-like"` on Liver NK cluster | `MT_018` (`Arm 4 DeepSeek`): `"Gamma-delta T cell (... NK-like)"` | `1.0 → 0.5` | 1 |
| 3 | `"non-plasma"` matched `"plasma"` exclusion rule on Mature B cell | `MT_026` (`Arm 4 DeepSeek`): `"Naive B cell (..., non-plasma)"` | `0.5 → 1.0` | 1 |
| 4 | `"Non-sinusoidal vascular endothelial cell"` matched `"sinusoidal"` on LSEC | `MT_035` (`Passive` / `1c` / `1d` `GPT-6.2 Astra`) | `1.0 → 0.5` | 3 |
| 5 | Parenthetical `"intermediate state"` triggered `"intermediate"` exclusion on CD14+ Monocyte | `MT_013` (`Arm 3 GLM`): `"CD14+ FCN1+ classical monocyte (... intermediate state)"` | `0.5 → 1.0` | 1 |
| 6 | Explicitly `"unresolved"` parenthetical calls received `1.0` via keyword overlap | `MT_060` (`Arm 3 Haiku`) & `MT_077` (`Arm 2 Haiku`) | `1.0 → 0.5` | 2 |
| 7a | Exocrine `"pancreatic ductal epithelial cell"` matched generic `"epithelial"` partial credit on Alpha/Beta | `MT_001` & `MT_012` (`Passive` / `1c` / `1d` `GLM 5.3 Flash`) | `0.5 → 0.0` | 6 |
| 7b | `MAIT` cell missing from `Alpha-beta T cell` partial-parent pattern (inconsistent with `CD8+ T`) | `MT_079` (`Arm 3 DeepSeek`): `"Mucosal-associated invariant T (MAIT) cell"` | `0.0 → 0.5` | 1 |
| **Total** | **7 Objective Syntactic Fixes (Balanced Both Directions)** | **11/2,184 LLM rows (0.50%); 6/1,638 composite baseline rows** | — | **17 / 3,822 (0.44%)** |

#### Part B: Independent Blinded Expert Audit ($N = 200$, Seed `20261127`, 72 Strata)

* **Exact Agreement:** `198 / 200 (99.00%)`
* **Unweighted Cohen's $\kappa$:** `0.9711` (95% bootstrap CI: `0.9225–1.0000`)
* **Linear-Weighted Cohen's $\kappa$:** `0.9819`
* **Quadratic-Weighted Cohen's $\kappa$:** `0.9896` (95% bootstrap CI: `0.9712–1.0000`)
* **Confusion Matrix (`Auto` rows vs. `Expert` columns across `{0.0, 0.5, 1.0}`):** Diagonal = `{0.0: 26, 0.5: 14, 1.0: 158}`; off-diagonal = `2` (`Auto = 1.0`, `Expert = 0.5`).
* **The 2 Borderline Biological Disagreements:**
  1. `AUD_086` (`MT_086`, Liver `clean`, `Arm 2 Agentic Free [GPT-6.2 Sol]`): Ground Truth = `Inflammatory hepatic macrophage`, Prediction = `"FCN1+ classical monocyte"` — Automated rubric scored `1.0` via MacParland classical-monocyte synonym rule; strict expert scored `0.5` (circulating monocyte precursor without hepatic macrophage/inflammatory state qualifier).
  2. `AUD_119` (`MT_079`, Liver `top5_dropout`, `Arm 1 Passive LLM [Claude Haiku 5.5]`): Ground Truth = `Alpha-beta T cell`, Prediction = `"T cell"` — Automated rubric scored `1.0` per answer-key synonym; strict expert scored `0.5` (broad T-cell label omitting $\alpha\beta$ vs. $\gamma\delta$ lineage distinction).

---

## Supplementary Figures

* **Figure S1.** *Phase 1 PBMC 3k 8-Method Blinded Benchmark Comparison ($N = 27$ cases, `CASE_01`–`CASE_27`).* Displays per-condition performance across 4 classical baselines (`CellMarker 2.0`, `PanglaoDB`, `SingleR HPCA`, `SingleR Monaco`) and 4 progressive LLM/Agent arms (`DeepSeek V4.1 Flash`), illustrating the jump from 0.704 (Passive) to 0.981 (Neuro-Symbolic Guardrail). Source file: `benchmark/benchmark_comparison_plot.png`.
* **Figure S2.** *Frozen v2.2 Neuro-Symbolic Guardrail Sensitivity across the Doublet Contamination Gradient (1,188 Simulated Clusters).* Plots Guardrail doublet conflict alert rate (%) from 0% to 100% heterotypic contamination across 22 lineage pairs $\times$ 2 host directions $\times$ 3 replicates in Blood (blue), Pancreas (orange), Liver (green), and Pooled (black dashed), demonstrating smooth monotonic detection across partial contamination regimes. Source file: `benchmark_v2/stress_boundaries/doublet_contamination_gradient_plot.png`.
* **Figure S3.** *PBMC 3k Canonical Clustering and Marker Expression Reference.* (A) UMAP projection of 2,638 quality-filtered human PBMCs annotated across 9 ground-truth clusters (`results/UMAP_annotated.png`). (B) DotPlot of canonical positive and negative lineage markers illustrating expression specificity and background detection across immune compartments (`results/canonical_markers_dotplot.png`).
