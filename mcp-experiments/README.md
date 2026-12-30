# MCP experiments: small GGUF models as MCP clients

The [Model Context Protocol](https://modelcontextprotocol.io) (MCP) is a standard way for an AI application
(the *client*) to discover and call tools offered by *servers*. Here the client's "brain" is a small GGUF
model run with llama-cpp-python: the client lists a server's tools, gives them to the model, runs every
call the model makes on the server, and feeds the results back until the model answers.

| Part | Server | How it runs |
|---|---|---|
| (i) Own server | `servers/lab_tools_server.py`, written with **FastMCP 4** (MCP Python SDK v2) | stdio, started by the client |
| (ii) Downloaded servers | official `mcp-server-time` and `mcp-server-fetch`; MoSPI's open-source [esankhyiki-mcp](https://github.com/nso-india/esankhyiki-mcp) | stdio (time, fetch); local HTTP (MoSPI) |
| (iii) Remote server | MoSPI's hosted server `https://mcp.mospi.gov.in/` (Govt. of India, open, no sign-in) | Streamable HTTP over the internet |

Two ways of letting the model call tools are compared:

| Mode | How it works |
|---|---|
| `native` | The model's own chat template (in the GGUF file) receives the tool list. The model writes tool calls as text; the client parses them, runs them on the MCP server and returns the results as tool messages, in a loop until the model answers. |
| `router` | The approach of the sample client: at each step the model must output JSON choosing one tool or `no_tool`, constrained by a grammar built automatically from the MCP tool schemas. Results are collected and a final pass writes the answer from them. |

## Files

| File | Purpose |
|---|---|
| `mcp_agent.py` | The MCP client: connects to servers, converts their tools, runs the model's tool calls (native or router mode). CLI for single questions. |
| `run_mcp_experiments.py` | Runs a question set against a server with one or more models and modes, and scores the results. |
| `run_all_mcp.ps1` | Runs all experiments (parts i–iii) on Windows and builds the Word report. |
| `make_mcp_report.py` | Builds `mcp_experiments_report.docx` from the results. |
| `toolcall_parser.py` | Reads tool calls from model output (same parser as the tool-calling experiments). |
| `servers.json` | The servers: `lab`, `time`, `fetch`, `mospi_local`, `mospi`. |
| `servers/lab_tools_server.py` | The FastMCP 4 server: 5 tools, 1 resource, 1 prompt. |
| `prompts/*.json` | Question sets: `lab.json` (10), `time.json` (5), `fetch.json` (3), `mospi.json` (6). |
| `test_offline.py` | Tests the client loop (both modes) against the lab server without a model. |

## Setup (Windows)

```bash
pip install llama-cpp-python==0.3.38 --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
pip install -r requirements.txt
python test_offline.py                         # should end with "all passed"
python mcp_agent.py --server lab --list-tools  # lists the 5 tools of our server
```

Models are the four GGUF files from the tool-calling experiments; give their full paths
(or `repo:filename` to download from Hugging Face).

## Try a single question

```bash
python mcp_agent.py --server lab --model <model.gguf> --threads 2 --ask "Convert 1200 euros to British pounds, then divide that amount by 4 using the calculator."
python mcp_agent.py --server lab --model <model.gguf> --threads 2 --mode router --ask "..."
```

The client prints every tool call, its result and the final answer.

## Run everything

```bash
powershell -ExecutionPolicy Bypass -File .\run_all_mcp.ps1 -Qwen25 "C:\path\to\qwen2.5-1.5b-instruct-q4_k_m.gguf" -Threads 2
```

This runs parts (i)–(iii) in both modes (Qwen3 with `/no_think`), then writes `mcp_experiments_report.docx`.
Use `-Parts lab,time` to run only some parts, `-MospiLocal` to include MoSPI's server run locally (start it
first, see below), and `-MospiAllModels` to run MoSPI with all four models. Allow several hours on a laptop CPU.

## Running parts separately

```bash
# (i) own FastMCP server
python run_mcp_experiments.py --server lab --prompts prompts/lab.json --models <models...> --threads 2

# (ii) official reference servers (started over stdio by the client)
python run_mcp_experiments.py --server time  --prompts prompts/time.json  --models <models...> --threads 2
python run_mcp_experiments.py --server fetch --prompts prompts/fetch.json --models <models...> --threads 2 --n-ctx 16384

# (iii) MoSPI's hosted server
python run_mcp_experiments.py --server mospi --prompts prompts/mospi.json --models <models...> --threads 2 --n-ctx 16384

python make_mcp_report.py                      # Word report from everything in results/
```

By default both modes run (`--modes native router`).

### MoSPI's server run locally (part ii)

It pins FastMCP 3.3.1, so give it its own venv, outside this repository. In a second terminal:

```bash
cd C:\Users\<you>\ISI
git clone https://github.com/nso-india/esankhyiki-mcp.git
cd esankhyiki-mcp
python -m venv venv-mospi
venv-mospi\Scripts\activate
pip install -r requirements.txt
fastmcp run mospi_server.py:mcp --transport http --port 8002     # leave this window open
```

Then in the first terminal use `--server mospi_local` (http://localhost:8002/mcp). The local server still
fetches data from MoSPI's public API (api.mospi.gov.in), so it needs internet access.

MoSPI's tools must be called in order: `list_datasets` → `get_indicators` → `get_metadata` → `get_data`.
Their descriptions are long (about 2,000 tokens together), so use `--n-ctx 16384`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--modes` / `--mode` | native router / native | `native`, `router`, `chatml-function-calling` |
| `--n-ctx` | 8192 | Context window. Use 16384 for MoSPI and fetch. |
| `--max-steps` | 6 | Tool-calling turns before the model must answer. |
| `--max-result-chars` | 4000 | Longer tool results are cut before being sent to the model. |
| `--max-desc-chars` | full | Shorten tool descriptions. |
| `--no-think` | off | Adds `/no_think` to the system prompt (Qwen3). |
| `--threads` | library default | Number of physical CPU cores. |

Temperature 0 and seed 42 by default.

## Results: `results/<run_id>_<server>/`

| File | Contents |
|---|---|
| `summary.md` | Setup, summary per model and mode, one row per question. |
| `per_prompt.csv` | Tools called, scores, final answer, tokens and time per question. |
| `traces.jsonl` | Every tool call with its arguments and result, and the final answer. |
| `run_config.json` | Machine, package versions, settings, server tools. |

| Metric | Meaning |
|---|---|
| success | Expected tools called in the expected order, the last one returned without error, an answer given, and the answer check (if any) passed. For no-tool questions: no tool called and an answer given. |
| expected tools in order | The expected tools appear in order among the calls (other calls in between are allowed). |
| last tool OK | The final expected tool (e.g. MoSPI `get_data`) returned without error. |
| answer check | The answer contains the expected numbers or words (lab and fetch questions). |
| context full | The conversation outgrew `--n-ctx`. |

Time and MoSPI answers depend on live data and have no automatic answer check: compare the final answers
in the report with the data in `traces.jsonl`.
