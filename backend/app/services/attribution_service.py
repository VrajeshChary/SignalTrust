from typing import Any, Dict, List, Optional, Union


def simulate_decision(signals: List[Dict[str, Any]]) -> float:
    if not signals:
        return 0.0
    values = [float(s.get("value", 0.0)) for s in signals]
    return round(sum(values) / len(values), 4)


def calculate_contribution_scores(
    signals: List[Dict[str, Any]],
    actual_result: Optional[Union[str, bool, float]] = None,
) -> List[Dict[str, Any]]:
    if not signals:
        return []

    if len(signals) == 1:
        return [{"signal": signals[0].get("name", "Unknown"), "contribution_score": 1.0}]

    n = len(signals)

    # 1. Determine ground truth target / consensus outcome
    if actual_result is not None:
        target = str(actual_result).strip().upper()
    else:
        # Check if any signal contains embedded actual_result
        embedded_actual = next((s.get("actual_result") for s in signals if s.get("actual_result")), None)
        if embedded_actual is not None:
            target = str(embedded_actual).strip().upper()
        else:
            # Infer consensus from majority / average score
            avg_val = sum(float(s.get("value", 0.0)) for s in signals) / n
            target = "FRAUD" if avg_val >= 0.5 else "SAFE"

    target_is_fraud = (target == "FRAUD")

    # 2. Extract signal attributes
    names = [s.get("name", "Unknown") for s in signals]
    values = [float(s.get("value", 0.0)) for s in signals]
    predictions = []
    for i, s in enumerate(signals):
        pred = s.get("prediction")
        if pred:
            predictions.append(str(pred).strip().upper())
        else:
            predictions.append("FRAUD" if values[i] >= 0.5 else "SAFE")

    # 3. Compute directional correctness & useful confidence
    useful_confidences = []
    for i in range(n):
        val = values[i]
        pred = predictions[i]
        is_correct = (pred == target)

        if not is_correct:
            useful_confidences.append(0.0)
        else:
            if target_is_fraud:
                conf = max(0.0, val)
            else:
                conf = max(0.0, 1.0 - val)
            useful_confidences.append(conf)

    # 4. Measure marginal directional impact (leave-one-out improvement)
    v_all = sum(values) / n
    marginal_impacts = []
    for i in range(n):
        subset_vals = values[:i] + values[i + 1:]
        v_sub = sum(subset_vals) / len(subset_vals)
        if target_is_fraud:
            impact = max(0.0, v_all - v_sub)
        else:
            impact = max(0.0, v_sub - v_all)
        marginal_impacts.append(impact)

    # 5. Compute duplicate/sybil dilution factor
    bandwidth = 0.15  # similarity threshold window
    dilution_factors = []
    for i in range(n):
        if useful_confidences[i] == 0.0:
            dilution_factors.append(1.0)
            continue

        sim_sum = 0.0
        for j in range(n):
            if useful_confidences[j] > 0.0:
                dist = abs(values[i] - values[j])
                sim = max(0.0, 1.0 - (dist / bandwidth))
                sim_sum += sim
        dilution_factors.append(max(1.0, sim_sum))

    # 6. Raw useful contribution = (Useful Confidence * (1 + Marginal Impact Scaling)) / Dilution
    raw_scores = []
    for i in range(n):
        if useful_confidences[i] <= 0.0:
            raw_scores.append(0.0)
        else:
            conf = useful_confidences[i]
            impact_multiplier = 1.0 + (10.0 * marginal_impacts[i])
            score = (conf * impact_multiplier) / dilution_factors[i]
            raw_scores.append(score)

    # 7. Normalize scores
    total_raw = sum(raw_scores)
    if total_raw > 0:
        normalized_scores = [round(s / total_raw, 4) for s in raw_scores]
    else:
        normalized_scores = [round(1.0 / n, 4)] * n

    return [
        {
            "signal": names[i],
            "contribution_score": normalized_scores[i],
        }
        for i in range(n)
    ]
