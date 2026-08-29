from typing import Any, Dict, List, Tuple
from sqlalchemy.orm import Session
from app.models.agent import Agent
from app.models.decision import Decision

PREDEFINED_AGENTS = [
    {
        "name": "OpenRouterFraudAgent",
        "agent_type": "llm_reasoning_sentinel",
        "reliability": "high",
        "description": "Contextual LLM fraud analyst reasoning across all transaction telemetry.",
    },
    {
        "name": "LocationRiskAgent",
        "agent_type": "geo_anomaly_sentinel",
        "reliability": "high",
        "description": "Geospatial velocity analysis and anomalous location detector.",
    },
    {
        "name": "DeviceRiskAgent",
        "agent_type": "device_fingerprint_sentinel",
        "reliability": "high",
        "description": "Hardware novelty, browser fingerprinting, and device trust analyzer.",
    },
    {
        "name": "SpendingPatternAgent",
        "agent_type": "spending_velocity_sentinel",
        "reliability": "high",
        "description": "High-value deviation and abnormal spending velocity analyzer.",
    },
]


def get_predefined_agents() -> List[Dict[str, str]]:
    return PREDEFINED_AGENTS


def reset_demo_agents(db: Session) -> Tuple[List[Agent], int]:
    # Delete all decision records
    cleared_count = db.query(Decision).count()
    db.query(Decision).delete(synchronize_session=False)

    # Delete non-demo agents to ensure clean state with only 4 official agents
    predefined_names = [meta["name"] for meta in PREDEFINED_AGENTS]
    db.query(Agent).filter(Agent.name.notin_(predefined_names)).delete(synchronize_session=False)

    reset_agents = []
    for meta in PREDEFINED_AGENTS:
        agent = db.query(Agent).filter(Agent.name == meta["name"]).first()
        if not agent:
            agent = Agent(
                name=meta["name"],
                agent_type=meta["agent_type"],
                token_balance=100.0,
                trust_score=50.0,
            )
            db.add(agent)
        else:
            agent.agent_type = meta["agent_type"]
            agent.token_balance = 100.0
            agent.trust_score = 50.0
            db.add(agent)
        reset_agents.append(agent)

    db.commit()
    for a in reset_agents:
        db.refresh(a)
    return reset_agents, cleared_count


def seed_demo_agents(db: Session) -> List[Agent]:
    agents, _ = reset_demo_agents(db)
    return agents


def generate_demo_scenario(scenario_type: str = "fraud_attack") -> Dict[str, Any]:
    if scenario_type == "duplicate_attack":
        actual_result = "FRAUD"
        signals = [
            {"name": "OpenRouterFraudAgent", "value": 0.92, "prediction": "FRAUD"},
            {"name": "LocationRiskAgent", "value": 0.85, "prediction": "FRAUD"},
            {"name": "DeviceRiskAgent", "value": 0.85, "prediction": "FRAUD"},
            {"name": "SpendingPatternAgent", "value": 0.88, "prediction": "FRAUD"},
        ]
        description = "Multi-agent fraud consensus test"

    elif scenario_type == "legit_traffic":
        actual_result = "SAFE"
        signals = [
            {"name": "OpenRouterFraudAgent", "value": 0.12, "prediction": "SAFE"},
            {"name": "LocationRiskAgent", "value": 0.15, "prediction": "SAFE"},
            {"name": "DeviceRiskAgent", "value": 0.15, "prediction": "SAFE"},
            {"name": "SpendingPatternAgent", "value": 0.10, "prediction": "SAFE"},
        ]
        description = "Normal user traffic simulation"

    elif scenario_type == "high_noise":
        actual_result = "FRAUD"
        signals = [
            {"name": "OpenRouterFraudAgent", "value": 0.90, "prediction": "FRAUD"},
            {"name": "LocationRiskAgent", "value": 0.85, "prediction": "FRAUD"},
            {"name": "DeviceRiskAgent", "value": 0.20, "prediction": "SAFE"},
            {"name": "SpendingPatternAgent", "value": 0.85, "prediction": "FRAUD"},
        ]
        description = "Divergent signal resolution test"

    else:
        actual_result = "FRAUD"
        signals = [
            {"name": "OpenRouterFraudAgent", "value": 0.95, "prediction": "FRAUD"},
            {"name": "LocationRiskAgent", "value": 0.85, "prediction": "FRAUD"},
            {"name": "DeviceRiskAgent", "value": 0.85, "prediction": "FRAUD"},
            {"name": "SpendingPatternAgent", "value": 0.90, "prediction": "FRAUD"},
        ]
        description = "Account takeover attack simulation"

    return {
        "name": scenario_type,
        "description": description,
        "actual_result": actual_result,
        "signals": signals,
    }


def list_demo_scenarios() -> List[Dict[str, Any]]:
    scenarios_meta = [
        ("fraud_attack", "Account takeover attack simulation"),
        ("duplicate_attack", "Multi-agent fraud consensus test"),
        ("legit_traffic", "Normal user traffic simulation"),
        ("high_noise", "Divergent signal resolution test"),
    ]
    return [
        {
            "name": name,
            "description": desc,
            "scenario": generate_demo_scenario(name),
        }
        for name, desc in scenarios_meta
    ]
