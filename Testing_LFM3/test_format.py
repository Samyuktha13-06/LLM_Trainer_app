
import inspect
import llama_cpp

from llama_cpp import Llama
from llama_cpp.llama_chat_format import Jinja2ChatFormatter

MODEL_PATH = r"C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf"

print("=" * 70)
print("LFM3 JINJA FORMATTER DIAGNOSTICS")
print("=" * 70)

print("\nLibrary version:", llama_cpp.__version__)

# Load the model.
llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=4096,
    n_batch=128,
    n_gpu_layers=0,
    verbose=False
)

print("\n1. TOKEN IDs")
print("BOS ID:", llm.token_bos())
print("EOS ID:", llm.token_eos())

# Decode special tokens explicitly.
print("\n2. TOKEN DECODING")

print(
    "BOS decoded normally:",
    repr(llm.detokenize([llm.token_bos()]))
)

print(
    "BOS decoded with special=True:",
    repr(llm.detokenize([llm.token_bos()], special=True))
)

print(
    "EOS decoded normally:",
    repr(llm.detokenize([llm.token_eos()]))
)

print(
    "EOS decoded with special=True:",
    repr(llm.detokenize([llm.token_eos()], special=True))
)

# Inspect formatter constructor.
print("\n3. Jinja2ChatFormatter SIGNATURE")
print(inspect.signature(Jinja2ChatFormatter))

# Inspect formatter conversion method.
print("\n4. to_chat_handler SIGNATURE")
print(inspect.signature(Jinja2ChatFormatter.to_chat_handler))

# Inspect formatter implementation.
print("\n5. FORMATTER SOURCE")
try:
    print(inspect.getsource(Jinja2ChatFormatter))
except Exception as error:
    print("Could not inspect formatter:", error)

# Check whether the formatter supports extra template variables.
print("\n6. TEMPLATE VARIABLE SUPPORT")
try:
    source = inspect.getsource(Jinja2ChatFormatter)
    for term in [
        "enable_thinking",
        "preserve_thinking",
        "kwargs",
        "stop"
    ]:
        print(f"{term}: {term in source}")
except Exception as error:
    print("Inspection error:", error)

print("\n" + "=" * 70)
print("DIAGNOSTICS COMPLETED")
print("=" * 70)

del llm
print("\nModel resources released.")
