from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS


class ScrumMasterAgent(Agent):
    name = "Scrum Master"
    responsibility = "Plans sprints, stand-ups, and retrospectives."
    tool_names = READ_TOOLS
