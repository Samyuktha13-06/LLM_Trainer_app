"""Parse tool calls out of a llama-cpp-python chat response.

Handles structured tool_calls (chatml-function-calling) and calls written as text in the
formats of different model families: <tool_call>{...}</tool_call> (Qwen, Hermes),
raw JSON with "arguments"/"parameters" (Llama, xLAM, Phi), [TOOL_CALLS][...] (Mistral)
and pythonic [f(a=1)] (Llama 3.2). Same parser as tool-function-calling-experiments.
"""

import ast
import json
import re

TOOL_MARKERS = ("<tool_call>", "[TOOL_CALLS]", "<|python_tag|>", "<|tool_call|>", "functools", '"arguments"', '"parameters"')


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


