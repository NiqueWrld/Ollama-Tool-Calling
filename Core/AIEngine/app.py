
from Clients.Ollama import OllamaClient
from Clients.Gemini import GeminiClient

class AIEngine:

    # Select AI provider: "ollama" or "gemini"
    PROVIDER = "ollama"

    # Agent model assignments
    AGENT_MODELS = {
        "project_manager": {
            "ollama": "qwen3:4b",
            "gemini": "gemini-2.5-flash"
        },

        "documentation": {
            "ollama": "qwen2.5-coder:latest",
            "gemini": "gemini-2.5-flash"
        },

        "developer": {
            "ollama": "qwen2.5-coder:latest",
            "gemini": "gemini-2.5-pro"
        }
    }

    def __init__(self):

        self.provider = self.PROVIDER.lower()
        self.clients = {}

        if self.provider not in ["ollama", "gemini"]:
            raise ValueError("Invalid AI provider.")

    def get_client(self, agent_name):

        if agent_name not in self.AGENT_MODELS:
            raise ValueError(
                f"No model configuration for agent: {agent_name}"
            )

        if agent_name not in self.clients:

            model = self.AGENT_MODELS[agent_name][self.provider]

            if self.provider == "ollama":
                client = OllamaClient(model=model)

            else:
                client = GeminiClient(model=model)

            self.clients[agent_name] = client

        return self.clients[agent_name]

    def get_models(self):

        if self.provider == "ollama":
            return OllamaClient.list_models()

        return GeminiClient.list_models()

    def is_connected(self):

        try:
            return self.get_client(
                next(iter(self.AGENT_MODELS))
            ).is_connected()

        except Exception:
            return False

    def get_configuration(self):

        return {
            "provider": self.provider,
            "agents": {
                name: config[self.provider]
                for name, config in self.AGENT_MODELS.items()
            }
        }
