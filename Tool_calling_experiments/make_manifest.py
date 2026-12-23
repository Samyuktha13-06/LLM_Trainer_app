#!/usr/bin/env python3
"""Step 1 of the pipeline: tools.py -> manifest.json -> tools_openai.json.

Uses three of the KDnuggets scripts (clone the repo next to this folder):
  git clone https://github.com/balapriyac/python-scripts-for-ai-agents.git

  schema_from_function.py : builds the neutral manifest from tools.py
  manifest_linter.py      : run separately on manifest.json (see README)
  manifest_exporter.py    : converts the manifest to the OpenAI "tools" format,
                            which is the format llama-cpp-python accepts.

Usage:
  python make_manifest.py [--kd-dir PATH_TO/llm-tool-calling]
"""

import argparse
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_KD = HERE.parent / "python-scripts-for-ai-agents" / "llm-tool-calling"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kd-dir", default=str(DEFAULT_KD), help="folder holding the KDnuggets scripts")
    ap.add_argument("--tools", default=str(HERE / "tools.py"))
    args = ap.parse_args()

    kd = pathlib.Path(args.kd_dir)
    if not (kd / "schema_from_function.py").exists():
        sys.exit(f"KDnuggets scripts not found in {kd}. Clone the repo or pass --kd-dir.")

    sff = load(kd / "schema_from_function.py", "schema_from_function")
    exp = load(kd / "manifest_exporter.py", "manifest_exporter")

    manifest, schema_warnings = sff.build_manifest(args.tools)
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    tools, export_warnings = exp.export(exp.load_manifest(manifest), "openai", strict=False)
    (HERE / "tools_openai.json").write_text(json.dumps(tools, indent=2), encoding="utf-8")

    for w in list(schema_warnings) + list(export_warnings):
        print("warning:", w)
    print(f"wrote manifest.json and tools_openai.json with {len(tools)} tools:",
          ", ".join(t["function"]["name"] for t in tools))


if __name__ == "__main__":
    main()
