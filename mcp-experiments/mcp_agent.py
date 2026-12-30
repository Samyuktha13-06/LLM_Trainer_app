#!/usr/bin/env python3
"""An MCP client whose "brain" is a small GGUF model run with llama-cpp-python.

Flow for one question:
  1. Connect to one or more MCP servers (FastMCP client) and list their tools.
  2. Convert the MCP tool definitions to the OpenAI "tools" format llama-cpp-python accepts.
  3. Ask the model. If it writes a tool call, run that call on the MCP server,
     send the result back, and ask again. Repeat until the model answers in text
     or --max-steps is reached.

Servers are defined in servers.json. Examples:
  python mcp_agent.py --server lab --list-tools
  python mcp_agent.py --server lab --model models/qwen2.5-1.5b-instruct-q4_k_m.gguf --ask "Weather in Kolkata?"
  python mcp_agent.py --server mospi --model models/qwen2.5-1.5b-instruct-q4_k_m.gguf --n-ctx 16384 \
      --ask "What is the latest unemployment rate in India according to PLFS?"
  python mcp_agent.py --server lab,time --model ... --ask "What time is it in Tokyo?"   # several servers
"""

import argparse
import asyncio
import json
import pathlib
import sys
import time

from toolcall_parser import extract_calls, strip_thinking

HERE = pathlib.Path(__file__).resolve().parent

DEFAULT_SYSTEM = ("You are a helpful assistant with access to tools. Call a tool only when it is needed to answer. "
                  "You may call tools several times, one step after another, using the results of earlier calls. "
                  "When you have enough information, answer the user's question in plain text.")


# ----------------------------------------------------------------------------
# Servers and tools
# ----------------------------------------------------------------------------

def load_servers(path=HERE / "servers.json"):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["mcpServers"]


def mcp_config(names, servers):
    """FastMCP client config for the named servers. 'python' runs the current interpreter."""
    cfg = {}
    for name in names:
        if name not in servers:
            sys.exit(f"unknown server '{name}'. Defined in servers.json: {', '.join(servers)}")
        s = dict(servers[name])
        s.pop("comment", None)
        if s.get("command") == "python":
            s["command"] = sys.executable
        if "args" in s:
            s["args"] = [str(HERE / x) if x.endswith(".py") and not pathlib.Path(x).is_absolute() else x
                         for x in s["args"]]
        cfg[name] = s
    return {"mcpServers": cfg}


def to_openai_tools(mcp_tools, max_desc_chars=None):
    """MCP tool list -> llama-cpp-python 'tools' list. Optionally shorten long descriptions."""
    out = []
    for t in mcp_tools:
        desc = (t.description or "").strip()
        if max_desc_chars and len(desc) > max_desc_chars:
            desc = desc[:max_desc_chars].rsplit(" ", 1)[0] + " ..."
        schema = dict(t.input_schema or {"type": "object", "properties": {}})
        schema.setdefault("properties", {})
        out.append({"type": "function", "function": {"name": t.name, "description": desc, "parameters": schema}})
    return out


def result_text(result):
    """Text of an MCP CallToolResult."""
    parts = []
    for item in result.content or []:
        parts.append(getattr(item, "text", None) or json.dumps(getattr(item, "model_dump", lambda: str(item))(), default=str))
    if not parts and result.structured_content is not None:
        parts.append(json.dumps(result.structured_content, default=str))
    return "\n".join(parts)


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------

def load_model(spec, mode, a):
    from llama_cpp import Llama
    kw = dict(n_ctx=a.n_ctx, n_threads=a.threads, n_gpu_layers=a.gpu_layers, seed=a.seed, verbose=False,
              chat_format=None if mode in ("native", "router") else mode)
    t0 = time.perf_counter()
    if pathlib.Path(spec).exists():
        llm = Llama(model_path=spec, **kw)
    else:                                            # "hf_repo:filename" -> download from Hugging Face
        repo, _, fname = spec.partition(":")
        if ":" not in spec or "\\" in spec or len(repo) == 1 or "/" not in repo:
            raise SystemExit(f"model file not found: {spec}\n(give the full path of an existing .gguf file, "
                             "or 'owner/repo:filename' to download from Hugging Face)")
        llm = Llama.from_pretrained(repo_id=repo, filename=fname or "*Q4_K_M.gguf", **kw)
    path = pathlib.Path(llm.model_path)
    md = llm.metadata or {}
    info = {"model_name": md.get("general.name", path.stem), "model_file": path.name,
            "size_label": md.get("general.size_label", "?"), "file_size_mb": round(path.stat().st_size / 2**20, 1),
            "mode": mode, "load_s": round(time.perf_counter() - t0, 2)}
    return llm, info


# ----------------------------------------------------------------------------
# Agent loop
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# Router mode (the approach of the sample client): constrained JSON routing + a synthesis pass
# ----------------------------------------------------------------------------

def router_schema(tools):
    """oneOf JSON schema: {"name": <tool>, "arguments": <that tool's input schema>} or {"name": "no_tool"}.

    Built automatically from the MCP tool definitions. Nested "$defs" are moved to the root so
    "$ref" links still resolve when llama-cpp-python turns the schema into a grammar.
    """
    defs, options = {}, []
    for t in tools:
        params = json.loads(json.dumps(t["function"]["parameters"]))
        defs.update(params.pop("$defs", {}))
        params.pop("title", None)
        params.setdefault("type", "object")
        params.setdefault("additionalProperties", False)
        options.append({"type": "object", "properties": {"name": {"type": "string", "enum": [t["function"]["name"]]},
                                                         "arguments": params},
                        "required": ["name", "arguments"], "additionalProperties": False})
    options.append({"type": "object", "properties": {"name": {"type": "string", "enum": ["no_tool"]},
                                                     "arguments": {"type": "object", "additionalProperties": False}},
                    "required": ["name", "arguments"], "additionalProperties": False})
    schema = {"oneOf": options}
    if defs:
        schema["$defs"] = defs
    return schema


def tool_catalog(tools):
    return "\n".join(f"- {t['function']['name']}: {' '.join(t['function']['description'].split())}" for t in tools)


async def run_router(llm, client, tools, question, a, system_prompt=None):
    """Each step: the model must output JSON choosing one tool (or no_tool), constrained by a grammar.
    Tool results are collected as reference facts; a final unconstrained pass writes the answer."""
    import datetime
    known = {t["function"]["name"] for t in tools}
    schema = router_schema(tools)
    today = datetime.date.today().isoformat()
    catalog = tool_catalog(tools)
    trace = {"question": question, "steps": [], "final_answer": "", "stop_reason": "",
             "model_turns": 0, "max_prompt_tokens": 0, "completion_tokens": 0, "error": ""}
    t_start = time.perf_counter()

    def ask(msgs, constrained):
        kw = {"response_format": {"type": "json_object", "schema": schema}} if constrained else {}
        resp = llm.create_chat_completion(messages=msgs, temperature=a.temperature, max_tokens=a.max_tokens,
                                          seed=a.seed, **kw)
        u = resp.get("usage", {})
        trace["model_turns"] += 1
        trace["max_prompt_tokens"] = max(trace["max_prompt_tokens"], u.get("prompt_tokens", 0))
        trace["completion_tokens"] += u.get("completion_tokens", 0)
        return resp["choices"][0]["message"].get("content") or ""

    facts, made = [], set()
    try:
        for step in range(a.max_steps):
            done = "\n\n".join(f"Step {i + 1}: {f}" for i, f in enumerate(facts)) or "(none yet)"
            router_msgs = [
                {"role": "system", "content": (
                    f"You are a tool router. Today's date is {today}. Decide whether one of the available tools "
                    "must be called next to answer the user's question, and respond ONLY with a JSON object "
                    "matching the schema.\n\nAvailable tools:\n" + catalog + "\n"
                    "- no_tool: choose this when the question needs no tool (greetings, explanations, timeless "
                    "knowledge, or requests no tool can do), or when the results so far already answer it.\n\n"
                    "Tools may be called several times, one after another, using earlier results."
                    + (" /no_think" if a.no_think else ""))},
                {"role": "user", "content": f"Question: {question}\n\nTool results so far:\n{done}"},
            ]
            raw = strip_thinking(ask(router_msgs, constrained=True))
            try:
                choice = json.loads(raw)
            except json.JSONDecodeError:
                trace["stop_reason"] = "router_invalid_json"
                trace["error"] = raw[:200]
                break
            name, args = choice.get("name"), choice.get("arguments") or {}
            if name == "no_tool" or name not in known:
                break
            sig = (name, json.dumps(args, sort_keys=True))
            if sig in made:                      # same call again: the result is already known
                trace["stop_reason"] = "repeated_call"
                trace["repeated"] = {"tool": name, "arguments": args}
                break
            made.add(sig)
            t0 = time.perf_counter()
            try:
                r = await client.call_tool(name, args, raise_on_error=False)
                ok, out = not r.is_error, result_text(r)
            except Exception as exc:
                ok, out = False, f"Error: {type(exc).__name__}: {exc}"
            if len(out) > a.max_result_chars:
                out = out[:a.max_result_chars] + f"\n... [truncated, {len(out)} characters in total]"
            trace["steps"].append({"turn": step + 1, "tool": name, "arguments": args, "ok": ok,
                                   "latency_s": round(time.perf_counter() - t0, 2), "result": out[:3000]})
            facts.append(f"{name}({json.dumps(args, ensure_ascii=False)}) returned:\n{out}")
        else:
            trace["stop_reason"] = "max_steps"

        if trace["stop_reason"] != "router_invalid_json":
            system = (system_prompt or f"You are a helpful assistant. Today's date is {today}. Answer the user's "
                      "question directly using the reference facts when they are given. If the facts or your "
                      "abilities cannot answer it, say so.") + (" /no_think" if a.no_think else "")
            user = question + ("\n\n[Reference facts]:\n" + "\n\n".join(facts) if facts else "")
            trace["final_answer"] = strip_thinking(ask([{"role": "system", "content": system},
                                                        {"role": "user", "content": user}], constrained=False))
            if not trace["stop_reason"]:
                trace["stop_reason"] = "answer" if trace["final_answer"] else "empty_answer"
    except ValueError as exc:
        trace["stop_reason"] = "context_full" if ("context" in str(exc).lower() or "tokens" in str(exc).lower()) else "error"
        trace["error"] = str(exc)[:300]
    except Exception as exc:
        trace["stop_reason"] = "error"
        trace["error"] = f"{type(exc).__name__}: {exc}"[:300]
    trace["total_s"] = round(time.perf_counter() - t_start, 2)
    return trace


async def run_agent(llm, client, tools, question, a, mode="native", system_prompt=None):
    """Answer one question, calling MCP tools as the model requests. Returns a trace dict."""
    if mode == "router":
        return await run_router(llm, client, tools, question, a, system_prompt)
    known = {t["function"]["name"] for t in tools}
    system = (system_prompt or DEFAULT_SYSTEM) + (" /no_think" if a.no_think else "")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    trace = {"question": question, "steps": [], "final_answer": "", "stop_reason": "",
             "model_turns": 0, "max_prompt_tokens": 0, "completion_tokens": 0, "error": ""}
    t_start = time.perf_counter()
    made = set()

    def ask(msgs, use_tools=True):
        resp = llm.create_chat_completion(messages=msgs, tools=tools if use_tools else None,
                                          tool_choice="auto" if use_tools else None,
                                          temperature=a.temperature, max_tokens=a.max_tokens, seed=a.seed)
        u = resp.get("usage", {})
        trace["model_turns"] += 1
        trace["max_prompt_tokens"] = max(trace["max_prompt_tokens"], u.get("prompt_tokens", 0))
        trace["completion_tokens"] += u.get("completion_tokens", 0)
        return resp["choices"][0]["message"]

    try:
        for turn in range(a.max_steps):
            msg = ask(messages)
            calls, looked, _ = extract_calls(msg, known)
            if not calls:
                trace["final_answer"] = strip_thinking(msg.get("content") or "")
                trace["stop_reason"] = "answer" if trace["final_answer"] else "empty_answer"
                if looked:
                    trace["stop_reason"] = "unparsed_call"
                break

            sigs = [(c["name"], json.dumps(c["arguments"], sort_keys=True)) for c in calls]
            if all(sg in made for sg in sigs):   # nothing new: the model repeats earlier calls
                trace["stop_reason"] = "repeated_call"
                trace["repeated"] = {"tool": calls[0]["name"], "arguments": calls[0]["arguments"]}
                msg = ask(messages + [{"role": "user", "content": "You already have the results of these calls. "
                                                                  "Answer my question with the information you have."}],
                          use_tools=False)
                trace["final_answer"] = strip_thinking(msg.get("content") or "")
                break
            made.update(sigs)
            tool_calls = [{"id": f"call_{turn}_{i}", "type": "function",
                           "function": {"name": c["name"],
                                        "arguments": c["arguments"] if mode == "native" else json.dumps(c["arguments"])}}
                          for i, c in enumerate(calls)]
            messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})
            results = []
            for c, tc in zip(calls, tool_calls):
                t0 = time.perf_counter()
                if c["parse_error"]:
                    ok, out = False, f"Error: {c['parse_error']}"
                elif c["name"] not in known:
                    ok, out = False, f"Error: there is no tool named '{c['name']}'. Available: {', '.join(sorted(known))}"
                else:
                    try:
                        r = await client.call_tool(c["name"], c["arguments"], raise_on_error=False)
                        ok, out = not r.is_error, result_text(r)
                    except Exception as exc:                       # transport problems, timeouts
                        ok, out = False, f"Error: {type(exc).__name__}: {exc}"
                if len(out) > a.max_result_chars:
                    out = out[:a.max_result_chars] + f"\n... [truncated, {len(out)} characters in total]"
                trace["steps"].append({"turn": turn + 1, "tool": c["name"], "arguments": c["arguments"], "ok": ok,
                                       "latency_s": round(time.perf_counter() - t0, 2), "result": out[:3000]})
                results.append((tc, c["name"], out))
            if mode == "native":
                for tc, name, out in results:
                    messages.append({"role": "tool", "tool_call_id": tc["id"], "name": name, "content": out})
            else:
                # llama-cpp-python's chatml-function-calling template drops role "tool" messages
                joined = "\n\n".join(f"{name} returned:\n{out}" for _, name, out in results)
                messages.append({"role": "user", "content": f"Function results:\n{joined}\n\n"
                                 "Call another function if you still need data; otherwise answer my question."})
        else:
            msg = ask(messages + [{"role": "user", "content": "Stop calling tools and answer my question "
                                                              "with the information you have."}], use_tools=False)
            trace["final_answer"] = strip_thinking(msg.get("content") or "")
            trace["stop_reason"] = "max_steps"
    except ValueError as exc:
        if "context" in str(exc).lower() or "tokens" in str(exc).lower():
            trace["stop_reason"] = "context_full"
        else:
            trace["stop_reason"] = "error"
        trace["error"] = str(exc)[:300]
    except Exception as exc:
        trace["stop_reason"] = "error"
        trace["error"] = f"{type(exc).__name__}: {exc}"[:300]
    trace["total_s"] = round(time.perf_counter() - t_start, 2)
    return trace


