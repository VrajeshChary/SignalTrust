from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.schemas.simulation import SimulationRequest, SimulationResponse
import app.services.settlement_service as settlement_service

router = APIRouter(prefix="/simulate", tags=["Simulation"])


@router.post("", response_model=SimulationResponse, status_code=status.HTTP_200_OK)
def run_simulation(
    simulation_in: SimulationRequest,
    db: Session = Depends(get_db),
):
    signals_data = [signal.model_dump() for signal in simulation_in.signals]
    return settlement_service.settle_signal_decision(
        signals=signals_data,
        actual_result=simulation_in.actual_result,
        db=db,
    )
