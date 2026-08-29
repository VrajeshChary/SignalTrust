from pydantic import BaseModel, ConfigDict


class AgentCreate(BaseModel):
    name: str
    agent_type: str


class AgentResponse(BaseModel):
    id: int
    name: str
    agent_type: str
    token_balance: float
    trust_score: float

    model_config = ConfigDict(from_attributes=True)
