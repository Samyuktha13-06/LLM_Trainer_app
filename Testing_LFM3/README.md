# LFM3 GGUF Loading Experiment

## Summary

This project records two ways of running
`LFM3-1.7B-AD-Q4_K_M.gguf`:

- The standalone llama.cpp CLI run succeeded, as reported by the project
  operator.
- The `llama-cpp-python==0.3.36` experiment failed during model loading because
  that backend does not recognize the `lfm3` architecture.

The standalone CLI version, source commit, exact command, and generated output
were not captured in this project. Record those details when reproducing the
successful run.

## Experiment Environment

- Operating system: Windows
- Python: 3.10.11, 64-bit
- Virtual environment: `lfm3_env`
- `llama-cpp-python`: 0.3.36 (failed test build)
- `llama-cpp-python`: 0.3.38 (version targeted by `test_lfm3_new.py`)
- NumPy: 2.2.6
- Model: `models/LFM3-1.7B-AD-Q4_K_M.gguf`
- Model size: 1.054 GB (1,132,207,488 bytes)
- Quantization: Q4_K - Medium
- GGUF format: GGUF V3 (latest)
- Execution mode: CPU only (`n_gpu_layers=0`)
- CUDA/GPU setup is not required for this experiment

The virtual environment contains a local Windows build of
`llama-cpp-python`; it includes the llama, ggml, and CPU backend DLLs.

## Standalone llama.cpp Status

The standalone CLI is separate from the Python package. There is no standalone
`llama.cpp` source checkout or compiled `llama-cli.exe` binary stored in this
project. The Python experiment uses the native backend bundled with
`llama-cpp-python==0.3.36`; that backend's failure does not contradict the
reported successful standalone CLI run.

Stand-alone CLI testing would use a separately built llama.cpp executable,
for example:

```powershell
llama-cli.exe -m "C:\path\to\LFM3-1.7B-AD-Q4_K_M.gguf" -p "what is artificial intelligence?" -n 50
```

The CLI build must implement `lfm3`. A build without that architecture will
fail with `unknown model architecture: 'lfm3'`.

### Build standalone llama.cpp on Windows

1. Install Git, CMake, and Visual Studio Build Tools with the **Desktop
   development with C++** workload. Open a Developer PowerShell or another
   terminal where the MSVC compiler is available.
2. Clone llama.cpp and check out a release or commit that supports the GGUF
   `lfm3` architecture. Do not assume the latest or an older checkout supports
   it; verify the selected revision before relying on it.
3. Configure and build the CPU CLI:

   ```powershell
   git clone https://github.com/ggml-org/llama.cpp.git
   Set-Location .\llama.cpp
   git checkout <verified-lfm3-supporting-tag-or-commit>
   cmake -S . -B build -DGGML_CUDA=OFF
   cmake --build build --config Release --target llama-cli
   ```

For a CUDA build, install a compatible CUDA toolkit and configure with
`-DGGML_CUDA=ON` instead. Build options are part of the reproducibility
record.

4. Locate the generated CLI. Depending on the generator and llama.cpp revision,
   it may be under `build\bin\Release` or `build\bin`:

   ```powershell
   Get-ChildItem .\build -Filter llama-cli.exe -Recurse
   ```

