from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.schemas.decision import (
    DecisionCreate,
    DecisionVerify,
    DecisionResponse,
    DecisionVerifyResponse,
)
import app.services.decision_service as decision_service

router = APIRouter(prefix="/decisions", tags=["Decisions"])


@router.post("", response_model=DecisionResponse, status_code=status.HTTP_201_CREATED)
def create_decision(decision_in: DecisionCreate, db: Session = Depends(get_db)):
    return decision_service.create_decision(db=db, decision_in=decision_in)


@router.post("/{decision_id}/verify", response_model=DecisionVerifyResponse)
def verify_decision(
    decision_id: int,
    verify_in: DecisionVerify,
    db: Session = Depends(get_db),
):
    return decision_service.verify_decision(
        db=db,
        decision_id=decision_id,
        verify_in=verify_in,
    )


@router.get("", response_model=List[DecisionResponse])
def get_decisions(db: Session = Depends(get_db)):
    return decision_service.get_all_decisions(db=db)


@router.get("/{decision_id}", response_model=DecisionResponse)
def get_decision(decision_id: int, db: Session = Depends(get_db)):
    decision = decision_service.get_decision_by_id(db=db, decision_id=decision_id)
    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision with ID {decision_id} not found",
        )
    return decision
