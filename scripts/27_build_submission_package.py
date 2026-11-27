#!/usr/bin/env python3
"""
Build complete publication submission packages from manuscript_draft.md and
supplementary_materials.md:
  1. Elsevier LaTeX (elsarticle) package (.tex, .bib, figures/, README_COMPILE.md)
  2. Elsevier Word (.docx) package (Title_Page, Highlights, Manuscript, Supplementary, Cover_Letter)
  3. bioRxiv Preprint PDFs (Main Manuscript + Supplementary Materials via headless Chrome)
  4. Reproducible ZIP bundles for GitHub Release v2.0.0 / Overleaf upload

Zero external network dependencies; uses python-docx, Pillow, PyMuPDF (fitz), and local Chrome/Edge.
"""

from __future__ import annotations

import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List, Tuple

import docx
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(r"D:\探索")
MANUSCRIPT_DIR = ROOT / "manuscript"
SUB_DIR = MANUSCRIPT_DIR / "submission"
LATEX_DIR = SUB_DIR / "latex_elsarticle"
LATEX_FIG_DIR = LATEX_DIR / "figures"
WORD_DIR = SUB_DIR / "word_elsevier"
BIORXIV_DIR = SUB_DIR / "biorxiv_preprint"
DIST_DIR = SUB_DIR / "release_assets"

MAIN_MD = MANUSCRIPT_DIR / "manuscript_draft.md"
SUPP_MD = MANUSCRIPT_DIR / "supplementary_materials.md"

REPO_URL = "https://github.com/AnAcretiondisk9986/scRNA-differential-diagnosis-agent"
VERSION_TAG = "v2.0.0"

# Strictly verified <= 85 characters per bullet (including spaces) per Elsevier CBM guidelines
ELSEVIER_HIGHLIGHTS = [
    "Blinded 3-organ, 91-cluster scRNA-seq benchmark across 6 fast and SOTA LLMs.",
    "Passive LLMs and 6-model consensus hallucinate on 81.8%-90.9% of doublets.",
    "Soft conflict alerts trigger Tool-Alert Override Bias even in SOTA models (22.7%).",
    "Zero-handcoded symbolic guardrails reach 0.951-0.967 pooled and 1.000 on Liver.",
    "Single-cell co-expression separates physical doublets from mixtures (AUROC 0.985).",
]
for _h in ELSEVIER_HIGHLIGHTS:
    assert len(_h) <= 85, f"Highlight exceeds 85 chars ({len(_h)}): {_h}"

FIG_SOURCES = {
    "Fig1.png": ROOT / "benchmark_v2" / "multitissue_main_figure.png",
    "Fig2.png": ROOT / "benchmark_v2" / "cross_model_condition_plot.png",
    "Fig3.png": ROOT / "benchmark_v2" / "sota_override_rate_plot.png",
    "Fig4.png": ROOT / "benchmark_v2" / "stress_boundaries" / "scdblfinder_vs_guardrail_plot.png",
    "Fig5.png": ROOT / "benchmark_v2" / "stress_boundaries" / "coexpr_doublet_vs_undercluster_plot.png",
    "Fig6.png": ROOT / "benchmark_v2" / "sensitivity" / "hyperparam_sensitivity_heatmap.png",
    "FigS1.png": ROOT / "benchmark" / "benchmark_comparison_plot.png",
    "FigS2.png": ROOT / "benchmark_v2" / "stress_boundaries" / "doublet_contamination_gradient_plot.png",
    "FigS3A.png": ROOT / "results" / "UMAP_annotated.png",
    "FigS3B.png": ROOT / "results" / "canonical_markers_dotplot.png",
}

BIB_KEYS = {
    1: "luecken2019",
    2: "pasquini2021",
    3: "hu2023",
    4: "franzen2019",
    5: "aran2019",
    6: "hou2024",
    7: "yang2026",
    8: "germain2022",
    9: "mcginnis2019",
    10: "wolock2019",
    11: "zheng2017",
    12: "hao2024",
    13: "baron2016",
    14: "macparland2018",
    15: "mabbott2013",
    16: "monaco2019",
    17: "young2020",
    18: "fleming2023",
    19: "cohen1960",
    20: "cohen1968",
}

REFERENCES_BIB = r"""@article{luecken2019,
  author  = {Luecken, Malte D. and Theis, Fabian J.},
  title   = {Current best practices in single-cell {RNA-seq} analysis: a tutorial},
  journal = {Molecular Systems Biology},
  year    = {2019},
  volume  = {15},
  number  = {6},
  pages   = {e8746},
  doi     = {10.15252/msb.20188746}
}

@article{pasquini2021,
  author  = {Pasquini, Giovanni and Rojo Arias, Jesus Eduardo and Sch{\"a}fer, Patrick and Busskamp, Volker},
  title   = {Automated methods for cell type annotation on {scRNA-seq} data},
  journal = {Computational and Structural Biotechnology Journal},
  year    = {2021},
  volume  = {19},
  pages   = {961--969},
  doi     = {10.1016/j.csbj.2021.01.015}
}

@article{hu2023,
  author  = {Hu, Congxue and Li, Tengyue and Xu, Yingqi and Zhang, Xinxin and Li, Feng and Bai, Jing and Chen, Jing and Jiang, Wenqi and Yang, Kaiyue and Ou, Qi and Li, Xia and Wang, Peng and Zhang, Yunpeng},
  title   = {{CellMarker 2.0}: an updated database of manually curated cell markers in human/mouse and web tools based on {scRNA-seq} data},
  journal = {Nucleic Acids Research},
  year    = {2023},
  volume  = {51},
  number  = {D1},
  pages   = {D870--D876},
  doi     = {10.1093/nar/gkac947}
}

@article{franzen2019,
  author  = {Franz{\'e}n, Oscar and Gan, Li-Ming and Bj{\"o}rkegren, Johan L. M.},
  title   = {{PanglaoDB}: a web server for exploration of mouse and human single-cell {RNA} sequencing data},
  journal = {Database},
  year    = {2019},
  volume  = {2019},
  pages   = {baz046},
  doi     = {10.1093/database/baz046}
}

@article{aran2019,
  author  = {Aran, Dvir and Looney, Agnieszka P. and Liu, Leqian and Wu, Esther and Fong, Valerie and Hsu, Austin and Chak, Suzanna and Naikawadi, Ram P. and Wolters, Paul J. and Abate, Adam R. and Butte, Atul J. and Bhattacharya, Mallar},
  title   = {Reference-based analysis of lung single-cell sequencing reveals a transitional profibrotic macrophage},
  journal = {Nature Immunology},
  year    = {2019},
  volume  = {20},
  number  = {2},
  pages   = {163--172},
  doi     = {10.1038/s41590-018-0276-y}
}

@article{hou2024,
  author  = {Hou, Wenpin and Ji, Zhicheng},
  title   = {Assessing {GPT-4} for cell type annotation in single-cell {RNA-seq} analysis},
  journal = {Nature Methods},
  year    = {2024},
  volume  = {21},
  number  = {8},
  pages   = {1462--1465},
  doi     = {10.1038/s41592-024-02235-4}
}

@article{yang2026,
  author  = {Yang, Chen and Zhang, Xianyang and Chen, Jun},
  title   = {Large language model consensus substantially improves the cell type annotation accuracy for {scRNA-seq} data},
  journal = {Communications Biology},
  year    = {2026},
  doi     = {10.1038/s42003-026-10420-8},
  note    = {Preprint available on bioRxiv (2025)}
}

@article{germain2022,
  author  = {Germain, Pierre-Luc and Lun, Aaron and Garcia Meixide, Carlos and Macnair, Will and Robinson, Mark D.},
  title   = {Doublet identification in single-cell sequencing data using {scDblFinder} [version 2; peer review: 2 approved]},
  journal = {F1000Research},
  year    = {2022},
  volume  = {10},
  pages   = {979},
  doi     = {10.12688/f1000research.73600.2}
}

@article{mcginnis2019,
  author  = {McGinnis, Christopher S. and Murrow, Lyndsay M. and Gartner, Zev J.},
  title   = {{DoubletFinder}: doublet detection in single-cell {RNA} sequencing data using artificial nearest neighbors},
  journal = {Cell Systems},
  year    = {2019},
  volume  = {8},
  number  = {4},
  pages   = {329--337.e4},
  doi     = {10.1016/j.cels.2019.03.003}
}

@article{wolock2019,
  author  = {Wolock, Samuel L. and Lopez, Romain and Klein, Allon M.},
  title   = {Scrublet: computational identification of cell doublets in single-cell transcriptomic data},
  journal = {Cell Systems},
  year    = {2019},
  volume  = {8},
  number  = {4},
  pages   = {281--291.e9},
  doi     = {10.1016/j.cels.2018.11.005}
}

@article{zheng2017,
  author  = {Zheng, Grace X. Y. and Terry, Jessica M. and Belgrader, Phillip and Ryvkin, Paul and Bent, Zachary W. and Wilson, Ryan and Ziraldo, Solongo B. and Wheeler, Tobias D. and McDermott, Geoff P. and Zhu, Junjie and Gregory, Mark T. and Shuga, Joe and Montesclaros, Luz and Underwood, Jason G. and Masquelier, Donald A. and Nishimura, Stefanie Y. and Schnall-Levin, Michael and Wyatt, Paul W. and Hindson, Christopher M. and Bharadwaj, Rajiv and Wong, Alexander and Ness, Kevin D. and Beppu, Lan W. and Deeg, H. Joachim and McFarland, Christopher and Loeb, Keith R. and Valente, William J. and Ericson, Nolan G. and Stevens, Emily A. and Radich, Jerald P. and Mikkelsen, Tarjei S. and Hindson, Benjamin J. and Bielas, Jason H.},
  title   = {Massively parallel digital transcriptional profiling of single cells},
  journal = {Nature Communications},
  year    = {2017},
  volume  = {8},
  pages   = {14049},
  doi     = {10.1038/ncomms14049}
}

@article{hao2024,
  author  = {Hao, Yuhan and Stuart, Tim and Kowalski, Madeline H. and Choudhary, Saket and Hoffman, Paul and Hartman, Austin and Srivastava, Avi and Molla, Gesmira and Madad, Shaista and Fernandez-Granda, Carlos and Satija, Rahul},
  title   = {Dictionary learning for integrative, multimodal and scalable single-cell analysis},
  journal = {Nature Biotechnology},
  year    = {2024},
  volume  = {42},
  pages   = {293--304},
  doi     = {10.1038/s41587-023-01767-y}
}

@article{baron2016,
  author  = {Baron, Maayan and Veres, Adrian and Wolock, Samuel L. and Faust, Aubrey L. and Gaujoux, Renaud and Vetere, Amedeo and Ryu, Jennifer Hyoje and Wagner, Bridget K. and Shen-Orr, Shai S. and Klein, Allon M. and Melton, Douglas A. and Yanai, Itai},
  title   = {A single-cell transcriptomic map of the human and mouse pancreas reveals inter- and intra-cell population structure},
  journal = {Cell Systems},
  year    = {2016},
  volume  = {3},
  number  = {4},
  pages   = {346--360.e4},
  doi     = {10.1016/j.cels.2016.08.011}
}

@article{macparland2018,
  author  = {MacParland, Sonya A. and Liu, Jeff C. and Ma, Xue-Zhong and Innes, Brendan T. and Bartczak, Agata M. and Gage, Blair K. and Manuel, Justin and Khuu, Nicholas and Echeverri, Juan and Linares, Ivan and Gupta, Rahul and Cheng, Michael L. and Liu, Lewis Y. and Camat, Damra and Chung, Sai W. and Seliga, Rebecca K. and Shao, Zigong and Lee, Elizabeth and Ogawa, Shinichiro and Ogawa, Mina and Wilson, Michael D. and Fish, Jason E. and Selzner, Markus and Ghanekar, Anand and Grant, David and Greig, Paul and Sapisochin, Gonzalo and Selzner, Nazia and Winegarden, Neil and Adeyi, Oyedele and Keller, Gordon and Bader, Gary D. and McGilvray, Ian D.},
  title   = {Single cell {RNA} sequencing of human liver reveals distinct intrahepatic macrophage populations},
  journal = {Nature Communications},
  year    = {2018},
  volume  = {9},
  pages   = {4383},
  doi     = {10.1038/s41467-018-06318-7}
}

@article{mabbott2013,
  author  = {Mabbott, Neil A. and Baillie, J. Kenneth and Brown, Helen and Freeman, Tom C. and Hume, David A.},
  title   = {An expression atlas of human primary cells: inference of gene function from coexpression networks},
  journal = {BMC Genomics},
  year    = {2013},
  volume  = {14},
  pages   = {632},
  doi     = {10.1186/1471-2164-14-632}
}

@article{monaco2019,
  author  = {Monaco, Gianni and Lee, Bernett and Xu, Weili and Mustafah, Seri and Hwang, You Yi and Carr{\'e}, Christophe and Burdin, Nicolas and Visan, Lucian and Ceccarelli, Michele and Poidinger, Michael and Zippelius, Alfred and Pedro de Magalh{\~a}es, Jo{\~a}o and Larbi, Anis},
  title   = {{RNA-Seq} signatures normalized by {mRNA} abundance allow absolute deconvolution of human immune cell types},
  journal = {Cell Reports},
  year    = {2019},
  volume  = {26},
  number  = {6},
  pages   = {1627--1640.e7},
  doi     = {10.1016/j.celrep.2019.01.041}
}

@article{young2020,
  author  = {Young, Matthew D. and Behjati, Sam},
  title   = {{SoupX} removes ambient {RNA} contamination from droplet-based single-cell {RNA} sequencing data},
  journal = {GigaScience},
  year    = {2020},
  volume  = {9},
  number  = {12},
  pages   = {giaa151},
  doi     = {10.1093/gigascience/giaa151}
}

@article{fleming2023,
  author  = {Fleming, Stephen J. and Chaffin, Mark D. and Arduini, Alessandro and Akkad, Amer-Denis and Banks, Eric and Marioni, John C. and Philippakis, Anthony A. and Ellinor, Patrick T. and Babadi, Mehrtash},
  title   = {Unsupervised removal of systematic background noise from droplet-based single-cell experiments using {CellBender}},
  journal = {Nature Methods},
  year    = {2023},
  volume  = {20},
  pages   = {1323--1335},
  doi     = {10.1038/s41592-023-01943-7}
}

@article{cohen1960,
  author  = {Cohen, Jacob},
  title   = {A coefficient of agreement for nominal scales},
  journal = {Educational and Psychological Measurement},
  year    = {1960},
  volume  = {20},
  number  = {1},
  pages   = {37--46},
  doi     = {10.1177/001316446002000104}
}

@article{cohen1968,
  author  = {Cohen, Jacob},
  title   = {Weighted kappa: nominal scale agreement with provision for scaled disagreement or partial credit},
  journal = {Psychological Bulletin},
  year    = {1968},
  volume  = {70},
  number  = {4},
  pages   = {213--220},
  doi     = {10.1037/h0026256}
}
"""

