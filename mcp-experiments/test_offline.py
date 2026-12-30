#!/usr/bin/env python3
"""Offline test of the MCP client loop (no GGUF model needed).

A scripted stand-in for the model writes tool calls in Qwen's <tool_call> format.
The calls go to the real lab_tools_server.py over MCP (stdio), so this checks
connecting, tool listing, multi-step calling, error handling and parsing.

    python test_offline.py          # should end with "all passed"
"""

import asyncio
import json
import types

from fastmcp import Client

from mcp_agent import load_servers, mcp_config, run_agent, to_openai_tools


def call(name, **args):
    return f'<tool_call>\n{json.dumps({"name": name, "arguments": args})}\n</tool_call>'


SCRIPTS = {
    # question -> what the "model" writes on each turn
    "chain": [call("convert_currency", amount=1200, from_currency="EUR", to_currency="GBP"),
              call("calculate", expression="1020.56 / 4"),
              "1200 euros is 1020.56 pounds; divided by 4 that is 255.14."],
    "parallel": [call("get_weather", city="Delhi") + "\n" + call("get_weather", city="Mumbai"),
                 "Delhi is 24 °C and hazy; Mumbai is 30 °C and sunny."],
    "error": [call("calculate", expression="2^10"), call("calculate", expression="2 ** 10"), "2 to the power 10 is 1024."],
    "unknown": [call("book_train", origin="Kolkata"), "Sorry, I cannot book train tickets."],
    "none": ["Hello! I am an assistant that can use tools."],
    # router mode: constrained JSON choices, then a free-text answer
    "router_chain": ['{"name": "convert_currency", "arguments": {"amount": 1200, "from_currency": "EUR", "to_currency": "GBP"}}',
                     '{"name": "calculate", "arguments": {"expression": "1020.56 / 4"}}',
                     '{"name": "no_tool", "arguments": {}}',
                     "That is 255.14 pounds."],
    "router_none": ['{"name": "no_tool", "arguments": {}}', "Hello!"],
    "router_repeat": ['{"name": "calculate", "arguments": {"expression": "1032 / 4"}}'] * 3 + ["It is 258."],
    "native_repeat": [call("calculate", expression="1032 / 4")] * 3 + ["It is 258."],
}


class ScriptedModel:
    def __init__(self):
        self.script, self.turn, self.seen = [], 0, []

    def start(self, key):
        self.script, self.turn, self.seen = SCRIPTS[key], 0, []

    def create_chat_completion(self, messages, tools=None, **kw):
        self.seen.append(messages[-1])
        self.formats = getattr(self, "formats", []) + [kw.get("response_format")]
        text = self.script[min(self.turn, len(self.script) - 1)]
        self.turn += 1
        return {"choices": [{"message": {"role": "assistant", "content": text}}],
                "usage": {"prompt_tokens": 100 * self.turn, "completion_tokens": 20}}


async def main():
    a = types.SimpleNamespace(no_think=False, temperature=0, max_tokens=256, seed=1,
                              max_steps=6, max_result_chars=4000)
    model = ScriptedModel()
    failures = 0
    async with Client(mcp_config(["lab"], load_servers())) as client:
        tools = to_openai_tools(await client.list_tools())
        assert {t["function"]["name"] for t in tools} == {"get_weather", "calculate", "convert_currency",
                                                          "search_papers", "send_email"}

        checks = {
            "chain": lambda t: [s["tool"] for s in t["steps"]] == ["convert_currency", "calculate"]
            and all(s["ok"] for s in t["steps"]) and "255.14" in t["steps"][1]["result"],
            "parallel": lambda t: len(t["steps"]) == 2 and '"temperature":24' in t["steps"][0]["result"].replace(" ", ""),
            "error": lambda t: [s["ok"] for s in t["steps"]] == [False, True] and "1024" in t["steps"][1]["result"],
            "unknown": lambda t: t["steps"][0]["ok"] is False and "no tool named" in t["steps"][0]["result"],
            "none": lambda t: not t["steps"] and t["stop_reason"] == "answer",
        }
        for key, check in checks.items():
            model.start(key)
            trace = await run_agent(model, client, tools, f"test {key}", a)
            ok = check(trace) and trace["stop_reason"] == "answer"
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} {key:9} calls={[s['tool'] for s in trace['steps']]} "
                  f"answer={trace['final_answer'][:50]!r}")
        for key, n_calls in (("router_chain", 2), ("router_none", 0)):
            model.start(key)
            model.formats = []
            trace = await run_agent(model, client, tools, f"test {key}", a, mode="router")
            ok = (len(trace["steps"]) == n_calls and all(s["ok"] for s in trace["steps"])
                  and trace["stop_reason"] == "answer" and model.formats[-1] is None
                  and all(f and f["type"] == "json_object" for f in model.formats[:-1]))
            if key == "router_chain":
                ok = ok and "255.14" in trace["steps"][1]["result"] and "1020.56" in model.seen[-1]["content"]
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} {key:12} calls={[s['tool'] for s in trace['steps']]} "
                  f"answer={trace['final_answer'][:40]!r}")
        for key, mode in (("router_repeat", "router"), ("native_repeat", "native")):
            model.start(key)
            trace = await run_agent(model, client, tools, f"test {key}", a, mode=mode)
            ok = len(trace["steps"]) == 1 and trace["stop_reason"] == "repeated_call" and trace["final_answer"]
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} {key:12} calls={[s['tool'] for s in trace['steps']]} "
                  f"stop={trace['stop_reason']}")
        # the tool result must reach the model as a role "tool" message
        model.start("chain")
        await run_agent(model, client, tools, "test chain", a)
        ok = model.seen[1]["role"] == "tool" and "1020.56" in model.seen[1]["content"]
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} tool results are sent back to the model")
    print("\nall passed" if not failures else f"\n{failures} FAILED")


if __name__ == "__main__":
    asyncio.run(main())
