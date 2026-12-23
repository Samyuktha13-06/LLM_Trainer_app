#!/usr/bin/env python3
"""Benchmark tool/function calling of small GGUF models with llama-cpp-python.

For every (model, mode, test case) it records whether the model:
  * decided correctly to call a tool or not,
  * picked the right tool(s),
  * extracted the right arguments,
  * produced arguments that pass the JSON schema,
  * and (with --e2e) used the tool result in its final answer.

Modes (the llama-cpp-python "chat_format" used):
  native                   -> the chat template stored in the GGUF file (Jinja).
                              Tools are passed to the template; the model writes
                              the call as text, which this script parses
                              (<tool_call>{...}</tool_call>, [TOOL_CALLS], raw JSON,
                              pythonic [f(a=1)] ...).
  chatml-function-calling  -> llama-cpp-python's built-in, grammar-constrained
                              handler. Model-agnostic, but always uses ChatML.
  any other chat_format name accepted by llama-cpp-python can also be given.

Examples:
  python run_experiments.py --models models/qwen2.5-1.5b-instruct-q4_k_m.gguf
  python run_experiments.py --models a.gguf b.gguf --modes native chatml-function-calling --e2e
  python run_experiments.py --models "Qwen/Qwen2.5-0.5B-Instruct-GGUF:*q4_k_m.gguf"

Outputs go to results/<run_id>/ : per_case.csv, summary.csv, summary_by_category.csv,
summary.md, raw_responses.jsonl, run_config.json
"""

import argparse
import ast
import csv
import datetime
import importlib.util
import json
import os
import pathlib
import platform
import re
import statistics
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_KD = HERE.parent / "python-scripts-for-ai-agents" / "llm-tool-calling"

DEFAULT_SYSTEM = ("You are a helpful assistant with access to tools. Call a tool only when it is "
                  "needed to answer. If no tool fits the request, reply in plain text without calling any tool.")

LOOSE_STRING_FIELDS = {"query", "subject", "body"}   # containment match instead of equality
TOOL_MARKERS = ("<tool_call>", "[TOOL_CALLS]", "<|python_tag|>", "<|tool_call|>", "functools", '"arguments"', '"parameters"')


# ----------------------------------------------------------------------------
# Loading helpers
# ----------------------------------------------------------------------------

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def quant_from_name(name):
    m = re.search(r"(IQ\d_[A-Z]+|Q\d_K_[SML]|Q\d_K|Q\d_\d|Q\d|F16|BF16|F32)", name.upper())
    return m.group(1) if m else "?"


# ----------------------------------------------------------------------------
# Parsing tool calls out of a response
# ----------------------------------------------------------------------------

