from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, TEMPLATE_TOOLS

class SystemArchitectAgent(Agent):
    name = "System Architect"
    responsibility = "Designs system architecture."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS
