from typing import Any, Dict, List

SUSPICIOUS_KEYWORDS = {
    "UNKNOWN",
    "UNKNOWN_COUNTRY",
    "SUSPICIOUS",
    "ANONYMOUS",
    "PROXY",
    "VPN",
    "TOR",
    "TOR_EXIT_NODE",
    "OFFSHORE",
    "ABROAD",
    "UNVERIFIED",
    "LAGOS",
    "NULL",
    "NONE",
    "N/A",
}


def is_suspicious_location(loc_str: str) -> bool:
    if not loc_str or not loc_str.strip():
        return True
    cleaned = loc_str.strip().upper().replace("-", "_").replace(" ", "_")
    if cleaned in SUSPICIOUS_KEYWORDS:
        return True
    for kw in SUSPICIOUS_KEYWORDS:
        if kw in cleaned:
            return True
    return False


def analyze_location_risk(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    LocationRiskAgent: Assesses geographical risk, impossible travel, and anomalous location patterns.
    """
    raw_loc = str(transaction_data.get("location", "")).strip()
    raw_prev = str(transaction_data.get("previous_location", "")).strip()
    location = raw_loc.upper()
    previous_location = raw_prev.upper()

    reasons = []

    if is_suspicious_location(raw_loc):
        risk_score = 0.85
        reasons.append(f"Suspicious, unrecognized, or unverified location: {raw_loc or 'MISSING'}")
    elif previous_location and previous_location != location:
        risk_score = 0.75
        reasons.append(f"Potential impossible travel detected between {raw_prev} and {raw_loc}")
    else:
        risk_score = 0.15
        reasons.append(f"Standard verified geographical location: {raw_loc}")

    risk_score = min(1.0, max(0.0, round(risk_score, 2)))
    prediction = "FRAUD" if risk_score >= 0.5 else "SAFE"

    return {
        "name": "LocationRiskAgent",
        "value": risk_score,
        "prediction": prediction,
        "reasoning": "; ".join(reasons),
    }


def analyze_device_risk(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    DeviceRiskAgent: Assesses device novelty, unknown hardware fingerprint, and device trust.
    """
    device_new = transaction_data.get("device_new", False)
    if isinstance(device_new, str):
        device_new = device_new.strip().lower() in ("true", "1", "yes")
    else:
        device_new = bool(device_new)

    device_trust = float(transaction_data.get("device_trust", 0.8 if not device_new else 0.2))

    if device_new or device_trust < 0.4:
        risk_score = 0.85
        prediction = "FRAUD"
        reasoning = "Unrecognized or newly registered device with low trust profile"
    else:
        risk_score = 0.15
        prediction = "SAFE"
        reasoning = "Known trusted hardware fingerprint and established device profile"

    return {
        "name": "DeviceRiskAgent",
        "value": risk_score,
        "prediction": prediction,
        "reasoning": reasoning,
    }


def analyze_spending_pattern(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    SpendingPatternAgent: Assesses high transaction amounts and anomalous spending deviations.
    """
    amount = float(transaction_data.get("amount", 0.0))
    avg_amount = float(transaction_data.get("user_avg_amount", 500.0))

    risk_score = 0.1
    reasons = []

    if amount >= 50000:
        risk_score = 0.90
        reasons.append(f"Transaction amount (${amount:,.2f}) significantly exceeds high-risk threshold ($50,000)")
    elif amount >= 20000 or (avg_amount > 0 and amount >= avg_amount * 10):
        risk_score = 0.75
        reasons.append(f"Transaction amount (${amount:,.2f}) deviates strongly from baseline spending")
    elif amount >= 5000:
        risk_score = 0.40
        reasons.append(f"Moderate transaction amount (${amount:,.2f}) within acceptable deviation bounds")
    else:
        risk_score = 0.10
        reasons.append(f"Routine transaction amount (${amount:,.2f}) matching typical user pattern")

    risk_score = min(1.0, max(0.0, round(risk_score, 2)))
    prediction = "FRAUD" if risk_score >= 0.5 else "SAFE"

    return {
        "name": "SpendingPatternAgent",
        "value": risk_score,
        "prediction": prediction,
        "reasoning": "; ".join(reasons),
    }


def evaluate_risk_agents(transaction_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluates all 3 deterministic risk agents on transaction data."""
    return [
        analyze_location_risk(transaction_data),
        analyze_device_risk(transaction_data),
        analyze_spending_pattern(transaction_data),
    ]
