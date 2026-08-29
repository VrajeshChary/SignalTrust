from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.agent import Agent
from app.models.decision import Decision
from app.schemas.decision import DecisionCreate, DecisionVerify
import app.services.token_service as token_service


def create_decision(db: Session, decision_in: DecisionCreate) -> Decision:
    agent = db.query(Agent).filter(Agent.name == decision_in.agent_name).first()
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{decision_in.agent_name}' not found. Please create the agent first.",
        )

    new_decision = Decision(
        agent_name=decision_in.agent_name,
        prediction=decision_in.prediction.strip(),
        actual_result=None,
        contribution_score=decision_in.contribution_score,
        token_reward=0.0,
    )
    db.add(new_decision)
    db.commit()
    db.refresh(new_decision)
    return new_decision


def verify_decision(db: Session, decision_id: int, verify_in: DecisionVerify) -> dict:
    decision = db.query(Decision).filter(Decision.id == decision_id).first()
    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision with ID {decision_id} not found",
        )

    actual_res_clean = verify_in.actual_result.strip()
    prediction_correct = (decision.prediction.strip().upper() == actual_res_clean.upper())

    token_change = token_service.calculate_token_reward(
        contribution_score=decision.contribution_score,
        prediction_correct=prediction_correct,
    )

    decision.actual_result = actual_res_clean
    decision.token_reward = token_change

    agent = db.query(Agent).filter(Agent.name == decision.agent_name).first()
    agent_balance = None
    agent_trust = None

    if agent:
        agent_balance = token_service.update_agent_tokens(
            agent=agent,
            token_change=token_change,
        )
        agent_trust = token_service.update_trust_score(
            agent=agent,
            contribution_score=decision.contribution_score,
            prediction_correct=prediction_correct,
        )
        db.add(agent)

    db.add(decision)
    db.commit()
    db.refresh(decision)
    if agent:
        db.refresh(agent)

    outcome_text = "CORRECT" if prediction_correct else "INCORRECT"
    reward_text = f"+{token_change}" if token_change >= 0 else f"{token_change}"

    return {
        "decision": decision,
        "prediction_correct": prediction_correct,
        "token_change": token_change,
        "agent_token_balance": agent_balance,
        "agent_trust_score": agent_trust,
        "message": f"Decision #{decision_id} verified as {outcome_text}. Token adjustment: {reward_text} tokens.",
    }


def get_all_decisions(db: Session, skip: int = 0, limit: int = 100) -> List[Decision]:
    return db.query(Decision).offset(skip).limit(limit).all()


def get_decision_by_id(db: Session, decision_id: int) -> Optional[Decision]:
    return db.query(Decision).filter(Decision.id == decision_id).first()