def print_trace(trace):
    print(f"\nQ: {trace['question']}")
    for s in trace["steps"]:
        print(f"  [{s['turn']}] {s['tool']}({json.dumps(s['arguments'], ensure_ascii=False)[:150]})"
              f" -> {'ok' if s['ok'] else 'ERROR'} {s['result'][:150]!r}")
    print(f"A: {trace['final_answer'][:800]}")
    print(f"   stop={trace['stop_reason']} turns={trace['model_turns']} tool_calls={len(trace['steps'])} "
          f"max_prompt_tokens={trace['max_prompt_tokens']} time={trace['total_s']}s {trace['error']}")


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def common_args(ap):
    ap.add_argument("--server", required=True, help="server name(s) from servers.json, comma-separated")
    ap.add_argument("--servers-file", default=str(HERE / "servers.json"))
    ap.add_argument("--n-ctx", type=int, default=8192)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--gpu-layers", type=int, default=0)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-tokens", type=int, default=512, help="max generated tokens per model turn")
    ap.add_argument("--max-steps", type=int, default=6, help="max model turns that may call tools")
    ap.add_argument("--max-result-chars", type=int, default=4000, help="tool results longer than this are cut")
    ap.add_argument("--max-desc-chars", type=int, default=None, help="shorten tool descriptions to this length")
    ap.add_argument("--no-think", action="store_true", help="append /no_think (Qwen3) to the system prompt")
    ap.add_argument("--system-prompt", default=None)


async def amain(a):
    from fastmcp import Client
    names = [n.strip() for n in a.server.split(",") if n.strip()]
    async with Client(mcp_config(names, load_servers(a.servers_file))) as client:
        mcp_tools = await client.list_tools()
        tools = to_openai_tools(mcp_tools, a.max_desc_chars)
        if a.list_tools or not a.ask:
            print(f"{len(tools)} tools, {len(json.dumps(tools))} characters of tool definitions:")
            for t in tools:
                f = t["function"]
                print(f"  {f['name']}({', '.join(f['parameters'].get('properties', {}))})  "
                      f"- {f['description'].splitlines()[0][:90] if f['description'] else ''}")
            return
        if not a.model:
            sys.exit("--model is needed to ask a question")
        llm, info = load_model(a.model, a.mode, a)
        print(f"model: {info['model_file']} ({info['mode']}), {len(tools)} tools")
        trace = await run_agent(llm, client, tools, a.ask, a, a.mode, a.system_prompt)
        print_trace(trace)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common_args(ap)
    ap.add_argument("--model", help="GGUF path or 'hf_repo:filename'")
    ap.add_argument("--mode", default="native",
                    help="native (GGUF template, tool-call loop), router (constrained JSON routing, as in the "
                         "sample client) or chatml-function-calling")
    ap.add_argument("--ask", help="question to answer")
    ap.add_argument("--list-tools", action="store_true", help="only list the server's tools")
    asyncio.run(amain(ap.parse_args()))


if __name__ == "__main__":
    main()
