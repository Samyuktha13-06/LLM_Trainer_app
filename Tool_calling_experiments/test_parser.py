#!/usr/bin/env python3
"""Offline checks for the tool-call parser and scorer (no model needed).

    python test_parser.py
"""

import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rx", HERE / "run_experiments.py")
rx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rx)
tools_mod = rx.load_module(HERE / "tools.py", "lab_tools")
KNOWN = {t["function"]["name"] for t in json.loads((HERE / "tools_openai.json").read_text())}

SAMPLES = {
    # Qwen2.5 / Qwen3 / Hermes style
    "qwen": ('<tool_call>\n{"name": "get_weather", "arguments": {"city": "Delhi"}}\n</tool_call>\n'
             '<tool_call>\n{"name": "get_weather", "arguments": {"city": "Mumbai"}}\n</tool_call>', 2),
    # Qwen3 with a thinking block
    "qwen3_think": ('<think>The user wants weather {"name": "x"}</think>\n<tool_call>\n'
                    '{"name": "get_weather", "arguments": {"city": "Kolkata"}}\n</tool_call>', 1),
    # Llama 3.x JSON style (uses "parameters")
    "llama_json": ('{"name": "convert_currency", "parameters": {"amount": 250, "from_currency": "USD", "to_currency": "INR"}}', 1),
    # Llama 3.2 pythonic style
    "llama_pythonic": ('[get_weather(city="Delhi"), calculate(expression="45 * 3")]', 2),
    # Mistral style
    "mistral": ('[TOOL_CALLS][{"name": "search_papers", "arguments": {"query": "diffusion", "year_from": 2021}}]', 1),
    # Phi-4-mini style (special tokens usually stripped, a JSON list remains)
    "phi4": ('[{"name": "calculate", "arguments": {"expression": "2 ** 10"}}]', 1),
    # Arguments as a JSON string (OpenAI style)
    "string_args": ('{"name": "get_weather", "arguments": "{\\"city\\": \\"London\\"}"}', 1),
    # Plain answer, no call
    "plain": ("Hello! I am an AI assistant. A transformer is a neural network built on attention.", 0),
    # Broken JSON: should be flagged as an unparsed call attempt
    "broken": ('<tool_call>\n{"name": "get_weather", "arguments": {"city": "Delhi"\n</tool_call>', 0),
}


def main():
    failures = 0
    for label, (text, n_expected) in SAMPLES.items():
        calls, looked = rx.parse_text_calls(text, KNOWN)
        ok = len(calls) == n_expected
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {label:15} calls={len(calls)} looked_like_call={looked} "
              f"{[(c['name'], c['arguments']) for c in calls]}")

    case = {"id": "P02", "category": "parallel", "expected": [
        {"name": "convert_currency", "arguments": {"amount": 100, "from_currency": "USD", "to_currency": "INR"}},
        {"name": "calculate", "arguments": {"expression": "45 * 3"}}]}
    pred = [{"name": "calculate", "arguments": {"expression": "45*3"}, "parse_error": None},
            {"name": "convert_currency", "arguments": {"amount": "100", "from_currency": "usd", "to_currency": "INR"}, "parse_error": None}]
    s = rx.score_case(case, pred, tools_mod)
    ok = s["full_match"] is True
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} scoring (order-free, expression by value, '100' == 100): {s}")

    none_case = {"id": "N04", "category": "no_tool", "expected": []}
    s = rx.score_case(none_case, [{"name": "book_train", "arguments": {}, "parse_error": None}], tools_mod)
    ok = s["decision_ok"] is False
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} scoring (call made when none expected): {s}")
    print("\nall passed" if not failures else f"\n{failures} FAILED")


if __name__ == "__main__":
    main()
