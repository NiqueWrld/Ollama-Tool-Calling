import base64
import json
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

    @staticmethod
    def _tools(tools):
        """Convert Ollama/OpenAI-style tool definitions to a Gemini Tool."""
        if not tools:
            return None
        declarations = []
        for tool in tools:
            function = tool.get("function", tool)
            declarations.append(types.FunctionDeclaration(
                name=function["name"],
                description=function.get("description", ""),
                parameters_json_schema=function.get("parameters") or {"type": "object", "properties": {}},
            ))
        return [types.Tool(function_declarations=declarations)]

    def _request(self, messages, tools=None):
        """Turn Ollama-style messages into Gemini contents and config."""
        system_parts = []
        contents = []
        pending_responses = []

        def flush_tool_responses():
            if pending_responses:
                contents.append(types.Content(role="user", parts=list(pending_responses)))
                pending_responses.clear()

        for msg in messages:
            role = msg.get("role")
            content = msg.get("content") or ""

            if role == "system":
                if content:
                    system_parts.append(content)
                continue

            if role == "tool":
                pending_responses.append(types.Part.from_function_response(
                    name=msg.get("tool_name") or msg.get("name") or "tool",
                    response={"result": content},
                ))
                continue

            flush_tool_responses()
            parts = [types.Part(text=content)] if content else []
            if role == "assistant":
                for call in msg.get("tool_calls") or []:
                    function = call.get("function", {})
                    arguments = function.get("arguments") or {}
                    if isinstance(arguments, str):
                        try:
                            arguments = json.loads(arguments or "{}")
                        except json.JSONDecodeError:
                            arguments = {}
                    signature = call.get("thought_signature")
                    parts.append(types.Part(
                        function_call=types.FunctionCall(name=function.get("name", ""), args=arguments),
                        thought_signature=base64.b64decode(signature) if signature else None,
                    ))
            if parts:
                contents.append(types.Content(role="model" if role == "assistant" else "user", parts=parts))

        flush_tool_responses()

        config = types.GenerateContentConfig(
            system_instruction="\n\n".join(system_parts) or None,
            tools=self._tools(tools),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True) if tools else None,
        )
        return contents, config

    @staticmethod
    def _message(response):
        """Convert a Gemini response to an Ollama-style assistant message."""
        text = []
        tool_calls = []
        candidate = (response.candidates or [None])[0]
        for part in (candidate.content.parts if candidate and candidate.content else None) or []:
            if part.function_call:
                call = {"function": {"name": part.function_call.name,
                                     "arguments": dict(part.function_call.args or {})}}
                if part.thought_signature:
                    call["thought_signature"] = base64.b64encode(part.thought_signature).decode("ascii")
                tool_calls.append(call)
            elif part.text and not part.thought:
                text.append(part.text)
        message = {"role": "assistant", "content": "".join(text)}
        if tool_calls:
            message["tool_calls"] = tool_calls
        return message

    def chat_with_messages(self, messages, tools=None):

        try:
            contents, config = self._request(messages, tools)
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config
            )
            return {"message": self._message(response)}

        except Exception as e:
            return {"error": f"Gemini connection error: {str(e)}"}

    def chat_with_messages_stream(self, messages, tools=None):

        # Tool calls need the whole response, so with tools answer in one chunk.
        if tools:
            result = self.chat_with_messages(messages, tools)
            if "error" in result:
                yield result
                return
            yield {"message": result["message"], "done": False}
            yield {"done": True}
            return

        try:
            contents, config = self._request(messages)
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