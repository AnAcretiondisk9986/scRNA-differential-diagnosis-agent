# Elsevier LaTeX (`elsarticle`) Compilation Guide

## Option 1: Overleaf (Recommended, Zero Local Setup)
1. Upload `elsarticle_submission_v2.0.0.zip` (or zip this entire `latex_elsarticle/` folder) to Overleaf via **New Project -> Upload Project**.
2. Set the main document to `manuscript_elsarticle.tex` (Compiler: `pdfLaTeX`, TeX Live 2023+).
3. Replace `[Author Name]`, `[Department / Institution]`, and `[corresponding.email@institution.edu]` in `manuscript_elsarticle.tex` and `supplementary_elsarticle.tex`.
4. Compile to generate camera-ready Elsevier preprint PDF.

## Option 2: Local TeX Live / MiKTeX
```bash
pdflatex manuscript_elsarticle.tex
bibtex manuscript_elsarticle
pdflatex manuscript_elsarticle.tex
pdflatex manuscript_elsarticle.tex

pdflatex supplementary_elsarticle.tex
pdflatex supplementary_elsarticle.tex
```

## Included Files
- `manuscript_elsarticle.tex`: Main IMRaD manuscript using `elsarticle` (`preprint,12pt,number,sort&compress`), structured abstract, Elsevier Highlights (<= 85 chars each), Tables 1-4, and Figures 1-6.
- `references.bib`: 20 verified DOI BibTeX entries (`elsarticle-num`).
- `supplementary_elsarticle.tex`: Supplementary Methods S1-S4, Tables S1-S5, and Figures S1-S3.
- `figures/`: High-resolution 300-DPI PNGs (`Fig1.png`–`Fig6.png`, `FigS1.png`, `FigS2.png`, `FigS3A.png`, `FigS3B.png`).
