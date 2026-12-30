#!/usr/bin/env python3
"""Build a Word report from the MCP experiment results.

    pip install python-docx
    python make_mcp_report.py                         # all runs in results/ (latest run wins per server+model+mode)
    python make_mcp_report.py results/<run1> results/<run2> -o mcp_report.docx

The report has: setup, servers tested, approaches compared, models, a summary per server,
a question-by-question table for every server, model and mode (tools called, result,
final answer, automatic observation), overall observations and limitations.
The observation sentences are generated from the data: read and edit them before submitting.
"""

import argparse
import csv
import json
import pathlib
import re
import statistics
from collections import Counter

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = pathlib.Path(__file__).resolve().parent

PART = {"lab": "(i) Own server, FastMCP 4", "time": "(ii) Downloaded, run locally",
        "fetch": "(ii) Downloaded, run locally", "mospi_local": "(ii) Downloaded, run locally",
        "mospi": "(iii) Remote, hosted on the internet"}
ABOUT = {"lab": "servers/lab_tools_server.py: the 5 tools of the tool-calling experiments, 1 resource, 1 prompt",
         "time": "Official MCP reference server mcp-server-time (current time, time-zone conversion)",
         "fetch": "Official MCP reference server mcp-server-fetch (downloads a web page as text)",
         "mospi_local": "MoSPI's open-source esankhyiki-mcp, run on this laptop (fetches data from api.mospi.gov.in)",
         "mospi": "MoSPI's hosted server https://mcp.mospi.gov.in/ (official statistics of India)"}
MODES = {"native": "The model's own chat template (stored in the GGUF file) receives the tool list; the model writes "
                   "tool calls as text, the client parses them, runs them on the MCP server and returns the results "
                   "as tool messages, in a loop until the model answers.",
         "router": "As in the sample client: at each step the model must output JSON choosing one tool (or no_tool), "
                   "constrained by a grammar built automatically from the MCP tool schemas. Tool results are "
                   "collected and a final unconstrained pass writes the answer from them.",
         "chatml-function-calling": "llama-cpp-python's grammar-constrained handler with a fixed ChatML prompt."}
ORDER = ["lab", "time", "fetch", "mospi_local", "mospi"]


def truthy(v):
    return str(v).strip().lower() == "true"


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------