def strip_thinking(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def _to_call(obj, known):
    """Turn one JSON object into a call dict, or None if it is not a tool call."""
    if not isinstance(obj, dict):
        return None
    if isinstance(obj.get("function"), dict):          # OpenAI style {"function": {...}}
        obj = obj["function"]
    name = obj.get("name") or obj.get("tool_name") or obj.get("tool")
    if not isinstance(name, str):
        return None
    has_args = any(k in obj for k in ("arguments", "parameters", "args", "input"))
    if not has_args and name not in known:
        return None
    raw = next((obj[k] for k in ("arguments", "parameters", "args", "input") if k in obj), {})
    err = None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError as exc:
            raw, err = {}, f"arguments not valid JSON: {exc.msg}"
    if err is None and not isinstance(raw, dict):
        raw, err = {}, "arguments must be a JSON object"
    return {"name": name, "arguments": raw, "parse_error": err}


def _json_values(text):
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        if text[i] in "{[":
            try:
                val, end = dec.raw_decode(text, i)
                out.append(val)
                i = end
                continue
            except ValueError:
                pass
        i += 1
    return out


def _pythonic_calls(text, known):
    """Parse calls written like [get_weather(city="Delhi"), calculate(expression="2+2")]."""
    calls = []
    for name in known:
        for m in re.finditer(rf"\b{re.escape(name)}\s*\(", text):
            depth, j = 0, m.end() - 1
            while j < len(text):
                depth += text[j] == "("
                depth -= text[j] == ")"
                if depth == 0:
                    break
                j += 1
            try:
                node = ast.parse(text[m.start():j + 1], mode="eval").body
                args = {kw.arg: ast.literal_eval(kw.value) for kw in node.keywords}
                calls.append((m.start(), {"name": name, "arguments": args, "parse_error": None}))
            except Exception:
                continue
    return [c for _, c in sorted(calls, key=lambda x: x[0])]


def parse_text_calls(text, known):
    """Return (calls, looked_like_call) from free text produced by the model."""
    text = strip_thinking(text)
    calls = []
    for val in _json_values(text):
        items = val if isinstance(val, list) else [val]
        for item in items:
            c = _to_call(item, known)
            if c:
                calls.append(c)
    if not calls:
        calls = _pythonic_calls(text, known)
    looked = any(mk in text for mk in TOOL_MARKERS)
    return calls, looked


def extract_calls(message, known):
    """Structured tool_calls (chatml-function-calling etc.) first, then parse the text."""
    calls = []
    for tc in message.get("tool_calls") or []:
        c = _to_call(tc, known) or {"name": str(tc), "arguments": {}, "parse_error": "unrecognised tool_call"}
        calls.append(c)
    if not calls and message.get("function_call"):
        c = _to_call(message["function_call"], known)
        if c:
            calls.append(c)
    if calls:
        return calls, True, "structured"
    calls, looked = parse_text_calls(message.get("content") or "", known)
    return calls, looked, "text" if calls else "none"


# ----------------------------------------------------------------------------
# Validation, execution and scoring
# ----------------------------------------------------------------------------

class Validator:
    """Uses the KDnuggets tool_call_dispatcher.py if available, else jsonschema."""

    def __init__(self, tools_spec, tools_module, kd_dir):
        self.schemas = {t["function"]["name"]: t["function"]["parameters"] for t in tools_spec}
        self.module = tools_module
        self.kd = None
        disp = pathlib.Path(kd_dir) / "tool_call_dispatcher.py" if kd_dir else None
        if disp and disp.exists():
            self.kd = load_module(disp, "tool_call_dispatcher")
            self.backend = "kdnuggets tool_call_dispatcher.py"
        else:
            import jsonschema  # noqa: F401
            self.backend = "jsonschema"

    def check(self, call):
        """Return (schema_ok_strict, exec_ok, output_text, notes)."""
        name = call["name"]
        if call["parse_error"]:
            return False, False, call["parse_error"], ""
        if name not in self.schemas:
            return False, False, f"unknown tool '{name}'", ""
        schema = self.schemas[name]
        if self.kd:
            errors, notes = [], []
            self.kd.validate(call["arguments"], schema, "$", errors, notes, False)
            strict_ok = not errors
            out = self.kd.dispatch({"id": "c", **call}, self.schemas, self.module, allow_coerce=True)
            return strict_ok, out["ok"], out["output"], "; ".join(out["notes"])
        import jsonschema
        strict = dict(schema, additionalProperties=False)
        try:
            jsonschema.validate(call["arguments"], strict)
            strict_ok = True
        except jsonschema.ValidationError:
            strict_ok = False
        try:
            result = getattr(self.module, name)(**call["arguments"])
            return strict_ok, True, json.dumps(result, default=str), ""
        except Exception as exc:
            return strict_ok, False, f"{type(exc).__name__}: {exc}", ""


def _norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().strip("'\"").rstrip(".").casefold()


def value_match(field, expected, got, tools_module):
    if field == "expression":
        try:
            return abs(float(tools_module.calculate(str(got))) - float(tools_module.calculate(str(expected)))) < 1e-9
        except Exception:
            return False
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        try:
            return abs(float(got) - float(expected)) < 1e-6
        except (TypeError, ValueError):
            return False
    e, g = _norm(expected), _norm(got)
    if field in LOOSE_STRING_FIELDS:
        return e in g or g in e
    return e == g


def args_match(expected_args, got_args, tools_module):
    return all(k in got_args and value_match(k, v, got_args[k], tools_module) for k, v in expected_args.items())


def score_case(case, calls, tools_module):
    exp = case["expected"]
    exp_tool, called = bool(exp), bool(calls)
    names_ok = sorted(c["name"] for c in calls) == sorted(e["name"] for e in exp)
    args_ok = False
    if names_ok and exp:
        pool = list(calls)
        args_ok = True
        for e in exp:
            hit = next((c for c in pool if c["name"] == e["name"] and args_match(e["arguments"], c["arguments"], tools_module)), None)
            if hit is None:
                args_ok = False
                break
            pool.remove(hit)
    decision_ok = exp_tool == called
    full_ok = decision_ok and (names_ok and args_ok if exp_tool else True)
    return {"expects_tool": exp_tool, "called_tool": called, "decision_ok": decision_ok,
            "tool_names_ok": names_ok if exp_tool else "", "args_ok": args_ok if exp_tool else "",
            "full_match": full_ok}


# ----------------------------------------------------------------------------
# Running
# ----------------------------------------------------------------------------

def open_model(spec, chat_format, a):
    from llama_cpp import Llama
    kw = dict(n_ctx=a.n_ctx, n_threads=a.threads, n_gpu_layers=a.gpu_layers, seed=a.seed,
              verbose=False, chat_format=None if chat_format == "native" else chat_format)
    t0 = time.perf_counter()
    if pathlib.Path(spec).exists():
        llm = Llama(model_path=spec, **kw)
        path = pathlib.Path(spec)
    else:                                   # "repo_id:filename_glob" -> download from Hugging Face
        repo, _, fname = spec.partition(":")
        llm = Llama.from_pretrained(repo_id=repo, filename=fname or "*Q4_K_M.gguf", **kw)
        path = pathlib.Path(llm.model_path)
    load_s = time.perf_counter() - t0
    md = llm.metadata or {}
    tmpl = md.get("tokenizer.chat_template", "")
    info = {"model_file": path.name, "model_name": md.get("general.name", path.stem),
            "architecture": md.get("general.architecture", "?"), "size_label": md.get("general.size_label", "?"),
            "quant": quant_from_name(path.name), "file_size_mb": round(path.stat().st_size / 2**20, 1),
            "has_chat_template": bool(tmpl), "template_supports_tools": "tools" in tmpl,
            "chat_format_used": llm.chat_format, "load_s": round(load_s, 2)}
    return llm, info


def chat(llm, messages, tools, a):
    t0 = time.perf_counter()
    resp = llm.create_chat_completion(messages=messages, tools=tools, tool_choice=a.tool_choice,
                                      temperature=a.temperature, max_tokens=a.max_tokens, seed=a.seed)
    dt = time.perf_counter() - t0
    return resp, dt


def run_case(llm, case, tools, known, validator, tools_module, a):
    messages = [{"role": "system", "content": a.system_prompt}, {"role": "user", "content": case["prompt"]}]
    row = {"case_id": case["id"], "category": case["category"], "prompt": case["prompt"]}
    try:
        resp, dt = chat(llm, messages, tools, a)
    except Exception as exc:
        row.update(error=f"{type(exc).__name__}: {exc}", decision_ok=False, full_match=False)
        return row, {"error": row["error"]}
    msg = resp["choices"][0]["message"]
    usage = resp.get("usage", {})
    calls, looked, source = extract_calls(msg, known)
    row.update(score_case(case, calls, tools_module))
    checks = [validator.check(c) for c in calls]
    row.update({
        "n_calls": len(calls), "call_source": source,
        "predicted_calls": json.dumps([{"name": c["name"], "arguments": c["arguments"]} for c in calls]),
        "unparsed_call_text": looked and not calls,
        "hallucinated_tool": any(c["name"] not in known for c in calls),
        "schema_valid": all(ch[0] for ch in checks) if calls else "",
        "executed_ok": all(ch[1] for ch in checks) if calls else "",
        "coercion_notes": " | ".join(ch[3] for ch in checks if ch[3]),
        "latency_s": round(dt, 3), "prompt_tokens": usage.get("prompt_tokens", ""),
        "completion_tokens": usage.get("completion_tokens", ""),
        "gen_tok_per_s": round(usage.get("completion_tokens", 0) / dt, 2) if dt else "",
        "finish_reason": resp["choices"][0].get("finish_reason"),
        "raw_content": (msg.get("content") or "")[:500],
    })
    raw = {"case_id": case["id"], "response": resp}

    if a.e2e and calls and all(ch[1] for ch in checks):
        tool_calls = [{"id": f"call_{i}", "type": "function",
                       "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                      for i, c in enumerate(calls)]
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})
        for tc, ch in zip(tool_calls, checks):
            messages.append({"role": "tool", "tool_call_id": tc["id"], "name": tc["function"]["name"], "content": ch[2]})
        try:
            resp2, dt2 = chat(llm, messages, tools, a)
            final = strip_thinking(resp2["choices"][0]["message"].get("content") or "")
            nums = set(re.findall(r"\d+(?:\.\d+)?", " ".join(ch[2] for ch in checks)))
            row.update(e2e_answer=final[:300], e2e_latency_s=round(dt2, 3),
                       e2e_grounded=bool(nums) and any(n in final for n in nums))
            raw["e2e_response"] = resp2
        except Exception as exc:
            row.update(e2e_answer=f"ERROR {type(exc).__name__}: {exc}", e2e_grounded=False)
    return row, raw


def pct(values):
    vals = [v for v in values if v != "" and v is not None]
    return round(100 * sum(bool(v) for v in vals) / len(vals), 1) if vals else ""


def summarise(rows, info, mode):
    tool_rows = [r for r in rows if r.get("expects_tool")]
    none_rows = [r for r in rows if r.get("expects_tool") is False]
    par_rows = [r for r in rows if r["category"] == "parallel"]
    lat = [r["latency_s"] for r in rows if r.get("latency_s") not in ("", None)]
    tps = [r["gen_tok_per_s"] for r in rows if r.get("gen_tok_per_s") not in ("", None)]
    s = {"model": info["model_name"], "file": info["model_file"], "params": info["size_label"],
         "quant": info["quant"], "size_mb": info["file_size_mb"], "mode": mode,
         "n_cases": len(rows),
         "decision_acc_%": pct(r.get("decision_ok") for r in rows),
         "tool_name_acc_%": pct(r.get("tool_names_ok") for r in tool_rows),
         "arg_acc_%": pct(r.get("args_ok") for r in tool_rows),
         "full_match_%": pct(r.get("full_match") for r in rows),
         "schema_valid_%": pct(r.get("schema_valid") for r in rows),
         "no_tool_acc_%": pct(r.get("decision_ok") for r in none_rows),
         "parallel_acc_%": pct(r.get("full_match") for r in par_rows),
         "hallucinated_tool_cases": sum(bool(r.get("hallucinated_tool")) for r in rows),
         "unparsed_call_cases": sum(bool(r.get("unparsed_call_text")) for r in rows),
         "errors": sum(bool(r.get("error")) for r in rows),
         "mean_latency_s": round(statistics.mean(lat), 2) if lat else "",
         "gen_tok_per_s": round(statistics.mean(tps), 1) if tps else "",
         "load_s": info["load_s"]}
    if any("e2e_grounded" in r for r in rows):
        s["e2e_grounded_%"] = pct(r.get("e2e_grounded") for r in rows if "e2e_grounded" in r)
    return s


def write_csv(path, rows):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def md_table(rows, cols):
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def environment(a):
    import llama_cpp
    env = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
           "os": platform.platform(), "cpu": platform.processor() or platform.machine(),
           "cpu_count": os.cpu_count(), "python": platform.python_version(),
           "llama_cpp_python": llama_cpp.__version__}
    try:
        env["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        pass
    return env


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", required=True, help="GGUF paths or 'hf_repo:filename_glob'")
    ap.add_argument("--modes", nargs="+", default=["native", "chatml-function-calling"])
    ap.add_argument("--cases", default=str(HERE / "test_cases.json"))
    ap.add_argument("--tools-spec", default=str(HERE / "tools_openai.json"))
    ap.add_argument("--tools-module", default=str(HERE / "tools.py"))
    ap.add_argument("--kd-dir", default=str(DEFAULT_KD), help="KDnuggets scripts folder ('' to skip)")
    ap.add_argument("--system-prompt", default=DEFAULT_SYSTEM)
    ap.add_argument("--tool-choice", default="auto")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n-ctx", type=int, default=4096)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--gpu-layers", type=int, default=0)
    ap.add_argument("--e2e", action="store_true", help="run the tool and ask the model for a final answer")
    ap.add_argument("--only", nargs="*", help="run only these case ids")
    ap.add_argument("--out", default=str(HERE / "results"))
    a = ap.parse_args()

    tools = json.loads(pathlib.Path(a.tools_spec).read_text(encoding="utf-8"))
    known = {t["function"]["name"] for t in tools}
    cases = json.loads(pathlib.Path(a.cases).read_text(encoding="utf-8"))
    if a.only:
        cases = [c for c in cases if c["id"] in a.only]
    tools_module = load_module(a.tools_module, "lab_tools")
    validator = Validator(tools, tools_module, a.kd_dir)

    run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = pathlib.Path(a.out) / run_id
    out.mkdir(parents=True, exist_ok=True)
    env = environment(a)
    config = {"env": env, "args": vars(a), "validator": validator.backend, "models": []}

    all_rows, summaries = [], []
    raw_f = open(out / "raw_responses.jsonl", "w", encoding="utf-8")
    for spec in a.models:
        for mode in a.modes:
            print(f"\n== {spec} | mode={mode}")
            try:
                llm, info = open_model(spec, mode, a)
            except Exception as exc:
                print(f"   could not load: {type(exc).__name__}: {exc}")
                continue
            config["models"].append({**info, "mode": mode})
            rows = []
            for case in cases:
                row, raw = run_case(llm, case, tools, known, validator, tools_module, a)
                row = {"model": info["model_name"], "quant": info["quant"], "mode": mode, **row}
                rows.append(row)
                raw_f.write(json.dumps({"model": info["model_file"], "mode": mode, **raw}, default=str) + "\n")
                print(f"   {case['id']:4} {'OK ' if row.get('full_match') else 'XX '} "
                      f"{row.get('predicted_calls', row.get('error', ''))[:90]}")
            s = summarise(rows, info, mode)
            summaries.append(s)
            all_rows += rows
            print("   summary:", {k: s[k] for k in ("decision_acc_%", "tool_name_acc_%", "arg_acc_%", "full_match_%", "mean_latency_s")})
            del llm
    raw_f.close()

    if not all_rows:
        sys.exit("nothing was run")
    write_csv(out / "per_case.csv", all_rows)
    write_csv(out / "summary.csv", summaries)
    cats = sorted({r["category"] for r in all_rows})
    by_cat = []
    for s in summaries:
        rs = [r for r in all_rows if r["model"] == s["model"] and r["quant"] == s["quant"] and r["mode"] == s["mode"]]
        by_cat.append({"model": s["model"], "quant": s["quant"], "mode": s["mode"],
                       **{c: pct(r.get("full_match") for r in rs if r["category"] == c) for c in cats}})
    write_csv(out / "summary_by_category.csv", by_cat)
    (out / "run_config.json").write_text(json.dumps(config, indent=2, default=str), encoding="utf-8")

    cols = ["model", "params", "quant", "size_mb", "mode", "decision_acc_%", "tool_name_acc_%", "arg_acc_%",
            "full_match_%", "schema_valid_%", "no_tool_acc_%", "parallel_acc_%", "hallucinated_tool_cases",
            "mean_latency_s", "gen_tok_per_s"] + (["e2e_grounded_%"] if "e2e_grounded_%" in summaries[0] else [])
    env_rows = [{"item": k, "value": v} for k, v in env.items()] + [
        {"item": k, "value": getattr(a, k)} for k in ("temperature", "seed", "max_tokens", "n_ctx", "threads", "gpu_layers", "tool_choice")
    ] + [{"item": "validator", "value": validator.backend}, {"item": "n_cases", "value": len(cases)}]
    md = (f"# Tool-calling results ({run_id})\n\n## Setup\n\n{md_table(env_rows, ['item', 'value'])}\n\n"
          f"## Summary\n\n{md_table(summaries, cols)}\n\n## Full-match % by category\n\n"
          f"{md_table(by_cat, ['model', 'quant', 'mode'] + cats)}\n")
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(f"\nResults written to {out}")


if __name__ == "__main__":
    main()
