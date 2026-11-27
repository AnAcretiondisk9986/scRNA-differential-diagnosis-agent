# Submission Package Checklist (`v2.0.0`)

Before uploading to **Elsevier Editorial Manager** (*Computers in Biology and Medicine* / *Journal of Biomedical Informatics*) or **bioRxiv**, fill in the 3 personal metadata placeholders (search `[Author`, `[Department`, `[corresponding.email` in the Word/LaTeX files):

1. `[Author Name]` -> Full author name(s) & ORCID
2. `[Department / Institution]` / `[City, Country]` -> Affiliation(s)
3. `[corresponding.email@institution.edu]` -> Corresponding author email

## Ready-to-Upload Directories

### 1. Elsevier Word Submission (`word_elsevier/`)
- `Title_Page.docx` — Separate Title Page (Authors, Affiliations, CRediT, Ethics, Funding, Competing Interests)
- `Highlights.docx` — 5 Elsevier Highlights bullets (all verified <= 85 characters including spaces)
- `Manuscript_Elsevier.docx` — Full IMRaD manuscript with formatted Tables 1–4, embedded 300-DPI Figures 1–6, and References 1–20
- `Supplementary_Materials_Elsevier.docx` — Supplementary Methods S1–S4, Tables S1–S5 (landscape for wide S3/S4), and Figures S1–S3
- `Cover_Letter_CBM.docx` / `Cover_Letter_CBM.md` — Cover letter tailored for *Computers in Biology and Medicine* (0-APC subscription track)

### 2. Elsevier LaTeX (`latex_elsarticle/` & `release_assets/elsarticle_latex_submission_v2.0.0.zip`)
- `manuscript_elsarticle.tex` (`elsarticle` `preprint,12pt,number,sort&compress`)
- `references.bib` (20 verified DOI BibTeX entries)
- `supplementary_elsarticle.tex`
- `figures/` (`Fig1.png`–`Fig6.png`, `FigS1.png`, `FigS2.png`, `FigS3A.png`, `FigS3B.png`)
- `README_COMPILE.md` (Overleaf 1-click upload & local `pdflatex + bibtex` commands)

### 3. bioRxiv Preprint PDFs (`biorxiv_preprint/`)
- `bioRxiv_Preprint_Manuscript.pdf` — Camera-ready single-column academic preprint PDF with inline Figures 1–6 and Tables 1–4
- `bioRxiv_Supplementary_Materials.pdf` — Camera-ready Supplementary PDF with landscape Tables S3/S4 and Figures S1–S3

### 4. Zenodo Archival DOI Steps (After GitHub Release `v2.0.0`)
1. Sign in to https://zenodo.org with your GitHub account (`AnAcretiondisk9986`).
2. Go to **GitHub -> Enable** for `scRNA-differential-diagnosis-agent`.
3. Because `v2.0.0` is published as a GitHub Release, Zenodo will mint a permanent citable DOI automatically (or click *Create release* for `v2.0.1` if enabling Zenodo after `v2.0.0`).