def load(dirs):
    """Return {(server, model, mode): entry}, keeping the latest run for each."""
    latest = {}
    for d in sorted(dirs, key=lambda p: p.name):
        cfg = json.loads((d / "run_config.json").read_text(encoding="utf-8"))
        server = ",".join(cfg["server"])
        with open(d / "per_prompt.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        traces = {}
        tf = d / "traces.jsonl"
        if tf.exists():
            for line in tf.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    t = json.loads(line)
                    traces[(t["model"], t["mode"], t["id"])] = t
        prompts = {}
        pp = pathlib.Path(cfg["args"]["prompts"])
        if not pp.exists():
            pp = HERE / "prompts" / pp.name
        if pp.exists():
            prompts = {p["id"]: p for p in json.loads(pp.read_text(encoding="utf-8"))}
        for m in cfg["models"]:
            key = (server, m["model_name"], m["mode"])
            mrows = [r for r in rows if r["model"] == m["model_name"] and r["mode"] == m["mode"]]
            if not mrows:
                continue
            latest[key] = {"run": d.name, "cfg": cfg, "model": m, "rows": mrows, "prompts": prompts,
                           "traces": {r["id"]: traces.get((m["model_file"], m["mode"], r["id"]), {}) for r in mrows}}
    return latest


# ----------------------------------------------------------------------------
# Text for one question
# ----------------------------------------------------------------------------

def short(v, n=60):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[:n - 1] + "\u2026"


def calls_text(trace, row):
    steps = trace.get("steps") or []
    if not steps:
        return "(no tool called)"
    parts = []
    for s in steps:
        args = ", ".join(f"{k}={short(v, 28)}" for k, v in (s.get("arguments") or {}).items())
        mark = "\u2713" if s.get("ok") else "\u2717 error"
        parts.append(f"{s['tool']}({args}) {mark}")
    return "\n".join(parts)


def observe(row, prompt, trace):
    """Return (ok, short label, observation)."""
    stop = row.get("stop_reason", "")
    expected = (prompt or {}).get("expected_tools", [])
    called = [s for s in row.get("tools_called", "").split(" > ") if s and s != "(none)"]
    conn_err = [st for st in (trace.get("steps") or []) if not st.get("ok") and any(
        k in st.get("result", "") for k in ("ConnectError", "Connection closed", "ConnectTimeout", "ReadTimeout",
                                           "All connection attempts failed"))]
    if conn_err:
        return False, "Server unreachable", (f"{len(conn_err)} call(s) failed because the server could not be reached "
                                             "(connection error); this question does not measure the model and "
                                             "should be rerun.")
    if stop == "context_full":
        return False, "Context full", "The conversation outgrew the context window (n_ctx) before an answer."
    if stop == "error":
        return False, "Run error", f"Run failed: {row.get('error', '')[:120]}"
    if stop == "router_invalid_json":
        return False, "Invalid JSON", "The router output could not be read as JSON."
    extra = ""
    if int(row.get("failed_calls") or 0):
        extra += f" {row['failed_calls']} tool call(s) returned an error."
    if stop == "max_steps":
        extra += " It reached the step limit and was asked to answer."
    if stop == "repeated_call":
        extra += " It repeated an identical call, so the loop was stopped and it was asked to answer."
    if not expected:
        if called:
            return False, "Unneeded call", f"Called {', '.join(called)} although no tool was needed." + extra
        return True, "Correct", "Answered without calling a tool, as expected." + extra
    if not called:
        return False, "No tool called", "Did not call any tool; answered from its own knowledge." + extra
    if not truthy(row.get("expected_order_ok")):
        need, have = Counter(expected), Counter(called)
        missing = [k for k in need if have[k] < need[k]]
        if missing:
            return False, "Missing call", f"Did not call {', '.join(missing)} (expected {' > '.join(expected)})." + extra
        return False, "Wrong order", f"Called the expected tools in the wrong order (expected {' > '.join(expected)})." + extra
    if row.get("last_expected_ok") not in ("", None) and not truthy(row["last_expected_ok"]):
        last = next((s for s in reversed(trace.get("steps") or []) if s["tool"].endswith(expected[-1])), {})
        return False, "Last call failed", f"The {expected[-1]} call returned an error: {short(last.get('result', ''), 110)}" + extra
    if not truthy(row.get("answered")):
        return False, "No answer", f"Gave no final answer (stopped: {stop})." + extra
    if row.get("answer_ok") not in ("", None) and not truthy(row["answer_ok"]):
        want = ", ".join(str(x) for x in (prompt or {}).get("answer_contains", []))
        return False, "Wrong answer", f"Called the right tools, but the answer does not contain {want}." + extra
    checked = " and the answer contains the expected value" if row.get("answer_ok") not in ("", None) else ""
    return True, "Correct", f"Called {' > '.join(expected)} in order{checked}." + extra


# ----------------------------------------------------------------------------
# Word helpers
# ----------------------------------------------------------------------------

def shade(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def table(doc, header, rows, widths, font=8.5, result_col=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    t._tbl.tblPr.append(lay)
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(font)
        shade(c, "D9E2F3")
    hdr = t.rows[0]._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    hdr.append(el)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            lines = str(v).split("\n")
            p = cells[i].paragraphs[0]
            for j, line in enumerate(lines):
                r = p.add_run(line)
                r.font.size = Pt(font)
                if result_col is not None and i == result_col:
                    good = str(v).startswith("\u2713")
                    r.bold = True
                    r.font.color.rgb = RGBColor(0x1E, 0x7B, 0x34) if good else RGBColor(0xB0, 0x24, 0x18)
                if j < len(lines) - 1:
                    r.add_break()
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
        for row in t.rows:
            row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def para(doc, text, size=10.5, italic=False, bold=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.italic = italic
    r.bold = bold
    return p


def pct(vals):
    vals = [v for v in vals if v not in ("", None)]
    return f"{100 * sum(truthy(v) for v in vals) / len(vals):.0f}% ({sum(truthy(v) for v in vals)}/{len(vals)})" if vals else "\u2013"


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------

def build(latest, out_path):
    servers = sorted({k[0] for k in latest}, key=lambda s: (ORDER.index(s) if s in ORDER else 99, s))
    cfgs = [e["cfg"] for e in latest.values()]
    env, args = cfgs[-1]["env"], cfgs[-1]["args"]

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Arial"
    st.font.size = Pt(10.5)
    for s in ("Heading 1", "Heading 2", "Heading 3", "Title"):
        doc.styles[s].font.name = "Arial"
        doc.styles[s].font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2))

    doc.add_heading("MCP experiments with small GGUF models in llama-cpp-python", level=0)
    para(doc, "llama-cpp-python as the model inside an MCP client: (i) own server built with FastMCP 4, "
              "(ii) downloaded servers run locally, (iii) MoSPI's remote server.", size=10, italic=True)

    # 1. Setup
    doc.add_heading("1. Setup", level=1)
    vers = f"Python {env.get('python')}, llama-cpp-python {env.get('llama-cpp-python')}, FastMCP {env.get('fastmcp')}, MCP SDK {env.get('mcp')}"
    rows = [("Machine", f"{env.get('os')}, {env.get('cpu')}, {env.get('cpu_count')} logical CPUs, RAM {env.get('ram_gb', '(add)')} GB"),
            ("Software", vers),
            ("Decoding", f"temperature {args['temperature']}, seed {args['seed']}, max_tokens {args['max_tokens']} per turn"),
            ("Context window (n_ctx)", ", ".join(sorted({f"{','.join(c['server'])}: {c['args']['n_ctx']}" for c in cfgs}))),
            ("Threads / GPU layers", f"{args['threads'] or 'library default'} / {args['gpu_layers']}"),
            ("Loop limits", f"max {args['max_steps']} tool-calling turns; tool results cut at {args['max_result_chars']} characters"),
            ("Runs", ", ".join(sorted({e['run'] for e in latest.values()})))]
    table(doc, ["Item", "Value"], rows, [4.2, 12.8], font=9)

    # 2. Servers
    doc.add_heading("2. MCP servers tested", level=1)
    srows = []
    for s in servers:
        c = next(e["cfg"] for k, e in latest.items() if k[0] == s)
        names = ", ".join(t["name"] for t in c["tools"])
        srows.append((PART.get(s, "\u2013"), s, ABOUT.get(s, ""), f"{len(c['tools'])}: {names}", f"{c['tools_json_chars']:,}"))
    table(doc, ["Part", "Server", "What it is", "Tools", "Tool definitions (chars)"], srows,
          [2.6, 2.0, 5.6, 4.6, 2.2], font=8)

    # 3. Approaches
    doc.add_heading("3. Approaches compared", level=1)
    modes = sorted({k[2] for k in latest})
    table(doc, ["Mode", "How tool calls are made"], [(m, MODES.get(m, "")) for m in modes], [3.2, 13.8], font=9)

    # 4. Models
    doc.add_heading("4. Models", level=1)
    seen, mrows = set(), []
    for (s, name, mode), e in latest.items():
        m = e["model"]
        if name in seen:
            continue
        seen.add(name)
        mrows.append((name, m.get("size_label", "?"), m.get("model_file", ""), m.get("file_size_mb", "")))
    table(doc, ["Model", "Params (GGUF)", "File", "Size (MiB)"], mrows, [4.2, 2.4, 8.0, 2.4], font=9)

    # 5. Summary
    doc.add_heading("5. Summary of results", level=1)
    para(doc, "Success = the expected tools were called in the expected order, the last one returned without error, "
              "an answer was given and, where the question has a known value, the answer contains it. For questions "
              "that need no tool, success = no tool called and an answer given.", size=9, italic=True)
    pivot_rows = []
    for (name, mode) in sorted({(k[1], k[2]) for k in latest}):
        row = [name, mode]
        for s in servers:
            e = latest.get((s, name, mode))
            row.append(pct(r["success"] for r in e["rows"]) if e else "\u2013")
        pivot_rows.append(row)
    w_left = 3.6 + 1.8
    w = (17 - w_left) / max(len(servers), 1)
    table(doc, ["Model", "Mode"] + servers, pivot_rows, [3.6, 1.8] + [w] * len(servers), font=8)

    for s in servers:
        doc.add_heading(f"Server: {s}", level=2)
        rows = []
        for (sv, name, mode), e in latest.items():
            if sv != s:
                continue
            rs = e["rows"]
            tool_rs = [r for r in rs if r["expected_tools"] != "(none)"]
            none_rs = [r for r in rs if r["expected_tools"] == "(none)"]
            rows.append((name, mode, pct(r["success"] for r in rs), pct(r["expected_order_ok"] for r in tool_rs),
                         pct(r["last_expected_ok"] for r in tool_rs), pct(r["expected_order_ok"] for r in none_rs),
                         pct(r["answer_ok"] for r in rs),
                         f"{statistics.mean(int(r['n_tool_calls']) for r in rs):.1f}",
                         str(sum(int(r["failed_calls"]) for r in rs)),
                         str(sum(r["stop_reason"] == "context_full" for r in rs)),
                         str(sum(r["stop_reason"] == "repeated_call" for r in rs)),
                         f"{statistics.mean(float(r['total_s']) for r in rs):.0f}"))
        rows.sort(key=lambda r: -float(r[2].split("%")[0]) if "%" in r[2] else 0)
        table(doc, ["Model", "Mode", "Success", "Expected tools in order", "Last tool OK", "No-tool correct",
                    "Answer check", "Calls / question", "Failed calls", "Context full", "Repeated call", "s / question"], rows,
              [2.4, 1.4, 1.6, 1.6, 1.4, 1.4, 1.4, 1.2, 1.1, 1.1, 1.2, 1.2], font=7.5)

    # 6. Question by question (landscape)
    land = doc.add_section()
    land.orientation = WD_ORIENT.LANDSCAPE
    land.page_width, land.page_height = Cm(29.7), Cm(21)
    doc.add_heading("6. Question-by-question results", level=1)
    para(doc, "\u2713 = success; \u2717 = not. Tools called lists every call with its arguments and whether it "
              "returned without error. Observations are generated from the results.", size=9, italic=True)
    for s in servers:
        doc.add_heading(f"Server: {s}", level=2)
        if s.startswith("mospi") or s == "time":
            para(doc, "These answers depend on live data, so they have no automatic value check: compare each "
                      "final answer with the data returned in traces.jsonl.", size=9, italic=True)
        for (sv, name, mode), e in latest.items():
            if sv != s:
                continue
            doc.add_heading(f"{name} \u2014 {mode}", level=3)
            rows = []
            for r in e["rows"]:
                ok, label, obs = observe(r, e["prompts"].get(r["id"]), e["traces"].get(r["id"], {}))
                ans = re.sub(r"\s+", " ", r.get("final_answer", "")).strip()
                rows.append((r["id"], r["question"], r["expected_tools"],
                             calls_text(e["traces"].get(r["id"], {}), r),
                             ("\u2713 " if ok else "\u2717 ") + label,
                             (ans[:260] + "\u2026") if len(ans) > 260 else (ans or "\u2013"),
                             obs + f" ({r['total_s']} s)"))
            table(doc, ["ID", "Question", "Expected tools", "Tools called", "Result", "Final answer", "Observation"],
                  rows, [1.0, 4.0, 3.0, 5.6, 2.2, 5.4, 4.5], font=7.5, result_col=4)

    # 7. Observations
    port = doc.add_section()
    port.orientation = WD_ORIENT.PORTRAIT
    port.page_width, port.page_height = Cm(21), Cm(29.7)
    doc.add_heading("7. Overall observations", level=1)
    para(doc, "Generated from the results; edit and add your own interpretation.", size=9, italic=True)
    for s in servers:
        ents = {k: e for k, e in latest.items() if k[0] == s}
        scored = sorted(((sum(truthy(r["success"]) for r in e["rows"]), len(e["rows"]), k) for k, e in ents.items()),
                        reverse=True)
        best = scored[0]
        line = (f"{s}: best was {best[2][1]} in {best[2][2]} mode ({best[0]}/{best[1]} questions successful).")
        by_mode = {}
        for (sv, name, mode), e in ents.items():
            by_mode.setdefault(mode, []).extend(truthy(r["success"]) for r in e["rows"])
        if len(by_mode) > 1:
            line += " By mode: " + ", ".join(f"{m} {100 * sum(v) / len(v):.0f}%" for m, v in sorted(by_mode.items())) + "."
        labels = Counter()
        for e in ents.values():
            for r in e["rows"]:
                ok, label, _ = observe(r, e["prompts"].get(r["id"]), e["traces"].get(r["id"], {}))
                if not ok:
                    labels[label] += 1
        if labels:
            line += " Most common failures: " + ", ".join(f"{l.lower()} ({n})" for l, n in labels.most_common(3)) + "."
        times = [float(r["total_s"]) for e in ents.values() for r in e["rows"]]
        line += f" Mean time per question: {statistics.mean(times):.0f} s."
        doc.add_paragraph(line, style="List Bullet")

    doc.add_heading("8. Limitations", level=1)
    for t in ["Small question sets (3\u201310 per server): one question changes a rate by 10\u201333 points.",
              "Greedy decoding (temperature 0), one run per model, CPU only.",
              "Answers from time, fetch and MoSPI use live data and were checked by reading them, not automatically.",
              "Tool results longer than the limit in the setup table were cut before being shown to the model."]:
        doc.add_paragraph(t, style="List Bullet")

    doc.save(out_path)
    print(f"wrote {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*", help="results/<run> folders (default: all in results/)")
    ap.add_argument("-o", "--out", default=str(HERE / "mcp_experiments_report.docx"))
    a = ap.parse_args()
    dirs = [pathlib.Path(d) for d in a.runs] or [p for p in (HERE / "results").iterdir() if (p / "per_prompt.csv").exists()]
    if not dirs:
        raise SystemExit("no result folders found in results/")
    build(load(dirs), a.out)


if __name__ == "__main__":
    main()
