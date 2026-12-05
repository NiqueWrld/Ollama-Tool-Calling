from dataclasses import dataclass

from .Quality.AutomationTester import AutomationTesterAgent
from .Development.Backend import BackendDeveloperAgent
from .Analysis.BusinessAnalyst import BusinessAnalystAgent
from .Quality.CodeReviewer import CodeReviewerAgent
from .Development.Database import DatabaseEngineerAgent
from .Operations.DevOpsEngineer import DevOpsEngineerAgent
from .Documentation import DocumentationAgent
from .Development.Frontend import FrontendDeveloperAgent
from .Operations.Maintenance import MaintenanceAgent
from .Development.Mobile import MobileDeveloperAgent
from .Management.ProductOwner import ProductOwnerAgent
from .Quality.QAEngineer import QAEngineerAgent
from .Analysis.Research import ResearchAgent
from .Management.ScrumMaster import ScrumMasterAgent
from .Security.SecurityEngineer import SecurityEngineerAgent
from .Architecture.SystemArchitect import SystemArchitectAgent
from .Design.UIUXDesigner import UIUXDesignerAgent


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
