from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS


class MobileDeveloperAgent(Agent):
    name = "Mobile Developer"
    responsibility = "Develops mobile applications."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS
