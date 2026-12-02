import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


class GeminiClient:

    def __init__(self, model, api_key=None):

        self.model = model
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")

        self.client = genai.Client(api_key=self.api_key)

    @staticmethod
    def list_models(api_key=None):

        try:
            key = api_key or os.getenv("GEMINI_API_KEY")

            if not key:
                raise ValueError("GEMINI_API_KEY not found")

            client = genai.Client(api_key=key)

            models = []

            for model in client.models.list():
                if model.name:
                    models.append(model.name.replace("models/", ""))

            return models

        except Exception:
            return []

    def chat(self, message, system_prompt=None):

        try:
            config = types.GenerateContentConfig(
                system_instruction=system_prompt
            ) if system_prompt else None

            response = self.client.models.generate_content(
                model=self.model,
                contents=message,
                config=config
            )

            return response.text or ""

        except Exception as e:
            return f"Gemini connection error: {str(e)}"

    def chat_with_messages(self, messages, tools=None):

        try:
            system_prompt = None
            contents = []

            for msg in messages:

                role = msg.get("role")
                content = msg.get("content", "")

                if role == "system":
                    system_prompt = content
                    continue

                gemini_role = "model" if role == "assistant" else "user"

                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": content}]
                })

            config = types.GenerateContentConfig(
                system_instruction=system_prompt
            ) if system_prompt else None

            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config
            )

            return {
                "message": {
                    "role": "assistant",
                    "content": response.text or ""
                }
            }

        except Exception as e:
            return {"error": f"Gemini connection error: {str(e)}"}

    def chat_with_messages_stream(self, messages, tools=None):

        try:
            system_prompt = None
            contents = []

            for msg in messages:

                role = msg.get("role")
                content = msg.get("content", "")

                if role == "system":
                    system_prompt = content
                    continue

                gemini_role = "model" if role == "assistant" else "user"

                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": content}]
                })

            config = types.GenerateContentConfig(
                system_instruction=system_prompt
            ) if system_prompt else None

            stream = self.client.models.generate_content_stream(
                model=self.model,
                contents=contents,
                config=config
            )

            for chunk in stream:
                yield {
                    "message": {
                        "role": "assistant",
                        "content": chunk.text or ""
                    },
                    "done": False
                }

            yield {"done": True}

        except Exception as e:
            yield {"error": f"Gemini connection error: {str(e)}"}

    def generate(self, prompt):

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )

            return response.text or ""

        except Exception as e:
            return f"Gemini error: {str(e)}"

    def is_connected(self):

        try:
            self.client.models.list()
            return True

        except Exception:
            return False