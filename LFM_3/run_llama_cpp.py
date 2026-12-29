"""Run an LFM3 GGUF model with a separately built llama.cpp CLI executable.

See README.md for Windows build and reproducibility instructions.
"""

import argparse
import os
import shutil
import subprocess
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = PROJECT_DIR / "models" / "LFM3-1.7B-AD-Q4_K_M.gguf"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run a GGUF model with an existing llama.cpp CLI build. "
            "The build must support the model architecture."
        ),
        epilog=(
            "Build instructions: see 'Build standalone llama.cpp on Windows' "
            "in README.md. This script launches a CLI; it does not build one."
        ),
    )
    parser.add_argument(
        "--llama-cli",
        default=os.environ.get("LLAMA_CLI_PATH")
        or shutil.which("llama-cli")
        or shutil.which("llama-cli.exe"),
        help="Path to llama-cli.exe (or another compatible CLI executable); "
        "may also be set with LLAMA_CLI_PATH.",
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=Path(os.environ.get("LFM3_MODEL_PATH", str(DEFAULT_MODEL_PATH))),
        help="Path to the GGUF model (default: project models folder).",
    )
    parser.add_argument("--prompt", required=True, help="Prompt to send to the model.")
    parser.add_argument(
        "--max-tokens", type=int, default=50, help="Maximum generated tokens."
    )
    parser.add_argument(
        "--context-size", type=int, default=2048, help="Context size passed to llama.cpp."
    )
    parser.add_argument(
        "--temperature", type=float, default=0.1, help="Sampling temperature."
    )
    parser.add_argument(
        "--gpu-layers",
        type=int,
        default=0,
        help="Number of model layers to offload to the GPU (0 is CPU-only).",
    )
    args = parser.parse_args()

    if not args.llama_cli:
        parser.error(
            "llama.cpp CLI not found; pass --llama-cli or set LLAMA_CLI_PATH. "
            "See README.md for Windows build instructions."
        )

    cli_path = shutil.which(str(args.llama_cli))
    if cli_path is None:
        candidate = Path(args.llama_cli)
        if candidate.is_file():
            cli_path = str(candidate.resolve())
        else:
            parser.error(f"llama.cpp CLI executable not found: {args.llama_cli}")

    model_path = args.model.expanduser().resolve()
    if not model_path.is_file():
        parser.error(f"Model file not found: {model_path}")

    command = [
        cli_path,
        "-m",
        str(model_path),
        "-p",
        args.prompt,
        "-n",
        str(args.max_tokens),
        "-c",
        str(args.context_size),
        "--temp",
        str(args.temperature),
        "-ngl",
        str(args.gpu_layers),
    ]

    print(f"llama.cpp CLI: {cli_path}")
    print(f"Model: {model_path}")
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as error:
        parser.error(f"Could not start llama.cpp CLI: {error}")


if __name__ == "__main__":
    raise SystemExit(main())