5. Record the source revision, build options, executable path, and model
   checksum. From the llama.cpp checkout, get the revision with
   `git rev-parse HEAD`. The model's expected SHA-256 is listed in
   [Model File Verification](#model-file-verification). Then run the CLI
   directly or use the Python launcher below.



### Run the standalone CLI through Python

`run_llama_cpp.py` launches an already-built llama.cpp CLI; it does not bundle
or build llama.cpp. Follow [Build standalone llama.cpp on
Windows](#build-standalone-llamacpp-on-windows) first. The CLI must come from a
build that supports the model's `lfm3` architecture. This launcher uses the
standalone executable and does not use or change the `llama-cpp-python`
backend.

On Windows, pass the path to the compatible executable and a prompt:

```powershell
python run_llama_cpp.py `
  --llama-cli "C:\path\to\llama-cli.exe" `
  --prompt "What is artificial intelligence?"
```

The model defaults to
`models\LFM3-1.7B-AD-Q4_K_M.gguf`. Override it with `--model` or the
`LFM3_MODEL_PATH` environment variable. The CLI path can also be supplied by
`LLAMA_CLI_PATH` or found on `PATH`. Generation defaults are 50 tokens, a
2048-token context, temperature 0.1, and CPU-only execution; use
`--max-tokens`, `--context-size`, `--temperature`, and `--gpu-layers` to
change them.

For repeatable results, keep and identify the same llama.cpp executable/build
alongside the model, and record its source commit and build options. The Python
launcher uses that executable directly and forwards its output and exit status.

## `test_lfm3_new.py`

`test_lfm3_new.py` is a standalone Python-wrapper experiment for
`llama-cpp-python` 0.3.38. It performs the following steps:

1. Imports `llama_cpp` and prints the installed package version.
2. Verifies that the configured model file exists.
3. Calculates and prints the model file size.
4. Creates a CPU-only `Llama` object with a 2048-token context,
   128-token batch size, and `n_gpu_layers=0`.
5. Sends three prompts for text generation:
   - What is artificial intelligence?
   - What is the capital of France?
   - What is a famous landmark in Paris?
6. Each prompt requests up to 100 output tokens at temperature 0.7.
7. Prints loading/generation errors and a traceback if the experiment fails.
8. Releases the model object in the `finally` block after the test.

The script currently contains a hard-coded model path:

```text
C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf
```

Update `model_path` near the top of `test_lfm3_new.py` before running it on
this machine. It should normally point to:

```text
C:\Users\Samyu\D Drive(hp)\Internship\2026\IDEAS-TIH-KOLKATA\Project_Intern\LFM_3\models\LFM3-1.7B-AD-Q4_K_M.gguf
```

Run the new experiment from the project root:

```powershell
.\lfm3_env\Scripts\Activate.ps1
python test_lfm3_new.py
```

This script uses only the Python standard library (`os` and `traceback`) and
the third-party `llama-cpp-python` package.

## Failed Python-wrapper output

The Python backend reads the GGUF container before rejecting the model. The
following output is from the failed Python-wrapper attempt, not the successful
standalone CLI run:

```text
llama_model_loader: loaded meta data with 45 key-value pairs and 287 tensors
llama_model_loader: - kv   0: general.architecture str = lfm3
llama_model_loader: - kv  13: lfm3.block_count u32 = 24
llama_model_loader: - kv  15: lfm3.embedding_length u32 = 2048
llama_model_loader: - kv  18: lfm3.attention.head_count_kv arr[i32,24] = ...
llama_model_loader: - kv  26: lfm3.attention.sliding_window u32 = 256
llama_model_loader: - kv  27: lfm3.shortconv.l_cache u32 = 7
print_info: file format = GGUF V3 (latest)
print_info: file type   = Q4_K - Medium
print_info: file size   = 1.05 GiB (5.20 BPW)
llama_model_load: error loading model: unknown model architecture: 'lfm3'
llama_model_load_from_file_impl: failed to load model
```

The final Python script output was:

```text
=================================================================
LFM3 MODEL LOADING EXPERIMENT
=================================================================
llama-cpp-python version: 0.3.36

MODEL TEST FAILED!
Error type: ValueError
Error message: Failed to load model from file: <absolute-model-path>

EXPERIMENT FINISHED
=================================================================
```

Exit status: `1`. No generated response was produced.

## Model File Verification

The model file was present and recognized:

```text
print_info: file format = GGUF V3 (latest)
print_info: file type   = Q4_K - Medium
print_info: file size   = 1.05 GiB (5.20 BPW)
llama_model_loader: loaded metadata with 45 key-value pairs and 287 tensors
```

The GGUF metadata identifies the architecture as `lfm3`:

```text
general.architecture = lfm3
lfm3.block_count = 24
lfm3.context_length = 262144
lfm3.embedding_length = 2048
lfm3.feed_forward_length = 7680
lfm3.attention.head_count = 16
lfm3.attention.sliding_window = 256
```

For a known checksum, use:

```text
SHA-256: 8B0CDD0C294B11092CBB094CAAE0B792F48CC9B81BC7B382B0490A0E84BDA342
```

## Exact Error

The backend emitted:

```text
llama_model_load: error loading model: unknown model architecture: 'lfm3'
llama_model_load_from_file_impl: failed to load model
```

The Python wrapper then raised:

```text
ValueError: Failed to load model from file:
C:\Users\Samyu\D Drive(hp)\Internship\2026\IDEAS-TIH-KOLKATA\Project_Intern\LFM_3\models\LFM3-1.7B-AD-Q4_K_M.gguf
```

The script reports this as:

```text
Error type: ValueError
```

The complete Python traceback originates at the `Llama(...)` call in
`test_lfm3.py`.

## Root Cause

The GGUF file is not the immediate cause of failure: the loader read its
metadata and tensor layout successfully. The failure occurs afterward,
when the compiled llama.cpp backend compares the GGUF architecture string
`lfm3` with the architectures it was built to implement.

The installed `llama-cpp-python==0.3.36` package does not contain support
for the `lfm3` architecture in this environment. Because the native
backend cannot construct an LFM3 model, it stops with
`unknown model architecture: 'lfm3'`.

This is a compatibility mismatch between:

1. the model's GGUF architecture metadata, and
2. the architecture implementations included in the installed llama.cpp build.

## Secondary Warning

While loading metadata, one non-fatal logging callback warning appeared:

```text
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc4 in position 128:
invalid continuation byte
```

It comes from the installed package's native-log callback attempting to
decode backend output in `_logger.py`. It was not the loading failure:
the definitive failure remains `unknown model architecture: 'lfm3'`.

## Result of Each Step

| Step | Result |
|---|---|
| Import `llama_cpp` | Success |
| Verify model file exists | Success |
| Report file size | Success; 1.05 GB |
| Parse GGUF metadata | Success; GGUF V3, 287 tensors |
| Detect model architecture | Detected `lfm3` |
| Construct `Llama` object | Failed |
| Generate text | Not attempted |

## Reproduce the Experiment

Run from the project root in a Windows terminal.

```powershell
cd "C:\Users\Samyu\D Drive(hp)\Internship\2026\IDEAS-TIH-KOLKATA\Project_Intern\LFM_3"

.\lfm3_env\Scripts\Activate.ps1
python --version
python -c "import llama_cpp; print(llama_cpp.__version__)"
python test_lfm3.py
```

To run the separate 0.3.38 wrapper experiment after updating its model path,
use:

```powershell
python test_lfm3_new.py
```

If PowerShell blocks the activation script, activate with:

```powershell
.\lfm3_env\Scripts\activate.bat
```

`test_lfm3.py` first uses the `LFM3_MODEL_PATH` environment variable. If the
variable is not set, it automatically resolves the model from
`<project-root>\models\LFM3-1.7B-AD-Q4_K_M.gguf`. To override the path on
Windows:

```powershell
$env:LFM3_MODEL_PATH = "C:\absolute\path\to\LFM3-1.7B-AD-Q4_K_M.gguf"
python test_lfm3.py
```

Using an absolute path avoids ambiguity when running the script outside the
project directory.

## Environment Setup for a Clean Recipient Machine

The virtual environment folder should not be treated as a portable environment. Share the project files and model separately, then create a new environment on the recipient machine:

```powershell
cd "<project-root>"
py -3.10 -m venv lfm3_env
.\lfm3_env\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`requirements.txt` reproduces the packages environment. 




## Reproducibility checklist

- Keep the GGUF file's SHA-256 equal to the value recorded above.
- Use a llama.cpp source revision that supports `lfm3`.
- Record the llama.cpp commit, build options, and CLI version.
- Record the exact command, prompt, generation settings, and output.
- Keep standalone CLI results separate from the `llama-cpp-python` experiment;
  they use different native builds.
