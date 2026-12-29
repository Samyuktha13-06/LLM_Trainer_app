
import os
import time
import traceback

import llama_cpp
from llama_cpp import Llama


# ---------------------------------------------------------
# 1. MODEL CONFIGURATION
# ---------------------------------------------------------

model_path = r"C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf"

print("=" * 65)
print("LFM3 EXPERIMENT 4 - MODIFIED SETTINGS")
print("=" * 65)

print("llama-cpp-python version:", llama_cpp.__version__)

if not os.path.exists(model_path):
    raise FileNotFoundError(f"Model not found: {model_path}")

print("\nModel file found successfully!")


# ---------------------------------------------------------
# 2. LOAD THE MODEL
# ---------------------------------------------------------

try:
    print("\nLoading LFM3 model...")

    llm = Llama(
        model_path=model_path,
        n_ctx=4096,       # Context window; allows room for longer output
        n_batch=128,
        n_gpu_layers=0,   # CPU-only inference
        verbose=True
    )

    print("\nMODEL LOADED SUCCESSFULLY!")


    # -----------------------------------------------------
    # 3. DEFINE TEST PROMPTS
    # -----------------------------------------------------

    test_prompts = [
        "What is artificial intelligence?",
        "What is the capital of France?",
        "What is a famous landmark in Paris?"
    ]


    # -----------------------------------------------------
    # 4. GENERATE RESPONSES USING CHAT COMPLETION
    # -----------------------------------------------------

    for index, prompt in enumerate(test_prompts, start=1):

        print("\n" + "=" * 65)
        print(f"TEST PROMPT {index}")
        print("=" * 65)

        print("Prompt:", prompt)

        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]

        start_time = time.perf_counter()

        response = llm.create_chat_completion(
            messages=messages,

            # LFM3 recommended general-purpose sampling settings
            temperature=0.1,
            top_k=50,
            top_p=1.0,
            min_p=0.0,
            repeat_penalty=1.1,

            # Maximum generation length
            max_tokens=2048,

            # Reproducibility
            seed=42
        )

        end_time = time.perf_counter()

        generated_text = response["choices"][0]["message"]["content"]

        print("\nMODEL RESPONSE:")
        print(generated_text)

        print("\nTOKEN USAGE:")
        print(response.get("usage", "Usage information unavailable"))

        print(f"\nElapsed time: {end_time - start_time:.2f} seconds")


    # -----------------------------------------------------
    # 5. EXPERIMENT COMPLETION
    # -----------------------------------------------------

    print("\n" + "=" * 65)
    print("EXPERIMENT COMPLETED SUCCESSFULLY!")
    print("=" * 65)

except Exception as error:

    print("\nEXPERIMENT FAILED!")
    print("Error type:", type(error).__name__)
    print("Error message:", error)

    print("\nDetailed traceback:")
    traceback.print_exc()

finally:

    if "llm" in locals():
        del llm
        print("\nModel resources released.")
