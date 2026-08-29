from typing import List, Optional
from pydantic import BaseModel


class SignalInput(BaseModel):
    name: str
    value: float
    prediction: Optional[str] = None


class AgentSettlementItem(BaseModel):
    name: str
    contribution: float
    tokens: str
    trust_change: str
    token_balance: float
    trust_score: float
    prediction_correct: bool


class SimulationRequest(BaseModel):
    signals: List[SignalInput]
    actual_result: str


class SimulationResponse(BaseModel):
    decision: str
    decision_score: float
    actual_result: str
    agents: List[AgentSettlementItem]