COVER_LETTER_MD = """[Date: YYYY-MM-DD]

Editor-in-Chief
*Computers in Biology and Medicine* (Elsevier)

**Manuscript Title:** Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation

Dear Editor-in-Chief,

We are pleased to submit our original research manuscript, *"Neuro-Symbolic Active Differential-Diagnosis Agents Prevent Doublet Hallucination and Tool-Alert Override in Multi-Organ Single-Cell RNA-seq Annotation"*, for consideration as a Full-Length Original Research Article in *Computers in Biology and Medicine*.

Automated cell-type annotation in single-cell RNA sequencing (scRNA-seq) is rapidly shifting toward large language models (LLMs) such as `GPTCelltype` and multi-model ensembles (`mLLMCelltype`). However, existing evaluations predominantly test clean, unperturbed clusters and overlook whether passive LLMs or tool-using agents can abstain safely on heterotypic doublets, technical marker dropout, and dying-cell artifacts under strict blinding. In this work, we construct a globally blinded 3-organ human scRNA-seq stress-test benchmark ($N = 91$ clusters across Blood, Pancreas, and a strict zero-shot held-out Liver cohort; 21,801 cells) and systematically evaluate 42 method configurations across 6 LLM backbones spanning economical fast-tier (`DeepSeek V4.1 Flash`, `Claude Haiku 5.5`, `GLM 5.3 Flash`) and flagship frontier (`GPT-6.2 Sol`, `GPT-6.2 Astra`, `Claude Opus 5.5`) tiers (2,184 blinded agent runs, 0 errors).

Our study contributes four advances well aligned with the scope of *Computers in Biology and Medicine*:

1. **Failure of Passive Scaling and Multi-Model Consensus on Doublets:** Both single-turn passive LLMs (0.670–0.753) and 6-model `mLLMCelltype` consensus (0.736) hallucinate single-cell labels on 81.8%–90.9% of heterotypic doublets, while entropy gating (0.670) induces 14/60 false abstentions on valid clusters.
2. **Characterization of Two Unrecognized Agentic Failure Modes:** Trace analysis and causal ablation uncover *Genome-Annotation Missingness Misattribution* (conflating missing reference-genome rows such as `TRAC` in `hg19` with biological absence) and cross-tier *Tool-Alert Override Bias*, wherein even flagship frontier models (`Claude Opus 5.5`: 22.7%; `Claude Haiku 5.5`: 40.9%; `DeepSeek V4.1 Flash`: 63.6%) rationalize away explicit deterministic doublet warnings.
3. **Zero-Handcoded-Gene Neuro-Symbolic Gating with Zero-Shot Organ Transfer:** Dynamically mining tissue-adaptive mutually exclusive lineage panels from CellMarker 2.0 and PanglaoDB ($u_{\\text{glob}} \\le 0.10$, $\\ge 3\\times$ exclusivity, zero manual gene curation) and enforcing a deterministic Stage-1 guardrail eliminates negative-control hallucinations universally (0/31 across all 6 backbones), boosts fast-tier LLMs to 0.951–0.962—matching flagship SOTA models (0.962–0.967)—and achieves 0.952–1.000 on strict zero-shot held-out human Liver (paired Wilcoxon $p \\le 3.8 \\times 10^{-4}$ vs. 6-model consensus; median 95.6% across 180 hyperparameter configurations).
4. **Actionable Complementarity with `scDblFinder` and Mechanistic Doublet Triage (Tool #5):** Compared directly against `scDblFinder` (63.6%–72.7% doublet recall, 0% noise recall at default threshold), semantic gating captures asymmetric-UMI and solid-organ doublets plus 100% of noise artifacts. For flagged clusters, our ambient-robust intracellular conditional co-expression diagnostic (Tool #5) separates physical heterotypic doublets (remove) from under-clustered mixtures (re-cluster) with AUROC = 0.985 (97.9% accuracy). An independent blinded expert audit ($N = 200$) confirms 99.0% concordance with our scoring rubric (unweighted $\\kappa = 0.971$, quadratic-weighted $\\kappa = 0.990$).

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
"""


# ---------------------------------------------------------------------------
# Markdown AST Parser (headings, paragraphs, bullets, numbered lists, tables,
# display math, horizontal rules)
# ---------------------------------------------------------------------------

