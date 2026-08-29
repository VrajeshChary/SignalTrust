from typing import Any, Dict, List, Optional, Union
from sqlalchemy.orm import Session
from app.models.agent import Agent
from app.models.decision import Decision
from app.services import attribution_service, token_service


def settle_signal_decision(
    signals: List[Dict[str, Any]],
    actual_result: Union[str, bool, float],
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not signals:
        return {
            "decision": "SAFE",
            "decision_score": 0.0,
            "actual_result": str(actual_result),
            "agents": [],
        }

    score = attribution_service.simulate_decision(signals)
    decision = "FRAUD" if score >= 0.5 else "SAFE"
    actual_str = str(actual_result).strip().upper()

    contributions = attribution_service.calculate_contribution_scores(signals)
    contrib_map = {item["signal"]: item["contribution_score"] for item in contributions}

    agents_settlement = []

    for s in signals:
        name = s.get("name", "Unknown")
        val = float(s.get("value", 0.0))
        pred = s.get("prediction") or ("FRAUD" if val >= 0.5 else "SAFE")
        is_correct = pred.strip().upper() == actual_str

        contrib = contrib_map.get(name, 0.0)
        token_change = token_service.calculate_token_reward(contrib, is_correct)

        agent = None
        if db:
            agent = db.query(Agent).filter(Agent.name == name).first()
            if not agent:
                agent = Agent(name=name, agent_type="signal_agent", token_balance=100.0, trust_score=50.0)
                db.add(agent)
                db.flush()

        initial_trust = agent.trust_score if agent else 50.0

        if agent:
            new_balance = token_service.update_agent_tokens(agent, token_change)
            new_trust = token_service.update_trust_score(agent, contrib, is_correct)
            trust_delta = round(new_trust - initial_trust, 2)
            db.add(agent)

            db.add(Decision(
                agent_name=name,
                prediction=pred,
                actual_result=str(actual_result),
                contribution_score=contrib,
                token_reward=token_change,
            ))
        else:
            sim_agent = Agent(name=name, agent_type="signal_agent", token_balance=100.0, trust_score=50.0)
            new_balance = token_service.update_agent_tokens(sim_agent, token_change)
            new_trust = token_service.update_trust_score(sim_agent, contrib, is_correct)
            trust_delta = round(new_trust - 50.0, 2)

        agents_settlement.append({
            "name": name,
            "contribution": contrib,
            "tokens": f"+{token_change}" if token_change >= 0 else f"{token_change}",
            "trust_change": f"+{trust_delta}" if trust_delta >= 0 else f"{trust_delta}",
            "token_balance": new_balance,
            "trust_score": new_trust,
            "prediction_correct": is_correct,
        })

    if db:
        db.commit()

    return {
        "decision": decision,
        "decision_score": score,
        "actual_result": str(actual_result),
        "agents": agents_settlement,
    }
