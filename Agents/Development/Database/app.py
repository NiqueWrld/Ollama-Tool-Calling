from Agents.base_agent import Agent
from Agents.Shared.Tools import GIT_WRITE_TOOLS, READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS


class DatabaseEngineerAgent(Agent):
    name = "Database Engineer"
    responsibility = "Designs schemas and manages migrations."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS + GIT_WRITE_TOOLS
