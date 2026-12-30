#!/usr/bin/env python3
"""Run a set of questions against an MCP server with one or more GGUF models and score the results.

Examples:
  python run_mcp_experiments.py --server lab   --prompts prompts/lab.json   --models models/qwen2.5-1.5b-instruct-q4_k_m.gguf
  python run_mcp_experiments.py --server time  --prompts prompts/time.json  --models models/*.gguf
  python run_mcp_experiments.py --server mospi --prompts prompts/mospi.json --models models/qwen2.5-1.5b-instruct-q4_k_m.gguf --n-ctx 16384

Each prompt in the JSON file has:
  id, category, question,
  expected_tools   tools that must be called, in this order (others may be called in between); [] = no tool
  answer_contains  optional: words or numbers the final answer must contain

Outputs in results/<run_id>_<server>/:
  summary.md          setup + summary table + one row per question
  per_prompt.csv      one row per model x mode x question
  traces.jsonl        every tool call with arguments and (truncated) results, and the final answer
  run_config.json     machine, versions, settings, server tools
"""

import argparse
import asyncio
import csv
import datetime
import json
import os
import pathlib
import platform
import re
import statistics
from collections import Counter

from mcp_agent import common_args, load_model, load_servers, mcp_config, run_agent, to_openai_tools

HERE = pathlib.Path(__file__).resolve().parent
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def base_name(tool, servers):
    """With several servers FastMCP prefixes tool names ('time_get_current_time'); strip the prefix."""
    for s in servers:
        if tool.startswith(s + "_"):
            return tool[len(s) + 1:]
    return tool


def is_subsequence(expected, called):
    it = iter(called)
    return all(any(c == e for c in it) for e in expected)


def contains(answer, token):
    token = str(token)
    if NUM.fullmatch(token.replace(",", "")):
        nums = [float(n) for n in NUM.findall(answer.replace(",", ""))]
        return any(abs(n - float(token.replace(",", ""))) < 1e-6 for n in nums)
    return token.casefold() in answer.casefold()


def score(prompt, trace, servers):
    called = [base_name(s["tool"], servers) for s in trace["steps"]]
    expected = prompt.get("expected_tools", [])
    answered = trace["stop_reason"] in ("answer", "max_steps", "repeated_call") and bool(trace["final_answer"].strip())
    row = {
        "tools_called": " > ".join(called) or "(none)",
        "n_tool_calls": len(called),
        "failed_calls": sum(not s["ok"] for s in trace["steps"]),
        "answered": answered,
        "stop_reason": trace["stop_reason"],
    }
    if expected:
        need = Counter(expected)
        row["used_expected_tools"] = all(Counter(called)[k] >= v for k, v in need.items())
        row["expected_order_ok"] = is_subsequence(expected, called)
        last = expected[-1]
        row["last_expected_ok"] = any(base_name(s["tool"], servers) == last and s["ok"] for s in trace["steps"])
    else:
        row["used_expected_tools"] = not called
        row["expected_order_ok"] = not called
        row["last_expected_ok"] = ""
    checks = prompt.get("answer_contains") or []
    row["answer_ok"] = all(contains(trace["final_answer"], t) for t in checks) if checks else ""
    row["success"] = bool(row["expected_order_ok"] and answered and (row["answer_ok"] is not False)
                          and (row["last_expected_ok"] is not False))
    return row


def pct(vals):
    vals = [v for v in vals if v != ""]
    return round(100 * sum(bool(v) for v in vals) / len(vals), 1) if vals else ""


def md_table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/").replace("\n", " ") for c in cols) + " |")
    return "\n".join(out)


