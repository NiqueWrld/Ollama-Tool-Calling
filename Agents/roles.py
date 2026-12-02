from dataclasses import dataclass

from .automation_tester_agent import AutomationTesterAgent
from .Development.Backend.app import BackendDeveloperAgent
from .business_analyst_agent import BusinessAnalystAgent
from .code_reviewer_agent import CodeReviewerAgent
from .Development.Database.app import DatabaseEngineerAgent
from .devops_engineer_agent import DevOpsEngineerAgent
from .Documentation import DocumentationAgent
from .Development.Frontend.app import FrontendDeveloperAgent
from .maintenance_agent import MaintenanceAgent
from .mobile_developer_agent import MobileDeveloperAgent
from .product_owner_agent import ProductOwnerAgent
from .qa_engineer_agent import QAEngineerAgent
from .research_agent import ResearchAgent
from .Management.ScrumMaster import ScrumMasterAgent
from .security_engineer_agent import SecurityEngineerAgent
from .system_architect_agent import SystemArchitectAgent
from .ui_ux_designer_agent import UIUXDesignerAgent


@dataclass(frozen=True)
class AgentRole:
    name: str
    responsibility: str


SPECIALIST_AGENTS = (
    ScrumMasterAgent,
    ProductOwnerAgent,
    BusinessAnalystAgent,
    SystemArchitectAgent,
    UIUXDesignerAgent,
    FrontendDeveloperAgent,
    BackendDeveloperAgent,
    DatabaseEngineerAgent,
    MobileDeveloperAgent,
    QAEngineerAgent,
    AutomationTesterAgent,
    SecurityEngineerAgent,
    DevOpsEngineerAgent,
    DocumentationAgent,
    CodeReviewerAgent,
    MaintenanceAgent,
    ResearchAgent,
)

SPECIALIST_ROLES = tuple(
    AgentRole(agent.name, agent.responsibility) for agent in SPECIALIST_AGENTS
)

AGENT_ROLES = (
    AgentRole("Project Manager", "Coordinates agents and assigns tasks."),
    *SPECIALIST_ROLES,
)
