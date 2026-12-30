#!/usr/bin/env python3
"""Rebuild per_prompt.csv, summary.md and run_config.json for a run that has only traces.jsonl
(for example when the connection to a remote server failed while closing).

    python recover_run.py results\\20261230_141523_mospi

The scores are recomputed from the saved traces with the same rules as run_mcp_experiments.py.
Model details and the machine description are copied from another run of the same model file;
the context window is taken from --n-ctx (default 16384, the value run_all_mcp.ps1 uses for MoSPI).
"""

import argparse
import csv
import json
import pathlib
import statistics

from run_mcp_experiments import HERE, md_table, pct, score


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="results/<run> folder that has traces.jsonl")
    ap.add_argument("--n-ctx", type=int, default=16384)
    ap.add_argument("--no-think", action="store_true", default=None,
                    help="set if the run used --no-think (default: guessed from the model name)")
    a = ap.parse_args()
    run = pathlib.Path(a.run)
    server = run.name.split("_", 2)[2]
    names = server.split("-")
    prompts_file = HERE / "prompts" / ("mospi.json" if server.startswith("mospi") else f"{server}.json")
    prompts = {p["id"]: p for p in json.loads(prompts_file.read_text(encoding="utf-8"))}
    traces = [json.loads(l) for l in (run / "traces.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if not traces:
        raise SystemExit("traces.jsonl is empty")

    # model details and machine from another run of the same model file
    others = [json.loads(p.read_text(encoding="utf-8")) for p in run.parent.glob("*/run_config.json")
              if p.parent != run]
    info_by_file, env, base_args = {}, None, None
    for c in others:
        for m in c["models"]:
            info_by_file.setdefault((m["model_file"], m["mode"]), m)
        env = env or c["env"]
        base_args = base_args or c["args"]
    if env is None:
        raise SystemExit("no other run with run_config.json found next to this one")

    rows, models = [], []
    for t in traces:
        key = (t["model"], t["mode"])
        info = info_by_file.get(key) or {"model_name": pathlib.Path(t["model"]).stem, "model_file": t["model"],
                                         "size_label": "?", "file_size_mb": "", "mode": t["mode"], "load_s": ""}
        if info not in models:
            models.append(info)
        p = prompts[t["id"]]
        rows.append({"model": info["model_name"], "model_file": t["model"], "mode": t["mode"], "id": t["id"],
                     "category": p.get("category", ""), "question": p["question"],
                     "expected_tools": " > ".join(p.get("expected_tools", [])) or "(none)",
                     **score(p, t, names), "final_answer": t["final_answer"][:600],
                     "model_turns": t["model_turns"], "max_prompt_tokens": t["max_prompt_tokens"],
                     "completion_tokens": t["completion_tokens"], "total_s": t["total_s"], "error": t["error"]})

    no_think = a.no_think if a.no_think is not None else any("qwen3" in m["model_file"].lower() for m in models)
    args = dict(base_args, server=server, prompts=str(prompts_file), n_ctx=a.n_ctx, no_think=no_think,
                models=sorted({m["model_file"] for m in models}), modes=sorted({m["mode"] for m in models}))
    tools_from = next((c for c in others if c["server"] == names), None)
    config = {"env": env, "args": args, "server": names,
              "tools": tools_from["tools"] if tools_from else [],
              "tools_json_chars": tools_from["tools_json_chars"] if tools_from else 0,
              "models": models, "recovered_from_traces": True}

    summaries = []
    for m in models:
        mr = [r for r in rows if r["model_file"] == m["model_file"] and r["mode"] == m["mode"]]
        tool_rows = [r for r in mr if r["expected_tools"] != "(none)"]
        none_rows = [r for r in mr if r["expected_tools"] == "(none)"]
        summaries.append({"model": m["model_name"], "quant_file": m["model_file"], "mode": m["mode"], "n": len(mr),
                          "success_%": pct(r["success"] for r in mr),
                          "expected_tools_in_order_%": pct(r["expected_order_ok"] for r in tool_rows),
                          "last_tool_ok_%": pct(r["last_expected_ok"] for r in tool_rows),
                          "no_tool_correct_%": pct(r["expected_order_ok"] for r in none_rows),
                          "answer_check_%": pct(r["answer_ok"] for r in mr),
                          "answered_%": pct(r["answered"] for r in mr),
                          "mean_tool_calls": round(statistics.mean(r["n_tool_calls"] for r in mr), 2),
                          "failed_calls": sum(r["failed_calls"] for r in mr),
                          "context_full": sum(r["stop_reason"] == "context_full" for r in mr),
                          "repeated_call": sum(r["stop_reason"] == "repeated_call" for r in mr),
                          "max_prompt_tokens": max(r["max_prompt_tokens"] for r in mr),
                          "mean_s_per_question": round(statistics.mean(r["total_s"] for r in mr), 1)})

    with open(run / "per_prompt.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (run / "run_config.json").write_text(json.dumps(config, indent=2, default=str), encoding="utf-8")
    qcols = ["model", "mode", "id", "question", "expected_tools", "tools_called", "success", "answer_ok",
             "stop_reason", "total_s", "final_answer"]
    (run / "summary.md").write_text(f"# MCP experiment {run.name} (recovered from traces.jsonl)\n\n## Summary\n\n"
                                    f"{md_table(summaries, list(summaries[0]))}\n\n## Questions\n\n"
                                    f"{md_table(rows, qcols)}\n", encoding="utf-8")
    for s in summaries:
        print(f"{s['model']} | {s['mode']}: success {s['success_%']}%, {s['n']} questions")
    print(f"rebuilt per_prompt.csv, run_config.json and summary.md in {run}")


if __name__ == "__main__":
    main()
