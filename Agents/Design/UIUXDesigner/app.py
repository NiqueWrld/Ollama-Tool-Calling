from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, TEMPLATE_TOOLS


class UIUXDesignerAgent(Agent):
    name = "UI/UX Designer"
    responsibility = "Creates wireframes and UI specifications."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS
