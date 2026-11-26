"""
bio_tools.py
Lightweight, deterministic CLI toolset for Pi Agent & OpenCode GO API runs.
Supports:
  1) list-cases                                : list all 27 blinded benchmark case IDs
  2) get-case   --case-id <ID>                 : return blinded static marker input (NO ground truth)
  3) search-db  --genes "G1,G2,..." [--tissue Blood] [--top 6]
                                               : hypergeometric enrichment in CellMarker 2.0 (Normal) & PanglaoDB
                                                 with explicit set-size K, PMID counts, and giant-set warnings
  4) query-expr --case-id <ID> --genes "G1,G2,..."
                                               : active differential-diagnosis lookup of arbitrary positive/negative markers
  5) top-genes  --case-id <ID> [--by specificity|expression] [--limit 15]
                                               : inspect top genes ranked by specificity (pct_in - pct_out) or avg_log_exp

Pure Python 3 stdlib (zero external packages).
"""
import argparse
import json
import math
import os
import sqlite3
import sys

BASE = r"D:\探索"
BENCH_DIR = os.path.join(BASE, "benchmark")
DB_PATH = os.path.join(BENCH_DIR, "bio_sandbox.sqlite")
BLINDED_JSON = os.path.join(BENCH_DIR, "benchmark_cases_blinded.json")
BG_GENES_N = 13714  # PBMC 3k expressed gene universe


def log_comb(n: int, k: int) -> float:
    if k < 0 or k > n:
        return float("-inf")
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def hypergeom_sf(k_hit: int, K_set: int, N_bg: int, n_query: int) -> float:
    """Exact upper-tail P(X >= k_hit) for hypergeometric distribution."""
    if k_hit <= 0:
        return 1.0
    K_set = min(K_set, N_bg)
    n_query = min(n_query, N_bg)
    max_k = min(K_set, n_query)
    if k_hit > max_k:
        return 0.0
    denom = log_comb(N_bg, n_query)
    log_terms = []
    for x in range(k_hit, max_k + 1):
        if n_query - x <= N_bg - K_set:
            lp = log_comb(K_set, x) + log_comb(N_bg - K_set, n_query - x) - denom
            log_terms.append(lp)
    if not log_terms:
        return 0.0
    m = max(log_terms)
    p = math.exp(m) * sum(math.exp(lt - m) for lt in log_terms)
    return min(1.0, max(1e-300, p))


def parse_genes(gene_str: str) -> list[str]:
    seen = set()
    out = []
    for g in gene_str.replace(";", ",").replace(" ", ",").split(","):
        g = g.strip().upper()
        if g and g not in seen:
            seen.add(g)
            out.append(g)
    return out


def cmd_list_cases() -> dict:
    with open(BLINDED_JSON, "r", encoding="utf-8") as f:
        cases = json.load(f)
    return {
        "n_cases": len(cases),
        "cases": [{"case_id": c["case_id"], "tissue": c["tissue"], "n_cells": c["n_cells"]} for c in cases],
    }


def cmd_get_case(case_id: str) -> dict:
    with open(BLINDED_JSON, "r", encoding="utf-8") as f:
        cases = json.load(f)
    for c in cases:
        if c["case_id"] == case_id:
            return c
    return {"error": f"case_id '{case_id}' not found"}


def cmd_search_db(genes: list[str], tissue: str = "Blood", top_k: int = 6, normal_only: bool = True) -> dict:
    if not genes:
        return {"error": "No valid gene symbols provided"}
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in genes)
    n_q = len(genes)

    # --- 1) CellMarker 2.0 ---
    cm_where = [f"g.gene IN ({placeholders})"]
    cm_params = list(genes)
    if normal_only:
        cm_where.append("g.sample_class = 'Normal cell'")
    if tissue and tissue.lower() != "all":
        cm_where.append("LOWER(g.tissue_class) = LOWER(?)")
        cm_params.append(tissue)

    cm_sql = f"""
        SELECT g.cell_name, g.tissue_class, s.k_genes,
               COUNT(DISTINCT g.gene) AS n_hit,
               SUM(CASE WHEN g.pmid_count >= 2 THEN 1 ELSE 0 END) AS multi_pmid_hits,
               GROUP_CONCAT(g.gene || '(' || g.pmid_count || ')', ',') AS matched
        FROM cellmarker_gene g
        JOIN cellmarker_set_size s
          ON g.cell_name = s.cell_name
         AND g.sample_class = s.sample_class
         AND g.tissue_class = s.tissue_class
        WHERE {' AND '.join(cm_where)}
        GROUP BY g.cell_name, g.tissue_class, s.k_genes
    """
    cm_rows = cur.execute(cm_sql, cm_params).fetchall()
    cm_scored = []
    for cname, tclass, k_set, n_hit, mp_hits, matched in cm_rows:
        p = hypergeom_sf(n_hit, k_set, BG_GENES_N, n_q)
        neg_log10_p = round(-math.log10(p), 2)
        warning = "GIANT_SET_BIAS_RISK(K>500)" if k_set > 500 else ""
        cm_scored.append({
            "cell_type": cname,
            "tissue": tclass,
            "K_set_size": k_set,
            "n_hit": n_hit,
            "multi_pmid_hits": mp_hits,
            "neg_log10_p": neg_log10_p,
            "matched_genes_with_pmid_n": matched,
            "warning": warning,
        })
    cm_scored.sort(key=lambda x: (-x["neg_log10_p"], x["K_set_size"]))

    # --- 2) PanglaoDB ---
    pd_where = [f"g.gene IN ({placeholders})"]
    pd_params = list(genes)
    if tissue and tissue.lower() in ("blood", "pbmc", "immune", "immune system"):
        pd_where.append("g.organ IN ('Immune system', 'Blood')")
    elif tissue and tissue.lower() != "all":
        pd_where.append("LOWER(g.organ) LIKE LOWER(?)")
        pd_params.append(f"%{tissue}%")

    pd_sql = f"""
        SELECT g.cell_type, g.organ, s.k_genes,
               COUNT(DISTINCT g.gene) AS n_hit,
               SUM(g.canonical_marker) AS canonical_hits,
               ROUND(AVG(g.ubiquitousness_index), 3) AS avg_ubiq,
               GROUP_CONCAT(g.gene, ',') AS matched
        FROM panglaodb_gene g
        JOIN panglaodb_set_size s
          ON g.cell_type = s.cell_type AND g.organ = s.organ
        WHERE {' AND '.join(pd_where)}
        GROUP BY g.cell_type, g.organ, s.k_genes
    """
    pd_rows = cur.execute(pd_sql, pd_params).fetchall()
    pd_scored = []
    for ctype, organ, k_set, n_hit, canon_hits, avg_ubiq, matched in pd_rows:
        p = hypergeom_sf(n_hit, k_set, BG_GENES_N, n_q)
        pd_scored.append({
            "cell_type": ctype,
            "organ": organ,
            "K_set_size": k_set,
            "n_hit": n_hit,
            "canonical_hits": canon_hits,
            "avg_ubiquitousness": avg_ubiq,
            "neg_log10_p": round(-math.log10(p), 2),
            "matched_genes": matched,
        })
    pd_scored.sort(key=lambda x: (-x["neg_log10_p"], x["K_set_size"]))
    conn.close()

    return {
        "query_genes_n": n_q,
        "tissue_filter": tissue,
        "cellmarker_top": cm_scored[:top_k],
        "panglaodb_top": pd_scored[:top_k],
    }


def classify_expr(pct_in: float, pct_out: float, diff_pct: float, avg_exp: float) -> str:
    if pct_in < 0.05 and avg_exp < 0.08:
        return "ABSENT"
    if pct_in >= 0.40 and diff_pct >= 0.25:
        return "HIGH_SPECIFIC"
    if pct_in >= 0.20 and diff_pct >= 0.12:
        return "MODERATE_SPECIFIC"
    if pct_in >= 0.40 and diff_pct < 0.10:
        return "EXPRESSED_NONSPECIFIC"
    return "LOW_OR_WEAK"


