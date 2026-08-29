from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.agent import Agent
from app.schemas.agent import AgentCreate


def create_agent(db: Session, agent_in: AgentCreate) -> Agent:
    new_agent = Agent(
        name=agent_in.name,
        agent_type=agent_in.agent_type,
        token_balance=100.0,
        trust_score=50.0,
    )
    db.add(new_agent)
    db.commit()
    db.refresh(new_agent)
    return new_agent


def get_all_agents(db: Session, skip: int = 0, limit: int = 100) -> List[Agent]:
    return db.query(Agent).offset(skip).limit(limit).all()


def get_agent_by_id(db: Session, agent_id: int) -> Optional[Agent]:
    return db.query(Agent).filter(Agent.id == agent_id).first()
