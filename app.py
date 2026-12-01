
from Lib.ollama_client import OllamaClient

# Initialize AI
ai = OllamaClient(model="qwen3:4b")

# Check connection
if ai.is_connected():
    print("Ollama connected successfully!")
else:
    print("Ollama is not running!")

# Chat with Qwen
response = ai.chat(
    message="Write a Python function that calculates factorial.",
    system_prompt="You are an expert Python programming assistant."
)

print(response)
