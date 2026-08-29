from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.schemas.ai_analyze import AIAnalyzeRequest, AIAnalyzeResponse
from app.services import openrouter_agent, risk_agents, settlement_service

router = APIRouter(tags=["AI Agent"])


@router.post("/ai-analyze", response_model=AIAnalyzeResponse, status_code=status.HTTP_200_OK)
def ai_analyze_transaction(
    request_in: AIAnalyzeRequest,
    db: Session = Depends(get_db),
):
    tx = request_in.transaction

    # 1. Analyze transaction via OpenRouter AI Agent
    ai_result = openrouter_agent.analyze_transaction(tx)
    llm_signal = {
        "name": ai_result.get("agent_name", "OpenRouterFraudAgent"),
        "value": float(ai_result.get("value", 0.5)),
        "prediction": str(ai_result.get("prediction", "SAFE")).upper(),
    }

    # 2. Analyze transaction via deterministic Risk Agents
    risk_evals = risk_agents.evaluate_risk_agents(tx)
    risk_signals = [
        {
            "name": str(r.get("name")),
            "value": float(r.get("value", 0.5)),
            "prediction": str(r.get("prediction", "SAFE")).upper(),
        }
        for r in risk_evals
    ]

    # 3. Combine all 4 signals
    combined_signals = [llm_signal, *risk_signals]

    # 4. Determine ground truth target
    actual = request_in.actual_result or llm_signal["prediction"]

    # 5. Settle decisions, Shapley attribution, and tokenomics across all 4 agents
    settlement = settlement_service.settle_signal_decision(
        signals=combined_signals,
        actual_result=actual,
        db=db,
    )

    all_agents_settlement = settlement.get("agents", [])
    # Find OpenRouter agent settlement item for main summary fields
    llm_agent_settlement = next(
        (a for a in all_agents_settlement if a.get("name") == "OpenRouterFraudAgent"),
        all_agents_settlement[0] if all_agents_settlement else {}
    )

    all_evaluated_signals = [
        {
            "name": "OpenRouterFraudAgent",
            "prediction": ai_result.get("prediction", "SAFE"),
            "value": float(ai_result.get("value", 0.5)),
            "reasoning": ai_result.get("reasoning", ""),
        },
        *risk_evals,
    ]

    return {
        "ai_agent_result": {
            "agent_name": ai_result.get("agent_name", "OpenRouterFraudAgent"),
            "prediction": ai_result.get("prediction", "SAFE"),
            "value": float(ai_result.get("value", 0.5)),
            "reasoning": ai_result.get("reasoning", ""),
        },
        "decision": {
            "outcome": settlement.get("decision", llm_signal["prediction"]),
            "consensus_score": float(settlement.get("decision_score", llm_signal["value"])),
            "actual_result": settlement.get("actual_result", actual),
        },
        "token_update": {
            "tokens_change": str(llm_agent_settlement.get("tokens", "+0.0")),
            "new_balance": float(llm_agent_settlement.get("token_balance", 100.0)),
        },
        "trust_update": {
            "trust_change": str(llm_agent_settlement.get("trust_change", "+0.0")),
            "new_trust_score": float(llm_agent_settlement.get("trust_score", 50.0)),
        },
        "agents": all_agents_settlement,
        "signals_evaluated": all_evaluated_signals,
    }
