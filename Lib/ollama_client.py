
import ollama


class OllamaClient:

    def __init__(self, model="qwen2.5-coder:latest"):
        self.model = model

    def chat(self, message, system_prompt=None):

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": message
        })

        try:
            response = ollama.chat(
                model=self.model,
                messages=messages
            )

            return response["message"]["content"]

        except Exception as e:
            return f"Ollama connection error: {str(e)}"

    def generate(self, prompt):

        try:
            response = ollama.generate(
                model=self.model,
                prompt=prompt
            )

            return response["response"]

        except Exception as e:
            return f"Ollama error: {str(e)}"

    def is_connected(self):

        try:
            ollama.list()
            return True

        except Exception:
            return False