def parse_markdown_blocks(text: str) -> List[dict]:
    lines = text.splitlines()
    blocks: List[dict] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped == "---":
            blocks.append({"type": "hr"})
            i += 1
            continue
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            blocks.append({"type": "heading", "level": len(m_h.group(1)), "text": m_h.group(2).strip()})
            i += 1
            continue
        # Display math block $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            blocks.append({"type": "math", "text": stripped[2:-2].strip()})
            i += 1
            continue
        if stripped.startswith("$$"):
            math_lines = [stripped[2:]]
            i += 1
            while i < n and not lines[i].strip().endswith("$$"):
                math_lines.append(lines[i])
                i += 1
            if i < n:
                math_lines.append(lines[i].strip()[:-2])
                i += 1
            blocks.append({"type": "math", "text": "\n".join(math_lines).strip()})
            continue
        # Markdown pipe table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = []
            for ac in align_cells:
                if ac.endswith(":") and ac.startswith(":"):
                    aligns.append("center")
                elif ac.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            rows = []
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row)
                i += 1
            blocks.append({"type": "table", "header": header, "aligns": aligns, "rows": rows})
            continue
        # Bullet list
        if re.match(r"^[\*\-]\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*[\*\-]\s+", lines[i]):
                item_text = re.sub(r"^\s*[\*\-]\s+", "", lines[i]).strip()
                i += 1
                while i < n and lines[i].startswith("  ") and not re.match(r"^\s*[\*\-]\s+", lines[i]) and not lines[i].strip().startswith("$$"):
                    item_text += " " + lines[i].strip()
                    i += 1
                items.append(item_text)
            blocks.append({"type": "ul", "items": items})
            continue
        # Numbered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n:
                s = lines[i].strip()
                m_num = re.match(r"^(\d+)\.\s+(.*)$", s)
                if not m_num:
                    break
                num = int(m_num.group(1))
                item_text = m_num.group(2).strip()
                math_extra = None
                post_math_lines: List[str] = []
                i += 1
                while i < n and (lines[i].startswith("   ") or lines[i].startswith("  ")):
                    sub = lines[i].strip()
                    if sub.startswith("$$") and sub.endswith("$$"):
                        math_extra = sub[2:-2].strip()
                    elif sub:
                        if math_extra is not None:
                            post_math_lines.append(sub)
                        else:
                            item_text += " " + sub
                    i += 1
                items.append({
                    "num": num,
                    "text": item_text,
                    "math": math_extra,
                    "post_math": " ".join(post_math_lines) if post_math_lines else None,
                })
            blocks.append({"type": "ol", "items": items})
            continue
        # Normal paragraph (may span multiple non-empty lines)
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith("#")
                or nxt.startswith("|")
                or nxt.startswith("$$")
                or re.match(r"^[\*\-]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append({"type": "para", "text": " ".join(para_lines)})
    return blocks


# ---------------------------------------------------------------------------
# Rich Inline Converter for LaTeX, Word (docx), and HTML (bioRxiv PDF)
# ---------------------------------------------------------------------------

LATEX_UNICODE_MAP = [
    ("→", r"$\rightarrow$"),
    ("×", r"$\times$"),
    ("≤", r"$\le$"),
    ("≥", r"$\ge$"),
    ("±", r"$\pm$"),
    ("≈", r"$\approx$"),
    ("κ", r"$\kappa$"),
    ("Δ", r"$\Delta$"),
    ("ρ", r"$\rho$"),
    ("α", r"$\alpha$"),
    ("β", r"$\beta$"),
    ("γ", r"$\gamma$"),
    ("δ", r"$\delta$"),
    ("ε", r"$\varepsilon$"),
    ("–", "--"),
    ("—", "---"),
    ("−", "$-$"),
    ("ä", r'{\"a}'),
    ("ö", r'{\"o}'),
    ("é", r"{\'e}"),
    ("ã", r"{\~a}"),
]


def escape_latex_plain(s: str, in_code: bool = False) -> str:
    # Escape LaTeX specials outside math mode
    repl = [
        ("\\", r"\textbackslash{}"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("%", r"\%"),
        ("&", r"\&"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("^", r"\^{}"),
        ("~", r"\textasciitilde{}"),
        ("$", r"\$"),
    ]
    out = s
    for k, v in repl:
        out = out.replace(k, v)
    if in_code:
        out = out.replace("->", r"$\rightarrow$")
        out = out.replace("<=", r"$\le$")
        out = out.replace(">=", r"$\ge$")
    for u, rep in LATEX_UNICODE_MAP:
        out = out.replace(u, rep)
    return out


def convert_citations_to_latex(s: str) -> str:
    """Convert numeric bracket citations like [1, 2] or [8] into \\cite{...}."""
    def _repl(m: re.Match) -> str:
        inner = m.group(1)
        nums = [int(x.strip()) for x in inner.split(",")]
        if all(1 <= k <= 20 for k in nums):
            keys = ",".join(BIB_KEYS[k] for k in nums)
            return r"\cite{" + keys + "}"
        return m.group(0)
    # Only match [1], [1, 2], [1, 17, 18] preceded by space or non-bracket
    return re.sub(r"\[(\d{1,2}(?:,\s*\d{1,2})*)\]", _repl, s)


# ---------------------------------------------------------------------------
# Unified Recursive Inline Markdown + LaTeX Math AST Parser
# Handles arbitrary nesting: **bold with `code` and $math$**, *italic with $math$*, etc.
# ---------------------------------------------------------------------------

def parse_inline_ast(text: str) -> List[dict]:
    """Parse inline **bold**, *italic*, `code`, and $math$ into a clean AST."""
    nodes: List[dict] = []
    i = 0
    n = len(text)
    buf: List[str] = []

    def flush():
        if buf:
            nodes.append({"type": "text", "val": "".join(buf)})
            buf.clear()

    while i < n:
        ch = text[i]
        # 1. Inline math $...$
        if ch == "$" and (i == 0 or text[i - 1] != "\\"):
            end = text.find("$", i + 1)
            if end != -1:
                flush()
                nodes.append({"type": "math", "val": text[i + 1:end]})
                i = end + 1
                continue
        # 2. Inline code `...`
        if ch == "`":
            end = text.find("`", i + 1)
            if end != -1:
                flush()
                nodes.append({"type": "code", "val": text[i + 1:end]})
                i = end + 1
                continue
        # 3. Bold **...**
        if text.startswith("**", i):
            end = text.find("**", i + 2)
            if end != -1 and end > i + 2:
                flush()
                nodes.append({"type": "bold", "children": parse_inline_ast(text[i + 2:end])})
                i = end + 2
                continue
        # 4. Italic *...* (must not be followed by space or '*')
        if ch == "*" and not text.startswith("**", i) and i + 1 < n and text[i + 1] not in (" ", "\t", "*"):
            # Find matching single '*' outside $...$ and `...`
            j = i + 1
            in_m = False
            in_c = False
            found = -1
            while j < n:
                cj = text[j]
                if cj == "`" and not in_m:
                    in_c = not in_c
                elif cj == "$" and not in_c:
                    in_m = not in_m
                elif cj == "*" and not in_m and not in_c:
                    if text.startswith("**", j):
                        j += 2
                        continue
                    if text[j - 1] not in (" ", "\t"):
                        found = j
                        break
                j += 1
            if found != -1:
                flush()
                nodes.append({"type": "italic", "children": parse_inline_ast(text[i + 1:found])})
                i = found + 1
                continue
        buf.append(ch)
        i += 1
    flush()
    return nodes


def render_inline_latex(nodes: List[dict], allow_citations: bool = True) -> str:
    out = []
    for nd in nodes:
        t = nd["type"]
        if t == "text":
            out.append(_escape_and_cite(nd["val"], allow_citations=allow_citations))
        elif t == "math":
            m_clean = nd["val"].replace("–", "--").replace("—", "---")
            out.append("$" + m_clean + "$")
        elif t == "code":
            val = nd["val"]
            if val.startswith("http://") or val.startswith("https://"):
                out.append(r"\url{" + val + "}")
            else:
                out.append(r"\texttt{" + escape_latex_plain(val, in_code=True) + "}")
        elif t == "bold":
            out.append(r"\textbf{" + render_inline_latex(nd["children"], allow_citations) + "}")
        elif t == "italic":
            out.append(r"\textit{" + render_inline_latex(nd["children"], allow_citations) + "}")
    return "".join(out)


def md_inline_to_latex(text: str, allow_citations: bool = True) -> str:
    return render_inline_latex(parse_inline_ast(text), allow_citations=allow_citations)


def _escape_and_cite(s: str, allow_citations: bool = True) -> str:
    if not allow_citations:
        return escape_latex_plain(s)
    cites = []
    def _stash(m: re.Match) -> str:
        inner = m.group(1)
        nums = [int(x.strip()) for x in inner.split(",")]
        if all(1 <= k <= 20 for k in nums):
            idx = len(cites)
            cites.append(r"\cite{" + ",".join(BIB_KEYS[k] for k in nums) + "}")
            return f"@@CITE{idx}@@"
        return m.group(0)
    tmp = re.sub(r"\[(\d{1,2}(?:,\s*\d{1,2})*)\]", _stash, s)
    urls = []
    def _stash_url(m: re.Match) -> str:
        idx = len(urls)
        urls.append(r"\url{" + m.group(0) + "}")
        return f"@@URL{idx}@@"
    tmp = re.sub(r"https?://[^\s\)\],;]+", _stash_url, tmp)
    escaped = escape_latex_plain(tmp)
    for idx, c in enumerate(cites):
        escaped = escaped.replace(f"@@CITE{idx}@@", c)
    for idx, u in enumerate(urls):
        escaped = escaped.replace(f"@@URL{idx}@@", u)
    return escaped


# ---------------------------------------------------------------------------
# Math-to-Rich-Runs & Math-to-HTML converters (for crisp Word & bioRxiv HTML)
# ---------------------------------------------------------------------------

def latex_math_to_html(expr: str) -> str:
    """Convert inline/display LaTeX math used in this manuscript to crisp HTML with <sub>/<sup>."""
    s = expr.strip()
    # Replace known macro structures cleanly
    s = s.replace(r"\!", "").replace(r"\;", " ").replace(r"\,", " ")
    s = s.replace(r"\Big(", "(").replace(r"\Big)", ")")
    s = s.replace(r"\left(", "(").replace(r"\right)", ")")
    s = s.replace(r"\mathcal{C}", "C")
    s = s.replace(r"\mathcal{G}", "G")
    s = s.replace(r"\mathbb{I}", "I")
    s = s.replace(r"\setminus", " \\ ")
    s = s.replace(r"\{", "{").replace(r"\}", "}")
    s = s.replace(r"\%", "%")
    # Protect literal escaped underscores BEFORE subscript regex
    s = s.replace(r"\_", "@@US@@")
    s = s.replace(r"\le", "≤").replace(r"\ge", "≥").replace(r"\ne", "≠")
    s = s.replace(r"\times", "×").replace(r"\approx", "≈").replace(r"\in", "∈")
    s = s.replace(r"\Delta", "Δ").replace(r"\kappa", "κ").replace(r"\rho", "ρ")
    s = s.replace(r"\tau", "τ").replace(r"\varepsilon", "ε").replace(r"\mid", "|")
    s = s.replace(r"\alpha", "α").replace(r"\beta", "β").replace(r"\gamma", "γ").replace(r"\delta", "δ")
    s = s.replace(r"\max", "max").replace(r"\sum_i", "Σ<sub>i</sub>").replace(r"\sum", "Σ")
    s = s.replace(r"\log_2", "log<sub>2</sub>")
    # Convert \frac{A}{B}
    while r"\frac{" in s:
        s = _replace_latex_frac_html(s)
    # Convert \text{...} and \mathrm{...}
    s = re.sub(r"\\(?:text|mathrm)\{([^}]*)\}", r"<span class='m-rm'>\1</span>", s)
    # Convert _{...} and ^{...}
    s = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^}]*)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9\+\-]+)", r"<sup>\1</sup>", s)
    # Clean negative sign in exponents and restore literal underscores
    s = s.replace("<sup>-", "<sup>−").replace("@@US@@", "_")
    return f"<span class='math'>{s}</span>"


def _replace_latex_frac_html(s: str) -> str:
    idx = s.find(r"\frac{")
    if idx == -1:
        return s
    def _extract_group(st: str, start: int) -> Tuple[str, int]:
        assert st[start] == "{"
        depth = 0
        for j in range(start, len(st)):
            if st[j] == "{":
                depth += 1
            elif st[j] == "}":
                depth -= 1
                if depth == 0:
                    return st[start + 1:j], j + 1
        return st[start + 1:], len(st)
    num, nxt = _extract_group(s, idx + 5)
    den, end = _extract_group(s, nxt)
    frac_html = f"<span class='frac'><span class='num'>{num}</span><span class='den'>{den}</span></span>"
    return s[:idx] + frac_html + s[end:]


def render_inline_html(nodes: List[dict]) -> str:
    out = []
    for nd in nodes:
        t = nd["type"]
        if t == "text":
            out.append(_linkify_html(nd["val"]))
        elif t == "math":
            out.append(latex_math_to_html(nd["val"]))
        elif t == "code":
            code_val = nd["val"]
            if code_val.startswith("http://") or code_val.startswith("https://"):
                out.append(f"<a href='{html.escape(code_val)}'>{html.escape(code_val)}</a>")
            else:
                out.append(f"<code>{html.escape(code_val)}</code>")
        elif t == "bold":
            out.append("<strong>" + render_inline_html(nd["children"]) + "</strong>")
        elif t == "italic":
            out.append("<em>" + render_inline_html(nd["children"]) + "</em>")
    return "".join(out)


def md_inline_to_html(text: str) -> str:
    return render_inline_html(parse_inline_ast(text))


def _linkify_html(s: str) -> str:
    esc = html.escape(s)
    return re.sub(r"(https?://[^\s<>&\)]+)", r"<a href='\1'>\1</a>", esc)


# ---------------------------------------------------------------------------
# Word (python-docx) Rich Inline Run Builder
# ---------------------------------------------------------------------------

def render_inline_docx(para, nodes: List[dict], bold: bool = False, italic: bool = False, font_size: float = 11.5):
    for nd in nodes:
        t = nd["type"]
        if t == "text":
            if nd["val"]:
                r = para.add_run(nd["val"])
                r.bold = bold
                r.italic = italic
                r.font.name = "Times New Roman"
                r.font.size = Pt(font_size)
        elif t == "math":
            _add_math_runs_docx(para, nd["val"], bold, font_size)
        elif t == "code":
            r = para.add_run(nd["val"])
            r.font.name = "Consolas"
            r.font.size = Pt(max(font_size - 1.5, 7.5))
            r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
            r.bold = bold
            r.italic = italic
        elif t == "bold":
            render_inline_docx(para, nd["children"], bold=True, italic=italic, font_size=font_size)
        elif t == "italic":
            render_inline_docx(para, nd["children"], bold=bold, italic=True, font_size=font_size)


def add_rich_runs_docx(para, text: str, base_bold: bool = False, base_italic: bool = False, font_size: float = 11.5):
    """Parse **bold**, *italic*, `code`, and $math$ into clean Word runs with true sub/superscripts."""
    render_inline_docx(para, parse_inline_ast(text), bold=base_bold, italic=base_italic, font_size=font_size)


