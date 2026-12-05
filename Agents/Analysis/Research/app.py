from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, TEMPLATE_TOOLS


class ResearchAgent(Agent):
    name = "Research Agent"
    responsibility = "Researches technologies and solutions."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS
