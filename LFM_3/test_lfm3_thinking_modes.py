
"""
Experiment 3: Compare LFM3 with thinking enabled and disabled.

Uses:
- llama-cpp-python 0.3.38
- The chat template embedded in the GGUF file
- A custom Jinja chat handler to pass enable_thinking
- Recommended LFM3 sampling parameters

Important:
- BOS and EOS tokens are decoded with special=True.
- The formatter's original EOS stopping behavior is preserved.
"""

import time
import llama_cpp

from llama_cpp import Llama
from llama_cpp.llama_chat_format import Jinja2ChatFormatter


# ---------------------------------------------------------
# 1. CONFIGURATION
# ---------------------------------------------------------

MODEL_PATH = r"C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf"

N_CTX = 4096
N_BATCH = 128

# Recommended sampling settings
SAMPLING_SETTINGS = {
    "temperature": 0.1,
    "top_k": 50,
    "top_p": 1.0,
    "min_p": 0.0,
    "repeat_penalty": 1.1,
    "max_tokens": 2048,
    "seed": 42,
}

PROMPTS = [
    "What is artificial intelligence?",
    "What is the capital of France?",
    "Name three famous landmarks in Paris.",
]


# ---------------------------------------------------------
# 2. LOAD THE MODEL
# ---------------------------------------------------------

print("=" * 75)
print("LFM3 THINKING MODE COMPARISON - EXPERIMENT 3")
print("=" * 75)

print("\nllama-cpp-python version:", llama_cpp.__version__)
print("\nLoading model...")

llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=N_CTX,
    n_batch=N_BATCH,
    n_gpu_layers=0,  # CPU inference
    verbose=True
)

print("\nMODEL LOADED SUCCESSFULLY!")


# ---------------------------------------------------------
# 3. READ THE EMBEDDED CHAT TEMPLATE
# ---------------------------------------------------------

chat_template = llm.metadata.get("tokenizer.chat_template")

if not chat_template:
    raise RuntimeError("No embedded chat template found in the GGUF file.")

print("\nEmbedded chat template found.")


# ---------------------------------------------------------
# 4. DECODE SPECIAL TOKENS CORRECTLY
# ---------------------------------------------------------

# Normal detokenization omits special tokens.
# special=True ensures that the actual token strings are returned.

bos_token = llm.detokenize(
    [llm.token_bos()],
    special=True
).decode("utf-8")

eos_token = llm.detokenize(
    [llm.token_eos()],
    special=True
).decode("utf-8")

print("\nBOS token:", repr(bos_token))
print("EOS token:", repr(eos_token))

if not bos_token or not eos_token:
    raise RuntimeError("BOS or EOS token decoding failed.")


# ---------------------------------------------------------
# 5. CREATE THE JINJA CHAT FORMATTER
# ---------------------------------------------------------

formatter = Jinja2ChatFormatter(
    template=chat_template,
    bos_token=bos_token,
    eos_token=eos_token,
    add_generation_prompt=True
)

# Convert the formatter into a llama.cpp chat handler.
original_chat_handler = formatter.to_chat_handler()


# ---------------------------------------------------------
# 6. CUSTOM HANDLER FOR THINKING MODE
# ---------------------------------------------------------

# This variable will be changed before each experiment.
thinking_config = {
    "enabled": True
}


def thinking_chat_handler(**kwargs):
    """
    Pass thinking-mode settings to the embedded Jinja template.

    Jinja2ChatFormatter.__call__ accepts additional keyword
    arguments and forwards them to the template renderer.

    All original arguments are retained, including the
    formatter's normal EOS stopping behavior.
    """

    kwargs["enable_thinking"] = thinking_config["enabled"]
    kwargs["preserve_thinking"] = False

    return original_chat_handler(**kwargs)


# Register the custom handler.
llm.chat_handler = thinking_chat_handler

print("\nCustom thinking-mode chat handler configured.")


# ---------------------------------------------------------
# 7. FUNCTION TO RUN ONE THINKING MODE
# ---------------------------------------------------------

def run_experiment(thinking_enabled):

    thinking_config["enabled"] = thinking_enabled

    mode_name = (
        "THINKING ENABLED"
        if thinking_enabled
        else "THINKING DISABLED"
    )

    print("\n" + "=" * 75)
    print(mode_name)
    print("=" * 75)

    results = []

    for index, prompt in enumerate(PROMPTS, start=1):

        print(f"\nTest {index}: {prompt}")
        print("-" * 75)

        # Reset model context before each independent prompt.
        llm.reset()

        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]

        start_time = time.perf_counter()

        response = llm.create_chat_completion(
            messages=messages,
            **SAMPLING_SETTINGS
        )

        end_time = time.perf_counter()

        elapsed_time = end_time - start_time

        # Extract generated answer.
        answer = response["choices"][0]["message"]["content"]

        # Extract token usage.
        usage = response.get("usage", {})

        completion_tokens = usage.get(
            "completion_tokens", 0
        )

        prompt_tokens = usage.get(
            "prompt_tokens", 0
        )

        finish_reason = response["choices"][0].get(
            "finish_reason"
        )

        print("\nGenerated response:")
        print(answer if answer else "[EMPTY RESPONSE]")

        print("\nPerformance:")
        print("Prompt tokens:", prompt_tokens)
        print("Completion tokens:", completion_tokens)
        print(f"Elapsed time: {elapsed_time:.3f} seconds")
        print("Finish reason:", finish_reason)

        if completion_tokens > 0:
            tokens_per_second = completion_tokens / elapsed_time
            print(f"Approx. generation speed: {tokens_per_second:.2f} tokens/sec")
        else:
            tokens_per_second = 0
            print("Generation speed: Not available")

        results.append({
            "mode": mode_name,
            "test": index,
            "prompt": prompt,
            "answer": answer,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "elapsed_seconds": elapsed_time,
            "tokens_per_second": tokens_per_second,
            "finish_reason": finish_reason
        })

    return results


# ---------------------------------------------------------
# 8. RUN BOTH EXPERIMENTS
# ---------------------------------------------------------

# First: thinking enabled
enabled_results = run_experiment(True)

# Second: thinking disabled
disabled_results = run_experiment(False)


# ---------------------------------------------------------
# 9. DISPLAY COMPARISON SUMMARY
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("FINAL COMPARISON SUMMARY")
print("=" * 75)

print(
    f"{'Test':<8}"
    f"{'Mode':<22}"
    f"{'Tokens':<12}"
    f"{'Time (s)':<14}"
    f"{'Speed (tok/s)':<16}"
    f"{'Finish':<12}"
)

print("-" * 84)

for result in enabled_results + disabled_results:

    print(
        f"{result['test']:<8}"
        f"{result['mode']:<22}"
        f"{result['completion_tokens']:<12}"
        f"{result['elapsed_seconds']:<14.3f}"
        f"{result['tokens_per_second']:<16.2f}"
        f"{str(result['finish_reason']):<12}"
    )


# ---------------------------------------------------------
# 10. RELEASE MODEL RESOURCES
# ---------------------------------------------------------

del llm

print("\nModel resources released.")
print("\nEXPERIMENT 3 COMPLETED.")
