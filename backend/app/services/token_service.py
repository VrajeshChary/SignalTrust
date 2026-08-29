REWARD_MULTIPLIER = 20.0
PENALTY_MULTIPLIER = 15.0
TRUST_MULTIPLIER = 5.0


def calculate_token_reward(contribution_score: float, prediction_correct: bool) -> float:
    if prediction_correct:
        return round(contribution_score * REWARD_MULTIPLIER, 4)
    return round(-(contribution_score * PENALTY_MULTIPLIER), 4)


def update_agent_tokens(agent, token_change: float) -> float:
    new_balance = (agent.token_balance or 0.0) + token_change
    agent.token_balance = round(max(0.0, new_balance), 4)
    return agent.token_balance


def update_trust_score(agent, contribution_score: float, prediction_correct: bool) -> float:
    current = agent.trust_score if agent.trust_score is not None else 50.0
    delta = contribution_score * TRUST_MULTIPLIER
    new_score = current + delta if prediction_correct else current - delta
    agent.trust_score = round(max(0.0, min(100.0, new_score)), 2)
    return agent.trust_score
