from typing import Optional
from pydantic import BaseModel, ConfigDict


class DecisionCreate(BaseModel):
    agent_name: str
    prediction: str
    contribution_score: float = 1.0


class DecisionVerify(BaseModel):
    actual_result: str


class DecisionResponse(BaseModel):
    id: int
    agent_name: str
    prediction: str
    actual_result: Optional[str] = None
    contribution_score: float
    token_reward: Optional[float] = 0.0

    model_config = ConfigDict(from_attributes=True)


class DecisionVerifyResponse(BaseModel):
    decision: DecisionResponse
    prediction_correct: bool
    token_change: float
    agent_token_balance: Optional[float] = None
    agent_trust_score: Optional[float] = None
    message: str