def cmd_query_expr(case_id: str, genes: list[str]) -> dict:
    if not genes:
        return {"error": "No valid gene symbols provided"}
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Check case exists
    exists = cur.execute("SELECT 1 FROM cluster_expr WHERE case_id = ? LIMIT 1", (case_id,)).fetchone()
    if not exists:
        conn.close()
        return {"error": f"case_id '{case_id}' not found in cluster_expr"}

    placeholders = ",".join("?" for _ in genes)
    rows = cur.execute(
        f"""SELECT gene, avg_log_exp, bg_log_exp, pct_in, pct_out, diff_pct
            FROM cluster_expr
            WHERE case_id = ? AND gene IN ({placeholders})""",
        [case_id] + genes,
    ).fetchall()
    conn.close()

    found = {r[0]: r for r in rows}
    results = []
    for g in genes:
        if g in found:
            _, avg_e, bg_e, pin, pout, diff = found[g]
            results.append({
                "gene": g,
                "avg_log_exp": avg_e,
                "bg_log_exp": bg_e,
                "pct_in": pin,
                "pct_out": pout,
                "diff_pct": diff,
                "call": classify_expr(pin, pout, diff, avg_e),
            })
        else:
            results.append({
                "gene": g,
                "avg_log_exp": 0.0,
                "bg_log_exp": 0.0,
                "pct_in": 0.0,
                "pct_out": 0.0,
                "diff_pct": 0.0,
                "call": "ABSENT",
            })
    return {"case_id": case_id, "queried_genes": results}


def cmd_top_genes(case_id: str, by: str = "specificity", limit: int = 15) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    order_col = "diff_pct DESC, avg_log_exp DESC" if by == "specificity" else "avg_log_exp DESC"
    rows = cur.execute(
        f"""SELECT gene, avg_log_exp, bg_log_exp, pct_in, pct_out, diff_pct
            FROM cluster_expr
            WHERE case_id = ?
            ORDER BY {order_col}
            LIMIT ?""",
        (case_id, limit),
    ).fetchall()
    conn.close()
    if not rows:
        return {"error": f"case_id '{case_id}' not found"}
    return {
        "case_id": case_id,
        "ranked_by": by,
        "genes": [
            {
                "gene": r[0], "avg_log_exp": r[1], "bg_log_exp": r[2],
                "pct_in": r[3], "pct_out": r[4], "diff_pct": r[5],
                "call": classify_expr(r[3], r[4], r[5], r[1]),
            }
            for r in rows
        ],
    }


LINEAGE_PANEL = {
    "T_cell": ["CD3D", "CD3E", "CD3G", "TRAC", "IL7R", "CD4", "CD8A", "CD8B"],
    "B_cell": ["MS4A1", "CD79A", "CD79B", "CD19", "BANK1", "TCL1A"],
    "NK_cell": ["KLRF1", "NCAM1", "GNLY", "NKG7", "PRF1", "KLRD1"],
    "Monocyte_CD14": ["CD14", "LYZ", "S100A8", "S100A9", "VCAN", "FCN1"],
    "Monocyte_CD16": ["FCGR3A", "MS4A7", "MS4A4A", "CDKN1C", "CSF1R"],
    "Dendritic_cDC2": ["CD1C", "FCER1A", "CLEC10A", "PLD4"],
    "Platelet": ["PPBP", "PF4", "GP9", "ITGA2B", "GNG11"],
    "MT_Stress_Artifact": ["MT-CO1", "MT-CO2", "MT-CO3", "MT-ND1", "MT-ND4", "MT-ATP6", "MT-CYB"],
}


def cmd_screen_lineage(case_id: str) -> dict:
    """Systematic pan-lineage panel screen to detect heterotypic doublets and MT/noise artifacts."""
    all_panel_genes = []
    seen = set()
    for gl in LINEAGE_PANEL.values():
        for g in gl:
            if g not in seen:
                seen.add(g)
                all_panel_genes.append(g)

    expr_res = cmd_query_expr(case_id, all_panel_genes)
    if "error" in expr_res:
        return expr_res
    by_gene = {r["gene"]: r for r in expr_res["queried_genes"]}

    lineage_summary = {}
    strong_lineages = []
    for lin, gl in LINEAGE_PANEL.items():
        recs = [by_gene[g] for g in gl]
        pos_spec = [r for r in recs if r["call"] in ("HIGH_SPECIFIC", "MODERATE_SPECIFIC")]
        max_diff = round(max(r["diff_pct"] for r in recs), 4)
        max_pct = round(max(r["pct_in"] for r in recs), 4)
        lineage_summary[lin] = {
            "n_specific_positive": len(pos_spec),
            "max_pct_in": max_pct,
            "max_diff_pct": max_diff,
            "specific_genes": [f"{r['gene']}(in={r['pct_in']},diff={r['diff_pct']})" for r in pos_spec],
        }
        if lin != "MT_Stress_Artifact" and len(pos_spec) >= 2 and max_diff >= 0.25:
            strong_lineages.append(lin)

    # Check mutually exclusive lineage combinations (ignoring biologically overlapping cytotoxic/myeloid pairs)
    exclusive_groups = {
        "T": {"T_cell"},
        "B": {"B_cell"},
        "Myeloid": {"Monocyte_CD14", "Monocyte_CD16", "Dendritic_cDC2"},
        "Platelet": {"Platelet"},
    }
    active_exclusive = []
    for grp, members in exclusive_groups.items():
        if any(m in strong_lineages for m in members):
            active_exclusive.append(grp)
    # Also flag NK + B, NK + Myeloid, NK + Platelet (but NOT T + NK when CD3D/CD8A are present)
    if "NK_cell" in strong_lineages and "T_cell" not in strong_lineages:
        active_exclusive.append("NK_only")

    conflict_flag = len(active_exclusive) >= 2
    no_lineage_flag = len(strong_lineages) == 0

    return {
        "case_id": case_id,
        "strong_lineages_detected": strong_lineages,
        "active_exclusive_compartments": active_exclusive,
        "doublet_conflict_alert": conflict_flag,
        "no_specific_lineage_alert": no_lineage_flag,
        "panel_details": lineage_summary,
    }


def main():
    parser = argparse.ArgumentParser(description="Local Bioinformatics Tools for Cell Annotation Agents")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-cases")

    p_get = sub.add_parser("get-case")
    p_get.add_argument("--case-id", required=True)

    p_db = sub.add_parser("search-db")
    p_db.add_argument("--genes", required=True, help="Comma-separated gene symbols")
    p_db.add_argument("--tissue", default="Blood", help="Tissue filter (default: Blood; use 'all' for pan-tissue)")
    p_db.add_argument("--top", type=int, default=6)
    p_db.add_argument("--include-cancer", action="store_true")

    p_ex = sub.add_parser("query-expr")
    p_ex.add_argument("--case-id", required=True)
    p_ex.add_argument("--genes", required=True, help="Comma-separated gene symbols to inspect")

    p_top = sub.add_parser("top-genes")
    p_top.add_argument("--case-id", required=True)
    p_top.add_argument("--by", choices=["specificity", "expression"], default="specificity")
    p_top.add_argument("--limit", type=int, default=15)

    p_scr = sub.add_parser("screen-lineage")
    p_scr.add_argument("--case-id", required=True)

    args = parser.parse_args()
    if args.cmd == "list-cases":
        res = cmd_list_cases()
    elif args.cmd == "get-case":
        res = cmd_get_case(args.case_id)
    elif args.cmd == "search-db":
        res = cmd_search_db(parse_genes(args.genes), tissue=args.tissue, top_k=args.top, normal_only=not args.include_cancer)
    elif args.cmd == "query-expr":
        res = cmd_query_expr(args.case_id, parse_genes(args.genes))
    elif args.cmd == "top-genes":
        res = cmd_top_genes(args.case_id, by=args.by, limit=args.limit)
    elif args.cmd == "screen-lineage":
        res = cmd_screen_lineage(args.case_id)
    else:
        res = {"error": "unknown command"}

    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
