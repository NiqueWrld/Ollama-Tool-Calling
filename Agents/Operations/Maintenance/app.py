from Agents.base_agent import Agent
from Agents.Shared.Tools import GIT_WRITE_TOOLS, READ_TOOLS, RUN_TOOLS, WRITE_TOOLS


class MaintenanceAgent(Agent):
    name = "Maintenance Agent"
    responsibility = "Investigates bugs and proposes fixes."
    tool_names = READ_TOOLS + WRITE_TOOLS + RUN_TOOLS + GIT_WRITE_TOOLS
