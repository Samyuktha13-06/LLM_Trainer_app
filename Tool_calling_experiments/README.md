# toolcall_lab: tool calling with small GGUF models (llama-cpp-python)

## Folder contents

| File | Purpose |
|---|---|
| `tools.py` | 5 deterministic, offline tools (weather, calculator, currency, paper search, email). |
| `tools_openai.json` | Their JSON schemas in OpenAI `tools` format (what llama-cpp-python accepts). |
| `make_manifest.py` | Regenerates the schemas from `tools.py` using the KDnuggets scripts. |
| `test_cases.json` | 18 prompts with expected tool calls, in 5 categories. |
| `run_experiments.py` | Runs every model × mode × case and writes the result tables. |
| `test_parser.py` | Offline self-test of the parser/scorer (no model needed). |

## Setup (once)

```bash
python -m venv venv && source venv/bin/activate          # Windows: venv\Scripts\activate
pip install llama-cpp-python jsonschema huggingface_hub
# GPU (optional): CMAKE_ARGS="-DGGML_CUDA=on" pip install llama-cpp-python --force-reinstall --no-cache-dir

# KDnuggets scripts, cloned NEXT TO this folder
git clone https://github.com/balapriyac/python-scripts-for-ai-agents.git

python test_parser.py                                        # should print "all passed"
python make_manifest.py                                      # regenerates tools_openai.json from tools.py
python python-scripts-for-ai-agents/llm-tool-calling/manifest_linter.py manifest.json
```

## Download models

```bash
mkdir -p models
hf download Qwen/Qwen2.5-1.5B-Instruct-GGUF --include "*q4_k_m.gguf" --local-dir models
hf download bartowski/Llama-3.2-3B-Instruct-GGUF --include "*Q4_K_M.gguf" --local-dir models
hf download bartowski/microsoft_Phi-4-mini-instruct-GGUF --include "*Q4_K_M.gguf" --local-dir models
```
(Older `huggingface_hub` versions use `huggingface-cli download` instead of `hf download`.)
Or pass `repo:glob` directly to the runner, e.g. `--models "Qwen/Qwen2.5-0.5B-Instruct-GGUF:*q4_k_m.gguf"`.

## Run

```bash
# one model, both modes
python run_experiments.py --models models/qwen2.5-1.5b-instruct-q4_k_m.gguf

# several models, with the full loop (run the tool, feed the result back, get the final answer)
python run_experiments.py --models models/*.gguf --modes native chatml-function-calling --e2e

# Qwen3: turn thinking off for fair speed comparison
python run_experiments.py --models models/Qwen3-1.7B-Q8_0.gguf \
  --system-prompt "You are a helpful assistant with access to tools. Call a tool only when needed; otherwise answer in plain text. /no_think"
```

Defaults: temperature 0 (greedy), seed 42, n_ctx 4096, max_tokens 512, tool_choice auto, CPU only.

## Outputs: `results/<run_id>/`

| File | Contents |
|---|---|
| `summary.md` | Setup table + summary table + per-category table, ready to paste into a report. |
| `summary.csv` | One row per model × mode. |
| `summary_by_category.csv` | Full-match % per category. |
| `per_case.csv` | One row per model × mode × case: predicted calls, every check, latency, tokens. |
| `raw_responses.jsonl` | Complete raw model responses, for auditing. |
| `run_config.json` | Hardware, versions, all arguments, model metadata. |

## Scoring rules

| Metric | Definition |
|---|---|
| decision_acc | Called a tool when one was expected; did not call when none was expected. |
| tool_name_acc | (tool cases) The multiset of tool names equals the expected one. |
| arg_acc | (tool cases) Names correct AND every expected argument matches. Strings: case/space-insensitive; `query`/`subject`/`body`: containment; numbers: numeric equality ("100" = 100); `expression`: equal when evaluated. Extra optional args are allowed. |
| full_match | decision correct and (for tool cases) names and args correct. |
| schema_valid | Every produced call validates against the schema without type coercion. |
| no_tool_acc | decision_acc restricted to the `no_tool` category. |
| hallucinated_tool_cases | Cases where the model called a tool that does not exist. |
| e2e_grounded | (`--e2e`) A number from the tool output appears in the final answer (heuristic). |