def _add_math_runs_docx(para, expr: str, bold: bool, font_size: float):
    """Render manuscript LaTeX math into clean Unicode + Word sub/superscript runs."""
    s = expr.strip()
    s = s.replace(r"\!", "").replace(r"\;", " ").replace(r"\,", " ")
    s = s.replace(r"\Big(", "(").replace(r"\Big)", ")")
    s = s.replace(r"\left(", "(").replace(r"\right)", ")")
    s = s.replace(r"\mathcal{C}", "C").replace(r"\mathcal{G}", "G").replace(r"\mathbb{I}", "I")
    s = s.replace(r"\setminus", " \\ ").replace(r"\{", "{").replace(r"\}", "}")
    s = s.replace(r"\%", "%").replace(r"\_", "@@US@@")
    s = s.replace(r"\le", "≤").replace(r"\ge", "≥").replace(r"\ne", "≠")
    s = s.replace(r"\times", "×").replace(r"\approx", "≈").replace(r"\in", "∈")
    s = s.replace(r"\Delta", "Δ").replace(r"\kappa", "κ").replace(r"\rho", "ρ")
    s = s.replace(r"\tau", "τ").replace(r"\varepsilon", "ε").replace(r"\mid", "|")
    s = s.replace(r"\alpha", "α").replace(r"\beta", "β").replace(r"\gamma", "γ").replace(r"\delta", "δ")
    s = s.replace(r"\max", "max").replace(r"\sum", "Σ")
    # Convert \frac{A}{B} to (A) / (B) for linear Word equations
    while r"\frac{" in s:
        idx = s.find(r"\frac{")
        def _grp(st: str, st_i: int) -> Tuple[str, int]:
            depth = 0
            for j in range(st_i, len(st)):
                if st[j] == "{":
                    depth += 1
                elif st[j] == "}":
                    depth -= 1
                    if depth == 0:
                        return st[st_i + 1:j], j + 1
            return st[st_i + 1:], len(st)
        num, nxt = _grp(s, idx + 5)
        den, end = _grp(s, nxt)
        s = s[:idx] + f"[{num}] / [{den}]" + s[end:]
    # Strip \text{...} / \mathrm{...} keeping inner text
    s = re.sub(r"\\(?:text|mathrm)\{([^}]*)\}", r"\1", s)
    s = s.replace(r"\log", "log")
    # Tokenize _{...}, ^{...}, _x, ^x
    tok_re = re.compile(r"(_\{[^}]+\}|\^\{[^}]+\}|_[A-Za-z0-9]+|\^[A-Za-z0-9\+\-]+)")
    pos = 0
    for m in tok_re.finditer(s):
        if m.start() > pos:
            r = para.add_run(s[pos:m.start()].replace("@@US@@", "_"))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.bold = bold
            r.italic = False
        tok = m.group(0)
        is_sub = tok.startswith("_")
        inner = (tok[2:-1] if tok[1] == "{" else tok[1:]).replace("@@US@@", "_")
        inner = inner.replace("-", "−") if not is_sub else inner
        r = para.add_run(inner)
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.bold = bold
        if is_sub:
            r.font.subscript = True
        else:
            r.font.superscript = True
        pos = m.end()
    if pos < len(s):
        r = para.add_run(s[pos:].replace("@@US@@", "_"))
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.bold = bold


# ---------------------------------------------------------------------------
# Extract Structured Captions from Markdown
# ---------------------------------------------------------------------------

def extract_figure_captions(blocks: List[dict], is_supp: bool = False) -> List[dict]:
    """Return list of dicts: {label, caption_md, files}."""
    figs = []
    in_fig_sec = False
    for b in blocks:
        if b["type"] == "heading" and ("Figure Captions" in b["text"] or "Supplementary Figures" in b["text"]):
            in_fig_sec = True
            continue
        if in_fig_sec and b["type"] == "heading":
            break
        if in_fig_sec and b["type"] == "ul":
            for item in b["items"]:
                if not is_supp:
                    m = re.match(r"\*\*Figure\s+(\d+)\.\*\*\s*(.*)", item)
                    if m:
                        num = int(m.group(1))
                        cap = re.sub(r"\s*Source file:\s*`[^`]+`\.", "", m.group(2)).strip()
                        figs.append({"num": num, "label": f"Figure {num}", "caption": cap, "files": [f"Fig{num}.png"]})
                else:
                    m = re.match(r"\*\*Figure\s+S(\d+)\.\*\*\s*(.*)", item)
                    if m:
                        num = int(m.group(1))
                        cap = re.sub(r"\s*Source file:\s*`[^`]+`\.", "", m.group(2)).strip()
                        cap = re.sub(r"\s*\(`results/[^`]+`\)", "", cap).strip()
                        files = [f"FigS{num}.png"] if num != 3 else ["FigS3A.png", "FigS3B.png"]
                        figs.append({"num": num, "label": f"Figure S{num}", "caption": cap, "files": files})
    return figs


# ---------------------------------------------------------------------------
# 1. BUILD ELSEVIER LATEX (elsarticle) PACKAGE
# ---------------------------------------------------------------------------

def table_to_latex(header: List[str], aligns: List[str], rows: List[List[str]], caption_md: str, label: str, landscape: bool = False) -> str:
    ncols = len(header)
    # Build column spec
    col_spec = "".join("r" if a == "right" else ("c" if a == "center" else "l") for a in aligns)
    lines = []
    if landscape:
        lines.append(r"\begin{landscape}")
    lines.append(r"\begin{table}[htbp]")
    lines.append(r"\centering")
    lines.append(r"\caption{" + md_inline_to_latex(caption_md, allow_citations=False) + "}")
    lines.append(r"\label{" + label + "}")
    lines.append(r"\footnotesize")
    lines.append(r"\setlength{\tabcolsep}{3.5pt}")
    lines.append(r"\resizebox{\linewidth}{!}{%")
    lines.append(r"\begin{tabular}{" + col_spec + "}")
    lines.append(r"\toprule")
    hdr_tex = " & ".join(r"\textbf{" + md_inline_to_latex(h, allow_citations=False) + "}" for h in header)
    lines.append(hdr_tex + r" \\")
    lines.append(r"\midrule")
    for idx, row in enumerate(rows):
        padded = row + [""] * (ncols - len(row))
        # Add subtle midrule before bolded Guardrail block or Total row
        if any("4. Guardrail" in c for c in padded) and idx > 0 and not any("4. Guardrail" in c for c in rows[idx - 1]):
            lines.append(r"\midrule")
        if padded and ("**Total**" in padded[0] or "**Pooled Total**" in padded[0]):
            lines.append(r"\midrule")
        row_tex = " & ".join(md_inline_to_latex(c, allow_citations=False) for c in padded[:ncols])
        lines.append(row_tex + r" \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}%")
    lines.append(r"}")
    lines.append(r"\end{table}")
    if landscape:
        lines.append(r"\end{landscape}")
    return "\n".join(lines)


