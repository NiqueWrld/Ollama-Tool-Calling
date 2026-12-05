from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS


class QAEngineerAgent(Agent):
    name = "QA Engineer"
    responsibility = "Tests functionality and identifies defects."
    tool_names = READ_TOOLS + RUN_TOOLS
