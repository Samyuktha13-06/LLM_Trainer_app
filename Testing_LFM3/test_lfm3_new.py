"""
Experiment: Load and test the LFM3-1.7B GGUF model
Library: llama-cpp-python
Version: 0.3.38

Objective:
1. Verify that the GGUF model file exists.
2. Load the model using llama-cpp-python.
3. Generate a response for a test prompt.
4. Capture any errors during model loading or generation.
"""

import os
import traceback
from llama_cpp import Llama


# --------------------------------------------------
# STEP 1: Specify the model file path
# --------------------------------------------------

model_path = r"C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf"

print("=" * 60)
print("LFM3 MODEL LOADING EXPERIMENT")
print("=" * 60)

print("\nPython library: llama-cpp-python")
import llama_cpp
print("Library version:", llama_cpp.__version__)


# --------------------------------------------------
# STEP 2: Verify that the model file exists
# --------------------------------------------------

print("\nChecking model file...")

if not os.path.exists(model_path):
    print("ERROR: Model file does not exist!")
    raise FileNotFoundError(model_path)

model_size = os.path.getsize(model_path) / (1024 ** 3)

print("Model file found successfully!")
print(f"Model size: {model_size:.2f} GB")


# --------------------------------------------------
# STEP 3: Load the LFM3 model
# --------------------------------------------------

print("\nAttempting to load LFM3 model...")

try:
    llm = Llama(
        model_path=model_path,
        n_ctx=2048,
        n_batch=128,
        n_gpu_layers=0,  # CPU-only execution
        verbose=True
    )

    print("\nMODEL LOADED SUCCESSFULLY!")


    # --------------------------------------------------
    # STEP 4: Generate a response
    # --------------------------------------------------

    prompts = [
        "What is artificial intelligence?",
        "What is the capital of France?",
        "What is a famous landmark in Paris?"
    ]

    for prompt_number, prompt in enumerate(prompts, start=1):
        print(f"\nSending test prompt {prompt_number}:")
        print(prompt)

        response = llm.create_completion(
            prompt=prompt,
            max_tokens=100,
            temperature=0.7
        )

        print(f"\nMODEL RESPONSE {prompt_number}:")
        print(response["choices"][0]["text"])

    print("\nEXPERIMENT COMPLETED SUCCESSFULLY!")


except Exception as error:

    print("\nMODEL TEST FAILED!")

    print("Error type:", type(error).__name__)
    print("Error message:", error)

    print("\nDetailed traceback:")
    traceback.print_exc()


finally:

    # Release model resources if loading succeeded.
    if "llm" in locals():
        del llm
        print("\nModel resources released.")