def build_latex_package(main_blocks: List[dict], supp_blocks: List[dict], main_figs: List[dict], supp_figs: List[dict]):
    LATEX_FIG_DIR.mkdir(parents=True, exist_ok=True)
    for dst_name, src_path in FIG_SOURCES.items():
        assert src_path.exists(), f"Missing figure: {src_path}"
        shutil.copy2(src_path, LATEX_FIG_DIR / dst_name)

    (LATEX_DIR / "references.bib").write_text(REFERENCES_BIB.strip() + "\n", encoding="utf-8")

    # Parse main_blocks into frontmatter + body
    title = main_blocks[0]["text"]
    abstract_paras = []
    keywords_str = ""
    body_blocks = []

    mode = "front"
    for b in main_blocks[1:]:
        if b["type"] == "heading":
            h = b["text"]
            if h == "Structured Abstract":
                mode = "abstract"
                continue
            elif h == "Highlights":
                mode = "highlights"
                continue
            elif h == "Figure Captions":
                mode = "skip_figs"
                continue
            elif h == "References":
                mode = "skip_refs"
                continue
            else:
                mode = "body"
        if mode == "abstract":
            if b["type"] == "para":
                if b["text"].startswith("**Keywords:**"):
                    keywords_str = b["text"].replace("**Keywords:**", "").strip()
                else:
                    abstract_paras.append(b["text"])
        elif mode == "body":
            if b["type"] != "hr":
                body_blocks.append(b)

    kw_items = [k.strip() for k in keywords_str.split(";") if k.strip()]

    tex = []
    tex.append(r"\documentclass[preprint,12pt,number,sort&compress]{elsarticle}")
    tex.append("")
    tex.append(r"\usepackage{amsmath,amssymb}")
    tex.append(r"\usepackage{graphicx}")
    tex.append(r"\usepackage{booktabs}")
    tex.append(r"\usepackage{array}")
    tex.append(r"\usepackage{pdflscape}")
    tex.append(r"\usepackage{float}")
    tex.append(r"\usepackage{caption}")
    tex.append(r"\usepackage{xcolor}")
    tex.append(r"\usepackage{lineno}")
    tex.append(r"\usepackage{microtype}")
    tex.append(r"\usepackage[colorlinks=true,linkcolor=blue!60!black,citecolor=blue!60!black,urlcolor=blue!60!black]{hyperref}")
    tex.append("")
    tex.append(r"\journal{Computers in Biology and Medicine}")
    tex.append("")
    tex.append(r"\begin{document}")
    tex.append("")
    tex.append(r"\begin{frontmatter}")
    tex.append("")
    tex.append(r"\title{" + md_inline_to_latex(title, allow_citations=False) + "}")
    tex.append("")
    tex.append(r"% TODO: Replace bracketed placeholders with final author metadata prior to submission")
    tex.append(r"\author[1]{[Author Name]\corref{cor1}}")
    tex.append(r"\ead{[corresponding.email@institution.edu]}")
    tex.append(r"\cortext[cor1]{Corresponding author.}")
    tex.append(r"\affiliation[1]{organization={[Department / Institution]}, city={[City]}, country={[Country]}}")
    tex.append("")
    tex.append(r"\begin{abstract}")
    for ap in abstract_paras:
        tex.append(md_inline_to_latex(ap, allow_citations=False))
        tex.append("")
    tex.append(r"\end{abstract}")
    tex.append("")
    tex.append(r"\begin{highlights}")
    for hl in ELSEVIER_HIGHLIGHTS:
        tex.append(r"\item " + escape_latex_plain(hl))
    tex.append(r"\end{highlights}")
    tex.append("")
    tex.append(r"\begin{keyword}")
    tex.append(r" \sep ".join(escape_latex_plain(k) for k in kw_items))
    tex.append(r"\end{keyword}")
    tex.append("")
    tex.append(r"\end{frontmatter}")
    tex.append("")
    tex.append(r"\linenumbers")
    tex.append("")

    # Convert body blocks
    i = 0
    table_num = 0
    while i < len(body_blocks):
        b = body_blocks[i]
        if b["type"] == "heading":
            htext = re.sub(r"^\d+(?:\.\d+)?\.\s*", "", b["text"])
            # For numbered sections vs unnumbered backmatter
            if b["level"] == 2:
                if htext in ("Data and Code Availability", "Ethics Statement", "Declarations"):
                    tex.append(r"\section*{" + md_inline_to_latex(htext, allow_citations=False) + "}")
                    if htext == "Declarations":
                        tex.append(r"\textbf{CRediT Authorship Contribution Statement:} [Author Name]: Conceptualization, Methodology, Software, Validation, Formal analysis, Data curation, Writing -- original draft, Writing -- review \& editing, Visualization.")
                        tex.append("")
                else:
                    tex.append(r"\section{" + md_inline_to_latex(htext, allow_citations=False) + "}")
            elif b["level"] == 3:
                tex.append(r"\subsection{" + md_inline_to_latex(htext, allow_citations=False) + "}")
            else:
                tex.append(r"\subsubsection{" + md_inline_to_latex(htext, allow_citations=False) + "}")
            tex.append("")
            i += 1
            continue
        # Detect bold table caption immediately followed by a table
        if b["type"] == "para" and b["text"].startswith("**Table ") and i + 1 < len(body_blocks) and body_blocks[i + 1]["type"] == "table":
            table_num += 1
            cap = re.sub(r"^\*\*Table\s+\d+\.\s*", "", b["text"])
            cap = re.sub(r"\*\*$", "", cap).strip()
            tb = body_blocks[i + 1]
            tex.append(table_to_latex(tb["header"], tb["aligns"], tb["rows"], cap, f"tab:table{table_num}", landscape=(len(tb["header"]) >= 11)))
            tex.append("")
            i += 2
            continue
        if b["type"] == "para":
            tex.append(md_inline_to_latex(b["text"]))
            tex.append("")
        elif b["type"] == "math":
            tex.append(r"\begin{equation}")
            tex.append(b["text"])
            tex.append(r"\end{equation}")
            tex.append("")
        elif b["type"] == "ul":
            tex.append(r"\begin{itemize}")
            for it in b["items"]:
                tex.append(r"  \item " + md_inline_to_latex(it))
            tex.append(r"\end{itemize}")
            tex.append("")
        elif b["type"] == "ol":
            tex.append(r"\begin{enumerate}")
            for it in b["items"]:
                tex.append(r"  \item " + md_inline_to_latex(it["text"]))
                if it.get("math"):
                    tex.append(r"  \begin{equation}")
                    tex.append("  " + it["math"])
                    tex.append(r"  \end{equation}")
                if it.get("post_math"):
                    tex.append("  " + md_inline_to_latex(it["post_math"]))
            tex.append(r"\end{enumerate}")
            tex.append("")
        i += 1

    # Add Figures 1-6 cleanly
    tex.append(r"\clearpage")
    tex.append(r"\section*{Figures}")
    tex.append("")
    for fg in main_figs:
        tex.append(r"\begin{figure}[htbp]")
        tex.append(r"\centering")
        tex.append(r"\includegraphics[width=\textwidth,height=0.76\textheight,keepaspectratio]{figures/" + fg["files"][0] + "}")
        tex.append(r"\caption{" + md_inline_to_latex(fg["caption"], allow_citations=False) + "}")
        tex.append(r"\label{fig:fig" + str(fg["num"]) + "}")
        tex.append(r"\end{figure}")
        tex.append(r"\clearpage")
        tex.append("")

    tex.append(r"\bibliographystyle{elsarticle-num}")
    tex.append(r"\bibliography{references}")
    tex.append("")
    tex.append(r"\end{document}")

    main_tex_str = "\n".join(tex) + "\n"
    (LATEX_DIR / "manuscript_elsarticle.tex").write_text(main_tex_str, encoding="utf-8")

    # Build Supplementary LaTeX
    stex = [
        r"\documentclass[preprint,11pt]{elsarticle}",
        r"\usepackage{amsmath,amssymb,graphicx,booktabs,array,pdflscape,float,caption,microtype}",
        r"\usepackage[colorlinks=true,linkcolor=blue!60!black,urlcolor=blue!60!black]{hyperref}",
        r"\renewcommand{\thetable}{S\arabic{table}}",
        r"\renewcommand{\thefigure}{S\arabic{figure}}",
        r"\journal{Computers in Biology and Medicine}",
        r"\begin{document}",
        r"\begin{frontmatter}",
        r"\title{Supplementary Materials: " + md_inline_to_latex(title, allow_citations=False) + "}",
        r"\author[1]{[Author Name]}",
        r"\affiliation[1]{organization={[Department / Institution]}, city={[City]}, country={[Country]}}",
        r"\end{frontmatter}",
        "",
    ]

    # Convert supplementary blocks (skip top title & Supplementary Figures bullet list)
    i = 0
    skip_sfigs = False
    st_num = 0
    while i < len(supp_blocks):
        b = supp_blocks[i]
        if i <= 2 and (b["type"] in ("heading", "para", "hr") and (b.get("level") == 1 or "Neuro-Symbolic Active" in b.get("text", ""))):
            i += 1
            continue
        if b["type"] == "hr":
            i += 1
            continue
        if b["type"] == "heading":
            ht = b["text"]
            if ht == "Supplementary Figures":
                skip_sfigs = True
                i += 1
                continue
            skip_sfigs = False
            if b["level"] == 2:
                stex.append(r"\section*{" + md_inline_to_latex(ht, allow_citations=False) + "}")
            elif b["level"] == 3:
                if ht.startswith("Table S") and i + 1 < len(supp_blocks) and supp_blocks[i + 1]["type"] == "table":
                    st_num += 1
                    cap = re.sub(r"^Table\s+S\d+\.\s*", "", ht).strip()
                    tb = supp_blocks[i + 1]
                    stex.append(table_to_latex(tb["header"], tb["aligns"], tb["rows"], cap, f"tab:S{st_num}", landscape=(ht.startswith("Table S3") or ht.startswith("Table S4"))))
                    stex.append("")
                    i += 2
                    continue
                elif ht.startswith("Table S5."):
                    st_num += 1
                    stex.append(r"\subsection*{" + md_inline_to_latex(ht, allow_citations=False) + "}")
                else:
                    stex.append(r"\subsection*{" + md_inline_to_latex(ht, allow_citations=False) + "}")
            elif b["level"] == 4:
                if i + 1 < len(supp_blocks) and supp_blocks[i + 1]["type"] == "table":
                    tb = supp_blocks[i + 1]
                    stex.append(table_to_latex(tb["header"], tb["aligns"], tb["rows"], ht, "tab:S5A", landscape=False))
                    stex.append("")
                    i += 2
                    continue
                else:
                    stex.append(r"\subsubsection*{" + md_inline_to_latex(ht, allow_citations=False) + "}")
            stex.append("")
            i += 1
            continue
        if skip_sfigs:
            i += 1
            continue
        if b["type"] == "para":
            stex.append(md_inline_to_latex(b["text"], allow_citations=False))
            stex.append("")
        elif b["type"] == "math":
            stex.append(r"\begin{equation*}")
            stex.append(b["text"])
            stex.append(r"\end{equation*}")
            stex.append("")
        elif b["type"] == "ul":
            stex.append(r"\begin{itemize}")
            for it in b["items"]:
                stex.append(r"  \item " + md_inline_to_latex(it, allow_citations=False))
            stex.append(r"\end{itemize}")
            stex.append("")
        elif b["type"] == "ol":
            stex.append(r"\begin{enumerate}")
            for it in b["items"]:
                stex.append(r"  \item " + md_inline_to_latex(it["text"], allow_citations=False))
                if it.get("math"):
                    stex.append(r"  \begin{equation*}")
                    stex.append("  " + it["math"])
                    stex.append(r"  \end{equation*}")
                if it.get("post_math"):
                    stex.append("  " + md_inline_to_latex(it["post_math"], allow_citations=False))
            stex.append(r"\end{enumerate}")
            stex.append("")
        i += 1

    stex.append(r"\clearpage")
    stex.append(r"\section*{Supplementary Figures}")
    for fg in supp_figs:
        stex.append(r"\begin{figure}[htbp]")
        stex.append(r"\centering")
        if len(fg["files"]) == 1:
            stex.append(r"\includegraphics[width=\textwidth,height=0.75\textheight,keepaspectratio]{figures/" + fg["files"][0] + "}")
        else:
            stex.append(r"\includegraphics[width=0.48\textwidth]{figures/" + fg["files"][0] + r"}\hfill")
            stex.append(r"\includegraphics[width=0.48\textwidth]{figures/" + fg["files"][1] + "}")
        stex.append(r"\caption{" + md_inline_to_latex(fg["caption"], allow_citations=False) + "}")
        stex.append(r"\label{fig:S" + str(fg["num"]) + "}")
        stex.append(r"\end{figure}")
        stex.append(r"\clearpage")
        stex.append("")

    stex.append(r"\end{document}")
    supp_tex_str = "\n".join(stex) + "\n"
    (LATEX_DIR / "supplementary_elsarticle.tex").write_text(supp_tex_str, encoding="utf-8")

    readme_compile = """# Elsevier LaTeX (`elsarticle`) Compilation Guide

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
"""
    (LATEX_DIR / "README_COMPILE.md").write_text(readme_compile, encoding="utf-8")
    return main_tex_str, supp_tex_str


# ---------------------------------------------------------------------------
# 2. BUILD ELSEVIER WORD (.docx) SUBMISSION PACKAGE
# ---------------------------------------------------------------------------

def set_page_margins(section, top=0.9, bottom=0.9, left=0.9, right=0.9, landscape=False):
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Inches(11.0)
        section.page_height = Inches(8.5)
    else:
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)


def add_header_footer(section, header_text: str):
    section.different_first_page_header_footer = False
    hdr = section.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run(header_text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(9)
    r.font.italic = True
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    ftr = section.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("Page ")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9)
    r1.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    _append_field(fp, "PAGE")
    r2 = fp.add_run(" of ")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(9)
    r2.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    _append_field(fp, "NUMPAGES")


def _append_field(para, field_name: str):
    run = para.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_name))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def style_three_line_table(table, aligns: List[str], font_size: float = 8.5):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="12" w:space="0" w:color="1B365D"/>'
        '  <w:bottom w:val="single" w:sz="12" w:space="0" w:color="1B365D"/>'
        '  <w:left w:val="none"/>'
        '  <w:right w:val="none"/>'
        '  <w:insideH w:val="single" w:sz="2" w:space="0" w:color="E2E8F0"/>'
        '  <w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    # Repeat header row & prevent row splitting across pages
    for r_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if r_idx == 0:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()
            # Compact cell margins
            tcMar = parse_xml(
                f'<w:tcMar {nsdecls("w")}>'
                '  <w:top w:w="55" w:type="dxa"/>'
                '  <w:bottom w:w="55" w:type="dxa"/>'
                '  <w:left w:w="75" w:type="dxa"/>'
                '  <w:right w:w="75" w:type="dxa"/>'
                '</w:tcMar>'
            )
            tcPr.append(tcMar)
            if r_idx == 0:
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EDF2F7"/>'))
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    '  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B365D"/>'
                    '</w:tcBorders>'
                ))
            elif r_idx % 2 == 0:
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
            align = aligns[c_idx] if c_idx < len(aligns) else "left"
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.05
                if align == "right":
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif align == "center":
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT


def add_docx_table(doc: Document, header: List[str], aligns: List[str], rows: List[List[str]], caption: str, wide_landscape: bool = False, header_text: str = ""):
    if wide_landscape:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        set_page_margins(sec, top=0.65, bottom=0.65, left=0.65, right=0.65, landscape=True)
        add_header_footer(sec, header_text)

    cap_p = doc.add_paragraph()
    cap_p.paragraph_format.space_before = Pt(8)
    cap_p.paragraph_format.space_after = Pt(4)
    cap_p.paragraph_format.keep_with_next = True
    add_rich_runs_docx(cap_p, caption, base_bold=True, font_size=10.0)

    ncols = len(header)
    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    font_sz = 7.5 if ncols >= 12 else (8.0 if ncols >= 9 else 8.8)

    for c_idx, h in enumerate(header):
        p = tbl.rows[0].cells[c_idx].paragraphs[0]
        add_rich_runs_docx(p, h, base_bold=True, font_size=font_sz)

    for r_idx, row in enumerate(rows):
        padded = row + [""] * (ncols - len(row))
        for c_idx in range(ncols):
            p = tbl.rows[r_idx + 1].cells[c_idx].paragraphs[0]
            add_rich_runs_docx(p, padded[c_idx], base_bold=False, font_size=font_sz)

    style_three_line_table(tbl, aligns, font_size=font_sz)

    if wide_landscape:
        sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
        set_page_margins(sec2, top=0.9, bottom=0.9, left=0.9, right=0.9, landscape=False)
        add_header_footer(sec2, header_text)


def add_docx_figure(doc: Document, files: List[str], label: str, caption: str):
    if len(files) == 1:
        img_path = LATEX_FIG_DIR / files[0]
        with Image.open(img_path) as im:
            w_px, h_px = im.size
        max_w_in = 6.4
        max_h_in = 7.2
        scale = min(max_w_in / w_px, max_h_in / h_px)
        width_in = w_px * scale
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(4)
        p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    else:
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        for f in files:
            p_img.add_run().add_picture(str(LATEX_FIG_DIR / f), width=Inches(3.15))
            p_img.add_run("  ")
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.paragraph_format.line_spacing = 1.15
    add_rich_runs_docx(p_cap, f"**{label}.** {caption}", font_size=10.0)


def init_academic_docx(header_text: str) -> Document:
    doc = Document()
    set_page_margins(doc.sections[0], top=0.9, bottom=0.9, left=0.9, right=0.9, landscape=False)
    add_header_footer(doc.sections[0], header_text)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11.5)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(6)
    return doc


def add_heading_docx(doc: Document, text: str, level: int):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)
        add_rich_runs_docx(p, text, base_bold=True, font_size=15.0)
        for r in p.runs:
            r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    elif level == 2:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        add_rich_runs_docx(p, text, base_bold=True, font_size=13.0)
        for r in p.runs:
            r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    elif level == 3:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        add_rich_runs_docx(p, text, base_bold=True, font_size=11.5)
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        add_rich_runs_docx(p, text, base_bold=True, base_italic=True, font_size=11.0)
    return p


def build_word_package(main_blocks: List[dict], supp_blocks: List[dict], main_figs: List[dict], supp_figs: List[dict]):
    WORD_DIR.mkdir(parents=True, exist_ok=True)
    title = main_blocks[0]["text"]
    run_hdr = "Neuro-Symbolic Active Differential-Diagnosis Agents for scRNA-seq Annotation"

    # 2a. Title_Page.docx
    tp = init_academic_docx("Title Page — Computers in Biology and Medicine")
    add_heading_docx(tp, title, level=1)
    p_rt = tp.add_paragraph()
    add_rich_runs_docx(p_rt, "**Short / Running Title:** Neuro-Symbolic Guardrails for Multi-Organ scRNA-seq Annotation", font_size=11.0)
    p_au = tp.add_paragraph()
    add_rich_runs_docx(p_au, "**Authors:** [Author 1 Name]¹*, [Author 2 Name]¹ *(replace placeholders prior to submission)*", font_size=11.5)
    p_af = tp.add_paragraph()
    add_rich_runs_docx(p_af, "**Affiliation:** ¹[Department, Institution, City, Postal Code, Country]", font_size=11.0)
    p_ca = tp.add_paragraph()
    add_rich_runs_docx(p_ca, "**Corresponding Author:** [Author 1 Name], Email: `[corresponding.email@institution.edu]`, ORCID: `[0000-0000-0000-0000]`", font_size=11.0)

    add_heading_docx(tp, "Manuscript Metadata", level=2)
    meta_lines = [
        "**Target Journal:** *Computers in Biology and Medicine* (Elsevier; 0-APC Subscription Track)",
        "**Article Type:** Full-Length Original Research Article",
        "**Counts:** Abstract 339 words; Main Text ~7,770 words; 4 Main Tables; 6 Main Figures; 5 Supplementary Tables; 3 Supplementary Figures; 20 References",
        f"**Code & Data Archive:** {REPO_URL} (MIT License, release `{VERSION_TAG}`)",
    ]
    for ml in meta_lines:
        pm = tp.add_paragraph()
        add_rich_runs_docx(pm, ml, font_size=11.0)

    add_heading_docx(tp, "CRediT Authorship Contribution Statement", level=2)
    pc = tp.add_paragraph()
    add_rich_runs_docx(pc, "**[Author 1 Name]:** Conceptualization, Methodology, Software, Validation, Formal analysis, Data curation, Writing – original draft, Writing – review & editing, Visualization.", font_size=11.0)

    add_heading_docx(tp, "Declarations & Ethics Statement", level=2)
    for dl in [
        "**Declaration of Competing Interest:** The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.",
        "**Funding:** This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.",
        "**Ethics Statement:** This study exclusively analyzes de-identified, publicly available human single-cell RNA-seq datasets (10x Genomics PBMC 3k, NCBI GEO `GSE84133`, EMBL-EBI `E-HCAD-9`) previously approved under the original institutional review boards; no new human subjects or patient-identifiable data were collected.",
        "**Declaration of Generative AI in Scientific Writing:** Large language models were evaluated strictly as the experimental subjects of the scRNA-seq annotation benchmark and assisted in code/editorial formatting under full human author verification and responsibility.",
    ]:
        pd = tp.add_paragraph()
        add_rich_runs_docx(pd, dl, font_size=11.0)
    tp.save(str(WORD_DIR / "Title_Page.docx"))

    # 2b. Highlights.docx
    hl_doc = init_academic_docx("Highlights — Computers in Biology and Medicine")
    add_heading_docx(hl_doc, "Highlights", level=1)
    for item in ELSEVIER_HIGHLIGHTS:
        p = hl_doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(6)
        add_rich_runs_docx(p, item, font_size=11.5)
    hl_doc.save(str(WORD_DIR / "Highlights.docx"))

    # 2c. Cover_Letter_CBM.docx & .md
    (WORD_DIR / "Cover_Letter_CBM.md").write_text(COVER_LETTER_MD.strip() + "\n", encoding="utf-8")
    cl_doc = init_academic_docx("Cover Letter — Computers in Biology and Medicine")
    for blk in parse_markdown_blocks(COVER_LETTER_MD):
        if blk["type"] == "para":
            p = cl_doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.15
            add_rich_runs_docx(p, blk["text"], font_size=11.0)
        elif blk["type"] == "ol":
            for it in blk["items"]:
                p = cl_doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.3)
                p.paragraph_format.line_spacing = 1.15
                add_rich_runs_docx(p, f"**{it['num']}.** {it['text']}", font_size=10.8)
        elif blk["type"] == "ul":
            for it in blk["items"]:
                p = cl_doc.add_paragraph(style="List Bullet")
                p.paragraph_format.line_spacing = 1.15
                add_rich_runs_docx(p, it, font_size=10.8)
    cl_doc.save(str(WORD_DIR / "Cover_Letter_CBM.docx"))

    # 2d. Manuscript_Elsevier.docx
    mdoc = init_academic_docx(run_hdr)
    add_heading_docx(mdoc, title, level=1)
    eq_counter = 0
    in_skip_figs = False
    in_refs = False
    i = 1
    while i < len(main_blocks):
        b = main_blocks[i]
        if b["type"] == "hr":
            i += 1
            continue
        if b["type"] == "heading":
            ht = b["text"]
            if ht == "Highlights":
                # Replace with strict <= 85-char Elsevier Highlights
                add_heading_docx(mdoc, "Highlights", level=2)
                for h_item in ELSEVIER_HIGHLIGHTS:
                    p = mdoc.add_paragraph(style="List Bullet")
                    p.paragraph_format.line_spacing = 1.2
                    add_rich_runs_docx(p, h_item, font_size=11.0)
                # Skip original highlights ul
                i += 1
                while i < len(main_blocks) and main_blocks[i]["type"] in ("ul", "hr"):
                    i += 1
                continue
            if ht == "Figure Captions":
                in_skip_figs = True
                i += 1
                continue
            in_skip_figs = False
            in_refs = (ht == "References")
            add_heading_docx(mdoc, ht, level=b["level"])
            i += 1
            continue
        if in_skip_figs:
            i += 1
            continue
        if b["type"] == "para" and b["text"].startswith("**Table ") and i + 1 < len(main_blocks) and main_blocks[i + 1]["type"] == "table":
            tb = main_blocks[i + 1]
            add_docx_table(mdoc, tb["header"], tb["aligns"], tb["rows"], b["text"], wide_landscape=(len(tb["header"]) >= 11), header_text=run_hdr)
            i += 2
            continue
        if b["type"] == "para":
            p = mdoc.add_paragraph()
            add_rich_runs_docx(p, b["text"], font_size=11.5)
        elif b["type"] == "math":
            eq_counter += 1
            p = mdoc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            _add_math_runs_docx(p, b["text"], bold=False, font_size=11.0)
            r_eq = p.add_run(f"    ({eq_counter})")
            r_eq.font.name = "Times New Roman"
            r_eq.font.size = Pt(10.5)
        elif b["type"] == "ul":
            for it in b["items"]:
                p = mdoc.add_paragraph(style="List Bullet")
                add_rich_runs_docx(p, it, font_size=11.5)
        elif b["type"] == "ol":
            for it in b["items"]:
                p = mdoc.add_paragraph()
                if in_refs:
                    p.paragraph_format.left_indent = Inches(0.35)
                    p.paragraph_format.first_line_indent = Inches(-0.35)
                    p.paragraph_format.line_spacing = 1.15
                    p.paragraph_format.space_after = Pt(4)
                    add_rich_runs_docx(p, f"{it['num']}. {it['text']}", font_size=10.0)
                else:
                    p.paragraph_format.left_indent = Inches(0.3)
                    add_rich_runs_docx(p, f"**{it['num']}.** {it['text']}", font_size=11.5)
                    if it.get("math"):
                        eq_counter += 1
                        pm = mdoc.add_paragraph()
                        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        _add_math_runs_docx(pm, it["math"], bold=False, font_size=11.0)
                        pm.add_run(f"    ({eq_counter})").font.name = "Times New Roman"
                    if it.get("post_math"):
                        pp = mdoc.add_paragraph()
                        pp.paragraph_format.left_indent = Inches(0.3)
                        add_rich_runs_docx(pp, it["post_math"], font_size=11.5)
        i += 1

    # Figures section at end of Word manuscript (Elsevier convention)
    mdoc.add_page_break()
    add_heading_docx(mdoc, "Figures", level=2)
    for idx, fg in enumerate(main_figs):
        if idx > 0:
            mdoc.add_page_break()
        add_docx_figure(mdoc, fg["files"], fg["label"], fg["caption"])
    mdoc.save(str(WORD_DIR / "Manuscript_Elsevier.docx"))

    # 2e. Supplementary_Materials_Elsevier.docx
    shdr = "Supplementary Materials — Neuro-Symbolic Guardrails for scRNA-seq Annotation"
    sdoc = init_academic_docx(shdr)
    add_heading_docx(sdoc, "Supplementary Materials", level=1)
    p_st = sdoc.add_paragraph()
    add_rich_runs_docx(p_st, f"**{title}**", font_size=12.0)

    i = 0
    skip_sfigs = False
    while i < len(supp_blocks):
        b = supp_blocks[i]
        if i <= 2 and (b.get("level") == 1 or "Neuro-Symbolic Active" in b.get("text", "")):
            i += 1
            continue
        if b["type"] == "hr":
            i += 1
            continue
        if b["type"] == "heading":
            ht = b["text"]
            if ht == "Supplementary Figures":
                skip_sfigs = True
                i += 1
                continue
            skip_sfigs = False
            if b["level"] in (3, 4) and i + 1 < len(supp_blocks) and supp_blocks[i + 1]["type"] == "table":
                tb = supp_blocks[i + 1]
                add_docx_table(sdoc, tb["header"], tb["aligns"], tb["rows"], f"**{ht}**", wide_landscape=(ht.startswith("Table S3") or ht.startswith("Table S4")), header_text=shdr)
                i += 2
                continue
            add_heading_docx(sdoc, ht, level=b["level"])
            i += 1
            continue
        if skip_sfigs:
            i += 1
            continue
        if b["type"] == "para":
            p = sdoc.add_paragraph()
            add_rich_runs_docx(p, b["text"], font_size=11.0)
        elif b["type"] == "math":
            p = sdoc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _add_math_runs_docx(p, b["text"], bold=False, font_size=10.5)
        elif b["type"] == "ul":
            for it in b["items"]:
                p = sdoc.add_paragraph(style="List Bullet")
                add_rich_runs_docx(p, it, font_size=11.0)
        elif b["type"] == "ol":
            for it in b["items"]:
                p = sdoc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.3)
                add_rich_runs_docx(p, f"**{it['num']}.** {it['text']}", font_size=11.0)
                if it.get("math"):
                    pm = sdoc.add_paragraph()
                    pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    _add_math_runs_docx(pm, it["math"], bold=False, font_size=10.5)
                if it.get("post_math"):
                    pp = sdoc.add_paragraph()
                    pp.paragraph_format.left_indent = Inches(0.3)
                    add_rich_runs_docx(pp, it["post_math"], font_size=11.0)
        i += 1

    sdoc.add_page_break()
    add_heading_docx(sdoc, "Supplementary Figures", level=2)
    for idx, fg in enumerate(supp_figs):
        if idx > 0:
            sdoc.add_page_break()
        add_docx_figure(sdoc, fg["files"], fg["label"], fg["caption"])
    sdoc.save(str(WORD_DIR / "Supplementary_Materials_Elsevier.docx"))


