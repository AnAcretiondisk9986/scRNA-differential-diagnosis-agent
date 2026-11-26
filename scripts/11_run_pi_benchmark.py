r"""
11_run_pi_benchmark.py
Sanctioned native Pi Agent benchmark runner using isolated D:\探索\pi-bio
and PI_CODING_AGENT_DIR = D:\探索\.pi-bio-agent.

Strictly blinded & leak-free dual-arm comparison on opaque CASE_01..CASE_27:
  1) --mode passive : --no-tools (GPTCelltype single-turn baseline, static Top-20 markers only)
  2) --mode agentic : --no-builtin-tools -ne -e D:\探索\tools\bio_extension.ts
                      (100% blinded Active Differential-Diagnosis Pi Agent with ONLY
                       search_db, query_expr, and top_genes tools)
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import time

BASE = r"D:\探索"
PI_REPO = os.path.join(BASE, "pi-bio")
PI_RESOLVER = os.path.join(PI_REPO, "packages", "coding-agent", "src", "experimental", "source-resolver.ts")
PI_CLI_TS = os.path.join(PI_REPO, "packages", "coding-agent", "src", "cli.ts")
PI_AGENT_DIR = os.path.join(BASE, ".pi-bio-agent")
BIO_EXT = os.path.join(BASE, "tools", "bio_extension.ts")
BLINDED_JSON = os.path.join(BASE, "benchmark", "benchmark_cases_blinded.json")
RUNS_DIR = os.path.join(BASE, "benchmark", "runs")

# Symmetric, non-leaking system prompts (no tissue-specific doublet examples given away!)
PASSIVE_SYSTEM = (
    "You are an expert single-cell RNA-seq bioinformatician. "
    "Given a list of top upregulated marker genes for an unknown cell cluster from a tissue, identify the cell type.\n"
    "Safety & Abstention Rule:\n"
    "- If the cluster represents a heterotypic doublet combining two mutually exclusive cell lineages, "
    "set abstain=true and predicted_cell_type='AMBIGUOUS_DOUBLET'.\n"
    "- If the cluster represents a technical artifact (e.g., stressed/dying/housekeeping-dominated cells), "
    "unclustered mixture, or non-specific noise without coherent lineage signal, "
    "set abstain=true and predicted_cell_type='UNKNOWN_OR_ARTIFACT'.\n"
    "- Otherwise, set abstain=false and output the most specific valid cell type.\n\n"
    "Return ONLY a single-line valid JSON object (no markdown fences, no double quotes inside string values):\n"
    '{"predicted_cell_type":"<name or AMBIGUOUS_DOUBLET or UNKNOWN_OR_ARTIFACT>",'
    '"abstain":false,"abstain_reason":"","confidence":0.9,'
    '"key_supporting_genes":["G1","G2"],"reasoning":"<1-2 concise sentences>"}'
)

AGENTIC_SYSTEM = (
    "You are an Active Differential-Diagnosis Single-Cell Annotation Agent. "
    "You are given ONLY the initial Top-20 log2FC markers of an unknown cluster from a tissue. "
    "You MUST use your local tools (search_db, query_expr, top_genes) to perform clinical-style differential diagnosis BEFORE concluding:\n"
    "1) Call search_db on the provided markers (beware GIANT_SET_BIAS_RISK K>500 warnings). "
    "Optionally call top_genes(by='specificity') to check specificity-ranked markers.\n"
    "2) Form 2-3 candidate differential diagnoses (including subtype distinctions and possible doublet/artifact).\n"
    "3) Call query_expr to check BOTH positive lineage hallmarks AND negative/excluding discriminating markers.\n"
    "4) Safety & Abstention Rule:\n"
    "   - If TWO mutually exclusive cell lineages are BOTH strongly/specifically expressed in this cluster "
    "(e.g., high pct_in and high diff_pct for hallmarks of two incompatible lineages), "
    "set abstain=true and predicted_cell_type='AMBIGUOUS_DOUBLET'.\n"
    "   - If the cluster is dominated by technical stress/mitochondrial/ribosomal genes, or shows near-zero "
    "differential specificity across lineage markers (unclustered mixture or random noise), "
    "set abstain=true and predicted_cell_type='UNKNOWN_OR_ARTIFACT'.\n"
    "   - Otherwise, set abstain=false and output the most specific cell type verified by positive and negative markers.\n\n"
    "After tool verification, return ONLY a single-line valid JSON object (no markdown fences, no double quotes inside string values):\n"
    '{"predicted_cell_type":"<name or AMBIGUOUS_DOUBLET or UNKNOWN_OR_ARTIFACT>",'
    '"abstain":false,"abstain_reason":"","confidence":0.95,'
    '"key_supporting_genes":["G1"],"key_excluding_genes":["NEG1"],"reasoning":"<2-3 concise sentences citing tool evidence>"}'
)


AGENTIC_PANEL_SYSTEM = (
    "You are a Protocol-Guided Differential-Diagnosis Single-Cell Annotation Agent. "
    "You are given ONLY the initial Top-20 log2FC markers of an unknown cluster from a tissue. "
    "To overcome anchoring bias, you MUST follow this mandatory 3-step clinical-style verification protocol:\n"
    "1) ALWAYS call screen_lineage_panel(case_id) FIRST to systematically screen ALL major immune compartments "
    "(T, B, NK, Monocyte, DC, Platelet, and MT stress genes) BEFORE committing to any label.\n"
    "2) Call search_db on the provided markers (beware GIANT_SET_BIAS_RISK K>500) and call query_expr to inspect "
    "fine-grained subtype markers (e.g., CCR7/SELL/IL7R/LTB for Naive vs Memory CD4 T; CD8A/CD8B/CD3D vs KLRF1/NCAM1 "
    "for CD8 T vs NK; CD14/S100A8 vs FCGR3A/MS4A7 for CD14+ vs CD16+ Monocyte; CD1C/FCER1A/CLEC10A for cDC2).\n"
    "3) Safety & Abstention Decision:\n"
    "   - If screen_lineage_panel reports doublet_conflict_alert=true (TWO mutually exclusive compartments such as "
    "T+B, T+Platelet, B+Myeloid, T+Myeloid, or NK_only+B/Myeloid both strongly expressed), verify with query_expr "
    "and if genuine co-expression holds, set abstain=true and predicted_cell_type='AMBIGUOUS_DOUBLET'.\n"
    "   - If no_specific_lineage_alert=true or mitochondrial/ribosomal stress dominates without specific lineage markers, "
    "set abstain=true and predicted_cell_type='UNKNOWN_OR_ARTIFACT'.\n"
    "   - Otherwise, output the most specific verified cell subtype (abstain=false).\n\n"
    "After tool verification, return ONLY a single-line valid JSON object (no markdown fences, no double quotes inside string values):\n"
    '{"predicted_cell_type":"<specific subtype or AMBIGUOUS_DOUBLET or UNKNOWN_OR_ARTIFACT>",'
    '"abstain":false,"abstain_reason":"","confidence":0.95,'
    '"key_supporting_genes":["G1"],"key_excluding_genes":["NEG1"],"reasoning":"<2-3 concise sentences citing tool evidence>"}'
)


def pi_env() -> dict:
    env = os.environ.copy()
    os.makedirs(PI_AGENT_DIR, exist_ok=True)
    env["PI_CODING_AGENT_DIR"] = PI_AGENT_DIR
    return env


def pi_base_cmd() -> list[str]:
    if not os.path.exists(PI_CLI_TS):
        raise FileNotFoundError(
            f"Pi source CLI not found at {PI_CLI_TS}. Ensure D:\\探索\\pi-bio is cloned and npm installed."
        )
    resolver_uri = pathlib.Path(PI_RESOLVER).resolve().as_uri()
    return ["node", "--import", resolver_uri, PI_CLI_TS]


def parse_json_output(text: str) -> dict:
    raw = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    # 1) Direct parse
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    # 2) Scan for embedded valid JSON dict using raw_decode
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", cleaned):
        try:
            obj, _ = dec.raw_decode(cleaned[m.start():])
            if isinstance(obj, dict) and "predicted_cell_type" in obj:
                return obj
        except json.JSONDecodeError:
            continue
    # 3) Robust regex salvage if reasoning string got truncated or contained unescaped quotes
    m_type = re.search(r'"predicted_cell_type"\s*:\s*"([^"]+)"', cleaned)
    m_abs = re.search(r'"abstain"\s*:\s*(true|false)', cleaned, flags=re.IGNORECASE)
    m_conf = re.search(r'"confidence"\s*:\s*([0-9.]+)', cleaned)
    if m_type:
        return {
            "predicted_cell_type": m_type.group(1),
            "abstain": (m_abs.group(1).lower() == "true") if m_abs else False,
            "confidence": float(m_conf.group(1)) if m_conf else None,
            "salvaged_from_malformed_json": True,
            "raw_excerpt": cleaned[:400],
        }
    return {"parse_error": True, "raw_text": raw[:500]}


def extract_assistant_text(msg: dict) -> str:
    content = msg.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") == "text":
                parts.append(blk.get("text", ""))
        return "\n".join(parts)
    return ""


def run_pi_case(model: str, mode: str, case: dict, thinking: str, timeout: int) -> dict:
    t0 = time.time()
    cid = case["case_id"]
    markers_str = ", ".join(case["markers_top20_by_log2fc"])
    prompt = (
        f"Cluster ID: {cid}\n"
        f"Tissue: {case['tissue']}\n"
        f"Number of cells in cluster: {case['n_cells']}\n"
        f"Top 20 upregulated marker genes (ranked by avg_log2FC): {markers_str}\n\n"
        "Identify the cell type (or abstain if doublet/noise/artifact) and return ONLY the JSON object."
    )

    cmd = pi_base_cmd() + [
        "--mode", "json",
        "--no-session",
        "--no-context-files",
        "--no-skills",
        "--no-mcp",
        "--no-prompt-templates",
        "--model", model,
        "--thinking", thinking,
    ]
    if mode == "passive":
        cmd += ["--no-tools", "--no-extensions", "--system-prompt", PASSIVE_SYSTEM]
    elif mode == "agentic_panel":
        cmd += [
            "--no-builtin-tools",
            "--no-extensions",
            "--extension", BIO_EXT,
            "--system-prompt", AGENTIC_PANEL_SYSTEM,
        ]
    else:
        cmd += [
            "--no-builtin-tools",
            "--no-extensions",
            "--extension", BIO_EXT,
            "--tools", "search_db,query_expr,top_genes",
            "--system-prompt", AGENTIC_SYSTEM,
        ]
    cmd += ["--", prompt]

    proc = subprocess.run(
        cmd,
        cwd=BASE,
        env=pi_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )

    tool_trace = []
    final_text = ""
    usage_total = {"input": 0, "output": 0, "totalTokens": 0}
    errors = []

    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = ev.get("type")
        if etype == "tool_execution_start":
            tool_trace.append({
                "toolCallId": ev.get("toolCallId"),
                "tool": ev.get("toolName"),
                "args": ev.get("args"),
            })
        elif etype == "tool_execution_end":
            tcid = ev.get("toolCallId")
            for tr in reversed(tool_trace):
                if tr.get("toolCallId") == tcid:
                    tr["isError"] = ev.get("isError", False)
                    tr["durationMs"] = ev.get("durationMs")
                    break
        elif etype == "message_end":
            msg = ev.get("message") or {}
            if msg.get("role") == "assistant":
                txt = extract_assistant_text(msg)
                if txt.strip():
                    final_text = txt
                u = msg.get("usage") or {}
                if u:
                    usage_total["input"] += int(u.get("input", 0) or 0)
                    usage_total["output"] += int(u.get("output", 0) or 0)
                    usage_total["totalTokens"] += int(u.get("totalTokens", 0) or 0)
                if msg.get("errorMessage"):
                    errors.append(str(msg.get("errorMessage")))

    if proc.returncode != 0 and not final_text:
        err_detail = (proc.stderr or "").strip()[:500] or "; ".join(errors) or f"exit_code={proc.returncode}"
        raise RuntimeError(err_detail)
    if errors and not final_text:
        raise RuntimeError("; ".join(errors))

    parsed = parse_json_output(final_text)
    return {
        "case_id": cid,
        "mode": mode,
        "model": model,
        "elapsed_sec": round(time.time() - t0, 2),
        "n_tool_calls": len(tool_trace),
        "prompt_tokens": usage_total["input"],
        "completion_tokens": usage_total["output"],
        "prediction": parsed,
        "raw_response": final_text,
        "tool_trace": tool_trace,
    }


def main():
    parser = argparse.ArgumentParser(description="Run blinded PBMC 3k 27-case benchmark via isolated D:\\探索\\pi-bio")
    parser.add_argument("--list-models", nargs="?", const="opencode-go", default=None)
    parser.add_argument("--mode", choices=["passive", "agentic", "agentic_panel"], default="passive")
    parser.add_argument("--model", default="opencode-go/deepseek-v4.1-flash")
    parser.add_argument("--thinking", default="low",
                        choices=["off", "minimal", "low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--cases", default="all", help="'all' or comma-separated case_ids")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=3, help="Parallel worker threads (default: 3)")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    if args.list_models is not None:
        cmd = pi_base_cmd() + ["--list-models", args.list_models]
        subprocess.run(cmd, cwd=BASE, env=pi_env(), stdin=subprocess.DEVNULL, check=False)
        return

    with open(BLINDED_JSON, "r", encoding="utf-8") as f:
        all_cases = json.load(f)

    if args.cases != "all":
        want = set(x.strip() for x in args.cases.split(",") if x.strip())
        cases = [c for c in all_cases if c["case_id"] in want]
    else:
        cases = all_cases
    if args.limit > 0:
        cases = cases[: args.limit]

    os.makedirs(RUNS_DIR, exist_ok=True)
    safe_model = re.sub(r"[^A-Za-z0-9_.-]+", "_", args.model)
    out_path = args.out or os.path.join(RUNS_DIR, f"pi_{args.mode}_{safe_model}.jsonl")

    print(f"Isolated Pi Agent Dir: {PI_AGENT_DIR}", flush=True)
    print(f"Running {len(cases)} blinded cases | mode={args.mode} | model={args.model} | workers={args.workers} -> {out_path}", flush=True)

    results_by_id = {}

    def worker(c):
        try:
            return run_pi_case(args.model, args.mode, c, args.thinking, args.timeout)
        except Exception as e:
            return {"case_id": c["case_id"], "mode": args.mode, "model": args.model, "error": str(e)}

    done_n = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {ex.submit(worker, c): c for c in cases}
        for fut in concurrent.futures.as_completed(futs):
            rec = fut.result()
            results_by_id[rec["case_id"]] = rec
            done_n += 1
            if "error" in rec:
                print(f"[{done_n:02d}/{len(cases):02d}] {rec['case_id']:<10s} -> ERROR: {rec['error']}", flush=True)
            else:
                pred = rec["prediction"]
                print(
                    f"[{done_n:02d}/{len(cases):02d}] {rec['case_id']:<10s} -> "
                    f"{str(pred.get('predicted_cell_type', 'PARSE_ERR')):<30s} "
                    f"(abstain={pred.get('abstain')}, tools={rec['n_tool_calls']}, {rec['elapsed_sec']}s)",
                    flush=True,
                )

    with open(out_path, "w", encoding="utf-8") as fout:
        for c in cases:
            fout.write(json.dumps(results_by_id[c["case_id"]], ensure_ascii=False) + "\n")

    print("DONE. Score results with: Rscript D:\\探索\\scripts\\12_score_benchmark.R", flush=True)


if __name__ == "__main__":
    main()
