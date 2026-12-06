from Agents.base_agent import Agent
from Agents.Shared.Tools import GIT_WRITE_TOOLS, READ_TOOLS, RUN_TOOLS, WRITE_TOOLS


class AutomationTesterAgent(Agent):
    name = "Automation Tester"
    responsibility = "Writes and runs automated tests."
    tool_names = READ_TOOLS + WRITE_TOOLS + RUN_TOOLS + GIT_WRITE_TOOLS