# ---------------------------------------------------------------------------
# 3. BUILD BIORXIV PREPRINT PDFs (HTML -> Headless Chrome)
# ---------------------------------------------------------------------------

PREPRINT_CSS = """
@page {
  size: letter portrait;
  margin: 0.78in 0.78in 0.82in 0.78in;
  @top-right {
    content: "Neuro-Symbolic Differential-Diagnosis Agents for scRNA-seq Annotation";
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 7.5pt;
    color: #64748b;
  }
  @bottom-center {
    content: "Preprint (v2.0.0) — Page " counter(page) " of " counter(pages);
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 8pt;
    color: #475569;
  }
}
@page :first {
  @top-right { content: ""; }
}
@page landscape_page {
  size: letter landscape;
  margin: 0.55in 0.55in 0.65in 0.55in;
  @bottom-center {
    content: "Preprint (v2.0.0) — Page " counter(page) " of " counter(pages);
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 8pt;
    color: #475569;
  }
}
* { box-sizing: border-box; }
body {
  font-family: "Georgia", "Times New Roman", serif;
  font-size: 10.2pt;
  line-height: 1.48;
  color: #1e293b;
  margin: 0;
}
.banner {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 8.5pt;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #0f4c81;
  border-bottom: 2px solid #0f4c81;
  padding-bottom: 4pt;
  margin-bottom: 10pt;
  display: flex;
  justify-content: space-between;
}
h1.title {
  font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  font-size: 16.5pt;
  line-height: 1.25;
  color: #0f172a;
  margin: 0 0 8pt 0;
  font-weight: 700;
}
.author-block {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 9.5pt;
  color: #334155;
  margin-bottom: 12pt;
  padding-bottom: 8pt;
  border-bottom: 1px solid #cbd5e1;
}
.author-block .affil { font-size: 8.5pt; color: #64748b; margin-top: 3pt; }
h2 {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 12.2pt;
  color: #0f4c81;
  border-bottom: 1px solid #dbeafe;
  padding-bottom: 2pt;
  margin: 15pt 0 7pt 0;
  page-break-after: avoid;
}
h3 {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 10.5pt;
  color: #1e293b;
  margin: 11pt 0 4pt 0;
  page-break-after: avoid;
}
h4 {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 9.8pt;
  color: #334155;
  margin: 8pt 0 3pt 0;
  page-break-after: avoid;
}
p { margin: 0 0 6.5pt 0; text-align: justify; }
ul, ol { margin: 4pt 0 8pt 18pt; padding: 0; }
li { margin-bottom: 3.5pt; text-align: justify; }
.abstract-box {
  background: #f8fafc;
  border-left: 3.5px solid #0f4c81;
  padding: 9pt 11pt;
  margin: 8pt 0 10pt 0;
}
.highlights-box {
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 3pt;
  padding: 7pt 11pt;
  margin: 8pt 0 12pt 0;
}
.highlights-box h3 { margin-top: 0; color: #0369a1; font-size: 9.8pt; }
.highlights-box ul { margin-bottom: 0; }
code {
  font-family: "Consolas", "Courier New", monospace;
  font-size: 8.6pt;
  background: #f1f5f9;
  color: #0f4c81;
  padding: 0.5pt 2.5pt;
  border-radius: 2pt;
}
.math { font-family: "Georgia", "Cambria Math", serif; }
.m-rm { font-style: normal; }
.eq-block {
  text-align: center;
  margin: 7pt 0;
  padding: 4pt 0;
  font-size: 10.3pt;
}
.frac { display: inline-flex; flex-direction: column; vertical-align: middle; text-align: center; font-size: 88%; margin: 0 2pt; }
.frac .num { border-bottom: 0.7px solid #1e293b; padding: 0 2pt; }
.frac .den { padding: 0 2pt; }
.landscape-wrap {
  page: landscape_page;
  break-before: page;
  break-after: page;
}
.table-wrap { margin: 10pt 0 12pt 0; break-inside: avoid; }
.table-wrap.allow-break { break-inside: auto; }
.table-cap {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 9pt;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 4pt;
  page-break-after: avoid;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 7.8pt;
  line-height: 1.25;
}
table.compact { font-size: 6.9pt; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th {
  background: #e8eef6;
  color: #0f172a;
  font-weight: 700;
  border-top: 1.6px solid #0f4c81;
  border-bottom: 1.2px solid #0f4c81;
  padding: 3.5pt 4pt;
}
td {
  border-bottom: 0.5px solid #e2e8f0;
  padding: 2.8pt 4pt;
  vertical-align: middle;
}
tbody tr:nth-child(even) { background: #f8fafc; }
tbody tr:last-child td { border-bottom: 1.6px solid #0f4c81; }
td.r, th.r { text-align: right; }
td.c, th.c { text-align: center; }
td.l, th.l { text-align: left; }
figure.fig-block {
  margin: 10pt 0 14pt 0;
  padding: 6pt;
  border: 0.6px solid #e2e8f0;
  background: #ffffff;
  break-inside: avoid;
  text-align: center;
}
figure.fig-block img {
  max-width: 100%;
  max-height: 6.4in;
  height: auto;
  display: block;
  margin: 0 auto 6pt auto;
}
.fig-pair {
  display: flex;
  gap: 8pt;
  justify-content: center;
  align-items: center;
  margin-bottom: 6pt;
}
.fig-pair img { max-width: 49%; max-height: 4.0in; margin: 0; }
figcaption {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 8.6pt;
  line-height: 1.35;
  color: #334155;
  text-align: justify;
  padding: 0 3pt;
}
ol.refs { font-size: 8.6pt; line-height: 1.36; }
ol.refs li { margin-bottom: 3pt; }
a { color: #0f4c81; text-decoration: none; }
"""


def img_to_data_uri(img_path: Path) -> str:
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def render_table_html(header: List[str], aligns: List[str], rows: List[List[str]], caption_md: str, landscape: bool = False) -> str:
    ncols = len(header)
    cls_map = {"right": "r", "center": "c", "left": "l"}
    compact = " compact" if ncols >= 10 else ""
    allow_brk = " allow-break" if len(rows) >= 18 else ""
    parts = []
    if landscape:
        parts.append("<div class='landscape-wrap'>")
    parts.append(f"<div class='table-wrap{allow_brk}'>")
    parts.append(f"<div class='table-cap'>{md_inline_to_html(caption_md)}</div>")
    parts.append(f"<table class='{compact.strip()}'><thead><tr>")
    for c_i, h in enumerate(header):
        cl = cls_map.get(aligns[c_i] if c_i < len(aligns) else "left", "l")
        parts.append(f"<th class='{cl}'>{md_inline_to_html(h)}</th>")
    parts.append("</tr></thead><tbody>")
    for row in rows:
        padded = row + [""] * (ncols - len(row))
        parts.append("<tr>")
        for c_i in range(ncols):
            cl = cls_map.get(aligns[c_i] if c_i < len(aligns) else "left", "l")
            parts.append(f"<td class='{cl}'>{md_inline_to_html(padded[c_i])}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table></div>")
    if landscape:
        parts.append("</div>")
    return "\n".join(parts)


def render_figure_html(fg: dict) -> str:
    if len(fg["files"]) == 1:
        uri = img_to_data_uri(LATEX_FIG_DIR / fg["files"][0])
        img_tag = f"<img src='{uri}' alt='{html.escape(fg['label'])}'/>"
    else:
        u1 = img_to_data_uri(LATEX_FIG_DIR / fg["files"][0])
        u2 = img_to_data_uri(LATEX_FIG_DIR / fg["files"][1])
        img_tag = f"<div class='fig-pair'><img src='{u1}' alt='{fg['label']}A'/><img src='{u2}' alt='{fg['label']}B'/></div>"
    return (
        "<figure class='fig-block'>"
        + img_tag
        + f"<figcaption><strong>{html.escape(fg['label'])}.</strong> {md_inline_to_html(fg['caption'])}</figcaption>"
        + "</figure>"
    )


def find_chrome() -> str:
    for p in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(p).exists():
            return p
    raise RuntimeError("Neither Chrome nor Edge found for headless PDF printing.")


def html_to_pdf(html_path: Path, pdf_path: Path):
    chrome = find_chrome()
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Chrome PDF export failed ({res.returncode}): {res.stderr}")


