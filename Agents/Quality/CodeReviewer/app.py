from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, TEMPLATE_TOOLS


class CodeReviewerAgent(Agent):
    name = "Code Reviewer"
    responsibility = "Reviews code quality and standards."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS
