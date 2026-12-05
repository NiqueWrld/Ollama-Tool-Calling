from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS


class ProductOwnerAgent(Agent):
    name = "Product Owner"
    responsibility = "Prioritizes product features."
    tool_names = READ_TOOLS