def environment():
    env = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "os": platform.platform(),
           "cpu": platform.processor() or platform.machine(), "cpu_count": os.cpu_count(),
           "python": platform.python_version()}
    try:
        env["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        try:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("tp", "ap", "tpf", "apf", "tv", "av", "aev")]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                env["ram_gb"] = round(m.tp / 2**30, 1)
        except Exception:
            pass
    import importlib.metadata as md
    for pkg in ("llama-cpp-python", "fastmcp", "mcp"):
        try:
            env[pkg] = md.version(pkg)
        except md.PackageNotFoundError:
            env[pkg] = "not installed"
    return env


async def amain(a):
    from fastmcp import Client
    names = [n.strip() for n in a.server.split(",") if n.strip()]
    prompts = json.loads(pathlib.Path(a.prompts).read_text(encoding="utf-8"))
    if a.only:
        prompts = [p for p in prompts if p["id"] in a.only]
    run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + "-".join(names)
    out = pathlib.Path(a.out) / run_id
    out.mkdir(parents=True, exist_ok=True)

    rows, summaries, config = [], [], {}
    try:
        async with Client(mcp_config(names, load_servers(a.servers_file))) as client:
            mcp_tools = await client.list_tools()
            tools = to_openai_tools(mcp_tools, a.max_desc_chars)
            print(f"server(s) {', '.join(names)}: {len(tools)} tools, {len(json.dumps(tools))} characters of definitions")
            config = {"env": environment(), "args": vars(a), "server": names,
                      "tools": [{"name": t["function"]["name"], "description_chars": len(t["function"]["description"])}
                                for t in tools],
                      "tools_json_chars": len(json.dumps(tools)), "models": []}
            trace_f = open(out / "traces.jsonl", "w", encoding="utf-8")
            try:
                for spec in a.models:
                    for mode in a.modes:
                        print(f"\n== {spec} | {mode}")
                        try:
                            llm, info = load_model(spec, mode, a)
                        except Exception as exc:
                            print(f"   could not load: {type(exc).__name__}: {exc}")
                            continue
                        config["models"].append(info)
                        mrows = []
                        for p in prompts:
                            trace = await run_agent(llm, client, tools, p["question"], a, mode, a.system_prompt)
                            r = {"model": info["model_name"], "model_file": info["model_file"], "mode": mode, "id": p["id"], "category": p.get("category", ""),
                                 "question": p["question"], "expected_tools": " > ".join(p.get("expected_tools", [])) or "(none)",
                                 **score(p, trace, names), "final_answer": trace["final_answer"][:600],
                                 "model_turns": trace["model_turns"], "max_prompt_tokens": trace["max_prompt_tokens"],
                                 "completion_tokens": trace["completion_tokens"], "total_s": trace["total_s"],
                                 "error": trace["error"]}
                            mrows.append(r)
                            rows.append(r)
                            trace_f.write(json.dumps({"model": info["model_file"], "mode": mode, "id": p["id"], **trace},
                                                     ensure_ascii=False, default=str) + "\n")
                            trace_f.flush()
                            print(f"   {p['id']:4} {'OK ' if r['success'] else 'XX '} {r['tools_called'][:70]:70} "
                                  f"{r['stop_reason']:12} {r['total_s']}s")
                        tool_rows = [r for r in mrows if r["expected_tools"] != "(none)"]
                        none_rows = [r for r in mrows if r["expected_tools"] == "(none)"]
                        summaries.append({
                            "model": info["model_name"], "quant_file": info["model_file"], "mode": mode, "n": len(mrows),
                            "success_%": pct(r["success"] for r in mrows),
                            "expected_tools_in_order_%": pct(r["expected_order_ok"] for r in tool_rows),
                            "last_tool_ok_%": pct(r["last_expected_ok"] for r in tool_rows),
                            "no_tool_correct_%": pct(r["expected_order_ok"] for r in none_rows),
                            "answer_check_%": pct(r["answer_ok"] for r in mrows),
                            "answered_%": pct(r["answered"] for r in mrows),
                            "mean_tool_calls": round(statistics.mean(r["n_tool_calls"] for r in mrows), 2),
                            "failed_calls": sum(r["failed_calls"] for r in mrows),
                            "context_full": sum(r["stop_reason"] == "context_full" for r in mrows),
                            "repeated_call": sum(r["stop_reason"] == "repeated_call" for r in mrows),
                            "max_prompt_tokens": max(r["max_prompt_tokens"] for r in mrows),
                            "mean_s_per_question": round(statistics.mean(r["total_s"] for r in mrows), 1),
                        })
                        print("   summary:", {k: summaries[-1][k] for k in ("success_%", "expected_tools_in_order_%", "mean_s_per_question")})
                        del llm
            finally:
                trace_f.close()
    except Exception as exc:
        if not rows:
            raise
        print(f"\nWarning: the connection to the server ended with an error ({type(exc).__name__}: {exc}).\n"
              "The results collected so far are saved below.")

    if not rows:
        raise SystemExit("nothing was run")
    with open(out / "per_prompt.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "run_config.json").write_text(json.dumps(config, indent=2, default=str), encoding="utf-8")
    env_rows = [{"item": k, "value": v} for k, v in config["env"].items()] + [
        {"item": k, "value": getattr(a, k)} for k in ("server", "n_ctx", "threads", "temperature", "seed", "max_tokens",
                                                      "max_steps", "max_result_chars", "max_desc_chars", "no_think")
    ] + [{"item": "tools", "value": f"{len(config['tools'])} ({config['tools_json_chars']} characters of definitions)"}]
    scols = list(summaries[0])
    qcols = ["model", "mode", "id", "question", "expected_tools", "tools_called", "success", "answer_ok",
             "stop_reason", "total_s", "final_answer"]
    md = (f"# MCP experiment {run_id}\n\n## Setup\n\n{md_table(env_rows, ['item', 'value'])}\n\n"
          f"## Summary\n\n{md_table(summaries, scols)}\n\n## Questions\n\n{md_table(rows, qcols)}\n")
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(f"\nResults written to {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common_args(ap)
    ap.add_argument("--models", nargs="+", required=True, help="GGUF paths or 'hf_repo:filename'")
    ap.add_argument("--modes", nargs="+", default=["native", "router"],
                    help="native, router and/or chatml-function-calling")
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--only", nargs="*", help="run only these prompt ids")
    ap.add_argument("--out", default=str(HERE / "results"))
    asyncio.run(amain(ap.parse_args()))


if __name__ == "__main__":
    main()
