
from llama_cpp import Llama
import llama_cpp

# -------------------------------------------------
# Inspect the LFM3 GGUF metadata and chat template
# -------------------------------------------------

MODEL_PATH = r"C:\Users\mulla\ISI\LFM3-1.7B-AD-Q4_K_M.gguf"

print("=" * 65)
print("LFM3 CHAT TEMPLATE INSPECTION")
print("=" * 65)

print("llama-cpp-python version:", llama_cpp.__version__)

# Load the model without generating any response.
llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=4096,
    n_batch=128,
    n_gpu_layers=0,
    verbose=True
)

print("\nMODEL LOADED SUCCESSFULLY!")

# Retrieve GGUF metadata.
metadata = llm.metadata

print("\n1. RELEVANT MODEL METADATA")
print("-" * 65)

for key, value in metadata.items():
    if "chat_template" in key.lower():
        print(f"\nMetadata key: {key}")
        print("Metadata value:")
        print(value)

# Check whether a chat template exists.
chat_template = metadata.get("tokenizer.chat_template")

print("\n2. CHAT TEMPLATE CHECK")
print("-" * 65)

if chat_template:
    print("Embedded chat template: FOUND")
else:
    print("Embedded chat template: NOT FOUND")

# Display the template for inspection.
if chat_template:
    print("\n3. COMPLETE EMBEDDED CHAT TEMPLATE")
    print("-" * 65)
    print(chat_template)

print("\n4. INSPECTION COMPLETED")

del llm
print("\nModel resources released.")
