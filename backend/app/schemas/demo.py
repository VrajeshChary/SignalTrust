from typing import Any, Dict, List
from pydantic import BaseModel
from app.schemas.agent import AgentResponse


class DemoScenarioSummary(BaseModel):
    name: str
    description: str
    scenario: Dict[str, Any]


class DemoResetResponse(BaseModel):
    message: str
    reset_agents: List[AgentResponse]
    cleared_decision_count: int = 0
    cleared_decisions_count: int = 0
