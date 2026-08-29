from sqlalchemy import Column, Float, Integer, String
from app.database.database import Base


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, nullable=False)
    prediction = Column(String, nullable=False)
    actual_result = Column(String, nullable=True)
    contribution_score = Column(Float, default=0.0)
    token_reward = Column(Float, default=0.0)