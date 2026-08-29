from sqlalchemy import Column, Float, Integer, String
from app.database.database import Base


class Agent(Base):
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    agent_type = Column(String, nullable=False)
    token_balance = Column(Float, default=100.0)
    trust_score = Column(Float, default=50.0)