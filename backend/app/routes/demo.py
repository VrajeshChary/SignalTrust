from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.schemas.demo import DemoScenarioSummary, DemoResetResponse
from app.schemas.agent import AgentResponse
import app.services.demo_service as demo_service

router = APIRouter(prefix="/demo", tags=["Demo"])


@router.get("/scenarios", response_model=List[DemoScenarioSummary], status_code=status.HTTP_200_OK)
def get_scenarios():
    return demo_service.list_demo_scenarios()


@router.post("/reset", response_model=DemoResetResponse, status_code=status.HTTP_200_OK)
def reset_demo_agents(db: Session = Depends(get_db)):
    agents, cleared_count = demo_service.reset_demo_agents(db=db)
    return {
        "message": "Demo AI agents have been reset to default starting balance (100) and trust score (50).",
        "reset_agents": [AgentResponse.model_validate(a) for a in agents],
        "cleared_decision_count": cleared_count,
        "cleared_decisions_count": cleared_count,
    }
