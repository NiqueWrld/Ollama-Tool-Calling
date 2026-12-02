
import json
import subprocess

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class OllamaClient:

    def __init__(self, model):
        if not model:
            raise ValueError("An Ollama model must be provided.")

        self.model = model

    def _post(self, endpoint, payload):

        request = Request(
            f"http://localhost:11434/api/{endpoint}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))

    @staticmethod
    def list_models():

        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True,
                check=True,
            )

            models = []

            for line in result.stdout.strip().splitlines()[1:]:
                name = line.split()[0].strip() if line.strip() else ""

                if name:
                    models.append(name)

            return models

        except (subprocess.CalledProcessError, FileNotFoundError):
            return []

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
            response = self._post("chat", {
                "model": self.model,
                "messages": messages,
                "stream": False,
            })

            return response["message"]["content"]

        except (HTTPError, URLError, json.JSONDecodeError,
                KeyError, TimeoutError) as e:

            return f"Ollama connection error: {str(e)}"

    def chat_with_messages(self, messages, tools=None):

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        if tools:
            payload["tools"] = tools

        try:
            return self._post("chat", payload)

        except (HTTPError, URLError, json.JSONDecodeError,
                KeyError, TimeoutError) as e:

            return {"error": f"Ollama connection error: {str(e)}"}

    def chat_with_messages_stream(self, messages, tools=None):

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }

        if tools:
            payload["tools"] = tools

        request = Request(
            "http://localhost:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=120) as response:

                for line in response:

                    if not line.strip():
                        continue

                    chunk = json.loads(line.decode("utf-8"))

                    yield chunk

                    if chunk.get("done"):
                        break

        except (HTTPError, URLError, json.JSONDecodeError,
                TimeoutError) as e:

            yield {"error": f"Ollama connection error: {str(e)}"}

    def generate(self, prompt):

        try:
            response = self._post("generate", {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
            })

            return response["response"]

        except (HTTPError, URLError, json.JSONDecodeError,
                KeyError, TimeoutError) as e:

            return f"Ollama error: {str(e)}"

    def is_connected(self):

        try:
            with urlopen(
                "http://localhost:11434/api/tags",
                timeout=5
            ):
                return True

        except (HTTPError, URLError, TimeoutError):
            return False
