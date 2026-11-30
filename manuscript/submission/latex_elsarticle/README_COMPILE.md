# Elsevier LaTeX (`elsarticle`) Compilation Guide — *Computer Methods and Programs in Biomedicine* (v2.4.1)

**Title:** A Deterministic Cluster-Level Abstention Layer for LLM-Based Single-Cell RNA-seq Annotation  
**Author:** Yingkun Huang (Wenzhou Medical University, Wenzhou, China, `HuangYingkun0822@wmu.edu.cn`)

## Included Files
- `manuscript_elsarticle.tex`: Official Elsevier review submission (`preprint,12pt,number,sort&compress` with line numbers & Highlights; 242-word Structured Abstract, 3,387-word Main Body, Tables 1–4, Figures 1–4).
- `manuscript_elsarticle_twocol.tex`: Official Elsevier published two-column journal proof (`final,5p,times,twocolumn`).
- `supplementary_elsarticle.tex`: Supplementary Methods S1–S4, Tables S1A–S12, and Figures S1–S6.
- `references.bib`: Verified DOI BibTeX entries (`elsarticle-num`; 42 cited in Main Text, 1 in Supplement).
- `figures/`: 300-DPI PNGs (`Fig1.png`–`Fig4.png`, `FigS1.png`–`FigS6.png`, `Graphical_Abstract_CMPB.png`).
- Pre-compiled PDFs generated locally via Tectonic (XeTeX + BibTeX): `manuscript_elsarticle.pdf`, `manuscript_elsarticle_twocol.pdf`, `supplementary_elsarticle.pdf`.

## Compile Locally or on Overleaf
- **Overleaf**: Upload `elsarticle_latex_submission_v2.4.1.zip` -> select `manuscript_elsarticle.tex` (or `manuscript_elsarticle_twocol.tex`) -> compile with `pdfLaTeX` or `XeLaTeX`.
- **Local TeX Live / MiKTeX**:
  ```bash
  pdflatex manuscript_elsarticle.tex && bibtex manuscript_elsarticle && pdflatex manuscript_elsarticle.tex && pdflatex manuscript_elsarticle.tex
  ```