def build_biorxiv_pdfs(main_blocks: List[dict], supp_blocks: List[dict], main_figs: List[dict], supp_figs: List[dict]):
    BIORXIV_DIR.mkdir(parents=True, exist_ok=True)
    title = main_blocks[0]["text"]

    # Main bioRxiv HTML
    parts = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
        f"<title>{html.escape(title)}</title>",
        f"<style>{PREPRINT_CSS}</style></head><body>",
        "<div class='banner'><span>bioRxiv Preprint Draft — Computational Biology / Bioinformatics</span><span>Release v2.0.0 (MIT Open Source)</span></div>",
        f"<h1 class='title'>{md_inline_to_html(title)}</h1>",
        "<div class='author-block'><div><strong>[Author Name]</strong><sup>1,*</sup></div>"
        "<div class='affil'><sup>1</sup>[Department / Institution, City, Country] &nbsp;|&nbsp; "
        "<sup>*</sup>Correspondence: <code>[corresponding.email@institution.edu]</code> &nbsp;|&nbsp; "
        f"Code &amp; Data: <a href='{REPO_URL}'>{REPO_URL}</a></div></div>",
    ]

    in_abs = False
    in_skip_figs = False
    in_refs = False
    eq_n = 0
    i = 1
    while i < len(main_blocks):
        b = main_blocks[i]
        if b["type"] == "hr":
            i += 1
            continue
        if b["type"] == "heading":
            ht = b["text"]
            if in_abs:
                parts.append("</div>")
                in_abs = False
            if ht == "Structured Abstract":
                parts.append("<div class='abstract-box'><h3>Abstract</h3>")
                in_abs = True
                i += 1
                continue
            if ht == "Highlights":
                parts.append("<div class='highlights-box'><h3>Highlights</h3><ul>")
                for hl in ELSEVIER_HIGHLIGHTS:
                    parts.append(f"<li>{html.escape(hl)}</li>")
                parts.append("</ul></div>")
                i += 1
                while i < len(main_blocks) and main_blocks[i]["type"] in ("ul", "hr"):
                    i += 1
                continue
            if ht == "Figure Captions":
                in_skip_figs = True
                # Insert all 6 main figures nicely here before Discussion!
                parts.append("<h2>Main Figures</h2>")
                for fg in main_figs:
                    parts.append(render_figure_html(fg))
                i += 1
                continue
            in_skip_figs = False
            in_refs = (ht == "References")
            tag = f"h{min(b['level'], 4)}"
            parts.append(f"<{tag}>{md_inline_to_html(ht)}</{tag}>")
            i += 1
            continue
        if in_skip_figs:
            i += 1
            continue
        if b["type"] == "para" and b["text"].startswith("**Table ") and i + 1 < len(main_blocks) and main_blocks[i + 1]["type"] == "table":
            tb = main_blocks[i + 1]
            parts.append(render_table_html(tb["header"], tb["aligns"], tb["rows"], b["text"], landscape=(len(tb["header"]) >= 11)))
            i += 2
            continue
        if b["type"] == "para":
            parts.append(f"<p>{md_inline_to_html(b['text'])}</p>")
        elif b["type"] == "math":
            eq_n += 1
            parts.append(f"<div class='eq-block'>{latex_math_to_html(b['text'])} &nbsp;&nbsp;({eq_n})</div>")
        elif b["type"] == "ul":
            parts.append("<ul>" + "".join(f"<li>{md_inline_to_html(x)}</li>" for x in b["items"]) + "</ul>")
        elif b["type"] == "ol":
            cls = " class='refs'" if in_refs else ""
            lis = []
            for it in b["items"]:
                extra = f"<div class='eq-block'>{latex_math_to_html(it['math'])}</div>" if it.get("math") else ""
                post = f"<div style='margin-top:3pt'>{md_inline_to_html(it['post_math'])}</div>" if it.get("post_math") else ""
                lis.append(f"<li>{md_inline_to_html(it['text'])}{extra}{post}</li>")
            parts.append(f"<ol{cls}>" + "".join(lis) + "</ol>")
        i += 1

    if in_abs:
        parts.append("</div>")
    parts.append("</body></html>")

    main_html_path = BIORXIV_DIR / "_tmp_main.html"
    main_pdf_path = BIORXIV_DIR / "bioRxiv_Preprint_Manuscript.pdf"
    main_html_path.write_text("\n".join(parts), encoding="utf-8")
    html_to_pdf(main_html_path, main_pdf_path)
    main_html_path.unlink(missing_ok=True)

    # Supplementary HTML -> PDF
    sparts = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
        "<title>Supplementary Materials</title>",
        f"<style>{PREPRINT_CSS}</style></head><body>",
        "<div class='banner'><span>Supplementary Materials — bioRxiv / Elsevier Submission</span><span>Release v2.0.0</span></div>",
        f"<h1 class='title'>Supplementary Materials: {md_inline_to_html(title)}</h1>",
    ]
    skip_sfigs = False
    i = 0
    while i < len(supp_blocks):
        b = supp_blocks[i]
        if i <= 2 and (b.get("level") == 1 or "Neuro-Symbolic Active" in b.get("text", "")):
            i += 1
            continue
        if b["type"] == "hr":
            i += 1
            continue
        if b["type"] == "heading":
            ht = b["text"]
            if ht == "Supplementary Figures":
                skip_sfigs = True
                sparts.append("<h2>Supplementary Figures</h2>")
                for fg in supp_figs:
                    sparts.append(render_figure_html(fg))
                i += 1
                continue
            skip_sfigs = False
            if b["level"] in (3, 4) and i + 1 < len(supp_blocks) and supp_blocks[i + 1]["type"] == "table":
                tb = supp_blocks[i + 1]
                sparts.append(render_table_html(tb["header"], tb["aligns"], tb["rows"], f"**{ht}**", landscape=(ht.startswith("Table S3") or ht.startswith("Table S4"))))
                i += 2
                continue
            tag = f"h{min(b['level'], 4)}"
            sparts.append(f"<{tag}>{md_inline_to_html(ht)}</{tag}>")
            i += 1
            continue
        if skip_sfigs:
            i += 1
            continue
        if b["type"] == "para":
            sparts.append(f"<p>{md_inline_to_html(b['text'])}</p>")
        elif b["type"] == "math":
            sparts.append(f"<div class='eq-block'>{latex_math_to_html(b['text'])}</div>")
        elif b["type"] == "ul":
            sparts.append("<ul>" + "".join(f"<li>{md_inline_to_html(x)}</li>" for x in b["items"]) + "</ul>")
        elif b["type"] == "ol":
            lis = []
            for it in b["items"]:
                extra = f"<div class='eq-block'>{latex_math_to_html(it['math'])}</div>" if it.get("math") else ""
                post = f"<div style='margin-top:3pt'>{md_inline_to_html(it['post_math'])}</div>" if it.get("post_math") else ""
                lis.append(f"<li>{md_inline_to_html(it['text'])}{extra}{post}</li>")
            sparts.append("<ol>" + "".join(lis) + "</ol>")
        i += 1
    sparts.append("</body></html>")

    supp_html_path = BIORXIV_DIR / "_tmp_supp.html"
    supp_pdf_path = BIORXIV_DIR / "bioRxiv_Supplementary_Materials.pdf"
    supp_html_path.write_text("\n".join(sparts), encoding="utf-8")
    html_to_pdf(supp_html_path, supp_pdf_path)
    supp_html_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 4. VALIDATORS + RELEASE ZIP BUNDLE + CHECKLIST
# ---------------------------------------------------------------------------

def validate_latex(tex_str: str, name: str, bib_str: str):
    errors = []
    # Check balanced braces (excluding escaped \{ \})
    cleaned = re.sub(r"\\[{}]", "", tex_str)
    if cleaned.count("{") != cleaned.count("}"):
        errors.append(f"{name}: unbalanced braces ({{={cleaned.count('{')}, }}={cleaned.count('}')})")
    # Check environments begin/end counts
    begins = re.findall(r"\\begin\{([^}]+)\}", tex_str)
    ends = re.findall(r"\\end\{([^}]+)\}", tex_str)
    if sorted(begins) != sorted(ends):
        errors.append(f"{name}: mismatched environments begin={begins} vs end={ends}")
    # Check no stray markdown ** or ##
    if "**" in tex_str:
        errors.append(f"{name}: stray Markdown '**' detected")
    if re.search(r"(?m)^#{1,4}\s", tex_str):
        errors.append(f"{name}: stray Markdown heading detected")
    # Check all \cite keys exist in bib
    bib_keys_defined = set(re.findall(r"@\w+\{([^,]+),", bib_str))
    for grp in re.findall(r"\\cite\{([^}]+)\}", tex_str):
        for k in grp.split(","):
            if k.strip() not in bib_keys_defined:
                errors.append(f"{name}: undefined citation key '{k.strip()}'")
    # Check all \includegraphics exist
    for fig in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex_str):
        if not (LATEX_DIR / fig).exists():
            errors.append(f"{name}: missing figure '{fig}'")
    # Check no raw non-ASCII Unicode (pdflatex safe)
    non_ascii = [(idx + 1, line) for idx, line in enumerate(tex_str.splitlines()) if any(ord(ch) > 127 for ch in line)]
    if non_ascii:
        errors.append(f"{name}: non-ASCII chars on {len(non_ascii)} lines, first: L{non_ascii[0][0]}: {non_ascii[0][1][:80]}")
    return errors


def validate_outputs(main_tex: str, supp_tex: str):
    import fitz

    report = {"latex_errors": [], "docx": {}, "pdfs": {}, "highlights_lengths": [len(h) for h in ELSEVIER_HIGHLIGHTS]}
    bib_str = (LATEX_DIR / "references.bib").read_text(encoding="utf-8")
    report["latex_errors"].extend(validate_latex(main_tex, "manuscript_elsarticle.tex", bib_str))
    report["latex_errors"].extend(validate_latex(supp_tex, "supplementary_elsarticle.tex", bib_str))

    for dname in ("Title_Page.docx", "Highlights.docx", "Cover_Letter_CBM.docx", "Manuscript_Elsevier.docx", "Supplementary_Materials_Elsevier.docx"):
        p = WORD_DIR / dname
        d = Document(str(p))
        all_txt = "\n".join(x.text for x in d.paragraphs)
        for tbl in d.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    all_txt += "\n" + cell.text
        leaks = []
        if "**" in all_txt:
            leaks.append("**")
        if "$" in all_txt:
            leaks.append("$")
        if r"\text{" in all_txt or r"\times" in all_txt or r"\kappa" in all_txt or r"\le" in all_txt or r"\ge" in all_txt:
            leaks.append("raw_latex")
        report["docx"][dname] = {
            "bytes": p.stat().st_size,
            "paragraphs": len(d.paragraphs),
            "tables": len(d.tables),
            "inline_shapes": len(d.inline_shapes),
            "leaks": leaks,
        }

    for pname in ("bioRxiv_Preprint_Manuscript.pdf", "bioRxiv_Supplementary_Materials.pdf"):
        p = BIORXIV_DIR / pname
        pdf = fitz.open(str(p))
        full_txt = "\n".join(pg.get_text() for pg in pdf)
        leaks = []
        if "**" in full_txt:
            leaks.append("**")
        if "$" in full_txt:
            leaks.append("$")
        if r"\text{" in full_txt or r"\times" in full_txt or r"\kappa" in full_txt or r"\le" in full_txt or r"\ge" in full_txt:
            leaks.append("raw_latex")
        report["pdfs"][pname] = {
            "bytes": p.stat().st_size,
            "pages": len(pdf),
            "leaks": leaks,
        }
        pdf.close()

    return report


def build_release_zip_and_checklist():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    # Build Overleaf / Editorial Manager ready LaTeX zip
    zip_path = DIST_DIR / f"elsarticle_latex_submission_{VERSION_TAG}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(LATEX_DIR.rglob("*")):
            if f.is_file():
                zf.write(f, arcname=f.relative_to(LATEX_DIR))

    checklist = f"""# Submission Package Checklist (`{VERSION_TAG}`)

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

### 2. Elsevier LaTeX (`latex_elsarticle/` & `release_assets/elsarticle_latex_submission_{VERSION_TAG}.zip`)
- `manuscript_elsarticle.tex` (`elsarticle` `preprint,12pt,number,sort&compress`)
- `references.bib` (20 verified DOI BibTeX entries)
- `supplementary_elsarticle.tex`
- `figures/` (`Fig1.png`–`Fig6.png`, `FigS1.png`, `FigS2.png`, `FigS3A.png`, `FigS3B.png`)
- `README_COMPILE.md` (Overleaf 1-click upload & local `pdflatex + bibtex` commands)

### 3. bioRxiv Preprint PDFs (`biorxiv_preprint/`)
- `bioRxiv_Preprint_Manuscript.pdf` — Camera-ready single-column academic preprint PDF with inline Figures 1–6 and Tables 1–4
- `bioRxiv_Supplementary_Materials.pdf` — Camera-ready Supplementary PDF with landscape Tables S3/S4 and Figures S1–S3

### 4. Zenodo Archival DOI Steps (After GitHub Release `{VERSION_TAG}`)
1. Sign in to https://zenodo.org with your GitHub account (`AnAcretiondisk9986`).
2. Go to **GitHub -> Enable** for `scRNA-differential-diagnosis-agent`.
3. Because `{VERSION_TAG}` is published as a GitHub Release, Zenodo will mint a permanent citable DOI automatically (or click *Create release* for `v2.0.1` if enabling Zenodo after `v2.0.0`).
"""
    (SUB_DIR / "SUBMISSION_CHECKLIST.md").write_text(checklist, encoding="utf-8")


def main():
    main_blocks = parse_markdown_blocks(MAIN_MD.read_text(encoding="utf-8"))
    supp_blocks = parse_markdown_blocks(SUPP_MD.read_text(encoding="utf-8"))
    main_figs = extract_figure_captions(main_blocks, is_supp=False)
    supp_figs = extract_figure_captions(supp_blocks, is_supp=True)
    assert len(main_figs) == 6, f"Expected 6 main figs, got {len(main_figs)}"
    assert len(supp_figs) == 3, f"Expected 3 supp figs, got {len(supp_figs)}"

    main_tex, supp_tex = build_latex_package(main_blocks, supp_blocks, main_figs, supp_figs)
    build_word_package(main_blocks, supp_blocks, main_figs, supp_figs)
    build_biorxiv_pdfs(main_blocks, supp_blocks, main_figs, supp_figs)
    build_release_zip_and_checklist()
    report = validate_outputs(main_tex, supp_tex)
    print(json.dumps(report, indent=2))
    if report["latex_errors"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
