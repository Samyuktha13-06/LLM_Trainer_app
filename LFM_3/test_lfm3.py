
"""
Experiment: Loading LFM3 GGUF using llama-cpp-python

Objective:
    Independently test whether the LFM3-1.7B GGUF model
    can be loaded using the llama-cpp-python library.

Steps:
    1. Verify the GGUF file.
    2. Display model file information.
    3. Initialize the model.
    4. Perform a simple text-generation test.
    5. Capture errors and traceback information.
"""

import os
import sys
import traceback
import llama_cpp

from llama_cpp import Llama


# ---------------------------------------------------------
# STEP 1: Configure the model path
# ---------------------------------------------------------

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL_PATH = os.path.join(
    PROJECT_DIR,
    "models",
    "LFM3-1.7B-AD-Q4_K_M.gguf",
)
MODEL_PATH = os.environ.get("LFM3_MODEL_PATH", DEFAULT_MODEL_PATH)
exit_code = 0

print("=" * 65)
print("LFM3 MODEL LOADING EXPERIMENT")
print("=" * 65)

print("llama-cpp-python version:", llama_cpp.__version__)

if llama_cpp.__version__ == "0.3.36":
    print(
        "\nWARNING: llama-cpp-python 0.3.36 is known to reject the "
        "lfm3 architecture in this environment."
    )


# ---------------------------------------------------------
# STEP 2: Verify the GGUF file
# ---------------------------------------------------------

print("\n[STEP 1] Checking model file...")

if not os.path.isfile(MODEL_PATH):
    raise FileNotFoundError(
        f"Model file not found: {MODEL_PATH}"
    )

# Calculate model size in GB.
file_size = os.path.getsize(MODEL_PATH) / (1024 ** 3)

print("Model file found successfully.")
print("Model path:", MODEL_PATH)
print(f"Model size: {file_size:.2f} GB")


# ---------------------------------------------------------
# STEP 3: Load the GGUF model
# ---------------------------------------------------------

print("\n[STEP 2] Loading LFM3 model...")

llm = None

try:

    # Initialize the model using llama-cpp-python.
    #
    # model_path:
    #     Location of the GGUF file.
    #
    # n_ctx:
    #     Context window used for this experiment.
    #
    # n_batch:
    #     Batch size used during prompt processing.
    #
    # n_gpu_layers:
    #     Zero means CPU-only execution.
    #
    # verbose:
    #     Displays detailed backend loading information.

    llm = Llama(
        model_path=MODEL_PATH,
        n_ctx=2048,
        n_batch=128,
        n_gpu_layers=0,
        verbose=True
    )

    print("\nSUCCESS: Model loaded successfully!")


    # -----------------------------------------------------
    # STEP 4: Test text generation
    # -----------------------------------------------------

    print("\n[STEP 3] Testing text generation...")

    prompt = "what is artificial intelligence?"

    response = llm.create_completion(
        prompt=prompt,
        max_tokens=50,
        temperature=0.1,
        repeat_penalty=1.1
    )

    generated_text = response["choices"][0]["text"]

    print("\nGenerated response:")
    print(generated_text)

    print("\nSUCCESS: Text generation completed!")


except Exception as error:
    exit_code = 1

    # Capture the error type and its exact message.
    print("\nMODEL TEST FAILED!")

    print("Error type:", type(error).__name__)
    print("Error message:", str(error))

    # Display the full traceback for debugging.
    print("\nDetailed error traceback:")
    traceback.print_exc()


finally:

    # Release model resources after the experiment.
    if llm is not None:
        del llm

    print("\n" + "=" * 65)
    print("EXPERIMENT FINISHED")
    print("=" * 65)

sys.exit(exit_code)
