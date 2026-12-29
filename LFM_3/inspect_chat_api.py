
import inspect
import llama_cpp
from llama_cpp import Llama

print("=" * 65)
print("LLAMA-CPP-PYTHON API INSPECTION")
print("=" * 65)

# 1. Confirm the installed library version.
print("\nLibrary version:")
print(llama_cpp.__version__)

# 2. Inspect the chat-completion method signature.
print("\nLlama.create_chat_completion signature:")
print(inspect.signature(Llama.create_chat_completion))

# 3. Check whether the installed method mentions template kwargs.
print("\nDoes the method support chat_template_kwargs?")
parameters = inspect.signature(
    Llama.create_chat_completion
).parameters

if "chat_template_kwargs" in parameters:
    print("YES")
else:
    print("NO")

# 4. Print the method source so we can inspect how
#    chat formatting is handled in this installed version.
print("\nRelevant method source:")
try:
    source = inspect.getsource(Llama.create_chat_completion)
    print(source[:12000])
except Exception as error:
    print("Could not retrieve source:", error)

print("\n" + "=" * 65)
print("INSPECTION COMPLETED")
print("=" * 65)
