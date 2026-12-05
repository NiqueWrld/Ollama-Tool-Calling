from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS


class BusinessAnalystAgent(Agent):
    name = "Business Analyst"
    responsibility = "Analyzes requirements and creates user stories."
    tool_names = READ_TOOLS
