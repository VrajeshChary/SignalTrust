from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.schemas.simulation import AgentSettlementItem


class AIAnalyzeRequest(BaseModel):
    transaction: Dict[str, Any]
    actual_result: Optional[str] = None


class AIAgentResult(BaseModel):
    agent_name: str
    prediction: str
    value: float
    reasoning: str


class DecisionSummary(BaseModel):
    outcome: str
    consensus_score: float
    actual_result: str


class TokenUpdateSummary(BaseModel):
    tokens_change: str
    new_balance: float


class TrustUpdateSummary(BaseModel):
    trust_change: str
    new_trust_score: float


class AIAnalyzeResponse(BaseModel):
    ai_agent_result: AIAgentResult
    decision: DecisionSummary
    token_update: TokenUpdateSummary
    trust_update: TrustUpdateSummary
    agents: Optional[List[AgentSettlementItem]] = None
    signals_evaluated: Optional[List[Dict[str, Any]]] = None
