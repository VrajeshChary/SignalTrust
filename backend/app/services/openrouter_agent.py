import json
import os
import re
from typing import Any, Dict, Optional
import requests
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")


def _get_api_key() -> Optional[str]:
    key = os.getenv("OPENROUTER_API_KEY")
    if not key or key.strip() == "your_key_here":
        return None
    return key.strip()


def _parse_llm_json(content: str) -> Dict[str, Any]:
    """Extract and parse JSON object from LLM response text."""
    clean_text = content.strip()
    # Remove markdown code block fences if present
    if clean_text.startswith("```"):
        clean_text = re.sub(r"^```(?:json)?\s*", "", clean_text, flags=re.IGNORECASE)
        clean_text = re.sub(r"\s*```$", "", clean_text)
    
    # Extract json substring if there is surrounding text
    json_match = re.search(r"\{.*\}", clean_text, re.DOTALL)
    if json_match:
        clean_text = json_match.group(0)

    return json.loads(clean_text)


def analyze_transaction(
    transaction_data: Dict[str, Any],
    api_key: Optional[str] = None,
    model: str = DEFAULT_MODEL,
) -> Dict[str, Any]:
    """
    Analyzes transaction information using OpenRouter AI to detect potential fraud.
    
    Parameters:
        transaction_data: Dict containing transaction details (e.g. amount, location, device_new, login_time).
        api_key: Optional API key override. If not passed, reads OPENROUTER_API_KEY from environment.
        model: OpenRouter model to query (defaults to meta-llama/llama-3.3-70b-instruct).

    Returns:
        Dict:
            - agent_name: "OpenRouterFraudAgent"
            - prediction: "FRAUD" | "SAFE"
            - value: float (0.0 to 1.0 confidence score)
            - reasoning: str
    """
    key = api_key or _get_api_key()

    if not key:
        # If API key is not configured, perform a heuristic baseline analysis so it does not crash
        amount = float(transaction_data.get("amount", 0))
        is_new_device = bool(transaction_data.get("device_new", False))
        login_time = str(transaction_data.get("login_time", "")).upper()
        is_night = any(t in login_time for t in ["1 AM", "2 AM", "3 AM", "4 AM", "NIGHT", "MIDNIGHT"])

        risk_score = 0.2
        reasons = []
        if amount >= 25000:
            risk_score += 0.35
            reasons.append(f"high transaction amount (${amount:,.2f})")
        if is_new_device:
            risk_score += 0.25
            reasons.append("unrecognized new device")
        if is_night:
            risk_score += 0.20
            reasons.append(f"unusual transaction time ({login_time})")

        risk_score = min(0.95, round(risk_score, 2))
        pred = "FRAUD" if risk_score >= 0.5 else "SAFE"
        reason_text = " (OPENROUTER_API_KEY not configured: local heuristic fallback: " + ", ".join(reasons) + ")" if reasons else " (OPENROUTER_API_KEY not configured: normal parameters)"

        return {
            "agent_name": "OpenRouterFraudAgent",
            "prediction": pred,
            "value": risk_score,
            "reasoning": f"Transaction classified as {pred} with risk score {risk_score}{reason_text}",
        }

    system_prompt = (
        "You are OpenRouterFraudAgent, an expert AI financial fraud analyst.\n"
        "Analyze the provided transaction telemetry and determine if it represents FRAUD or SAFE.\n"
        "You must respond ONLY with a valid JSON object with the following exact keys:\n"
        "{\n"
        '  "prediction": "FRAUD" or "SAFE",\n'
        '  "confidence": <float between 0.00 and 1.00 representing fraud risk probability>,\n'
        '  "reasoning": "<concise 1-2 sentence explanation of your decision>"\n'
        "}\n"
        "Do not include any text outside the JSON object."
    )

    user_prompt = (
        f"Transaction Details:\n"
        f"{json.dumps(transaction_data, indent=2)}\n\n"
        "Assess risk and return JSON."
    )

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/SignalTrust/SignalTrust",
        "X-Title": "SignalTrust Multi-Agent Consensus",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 250,
    }

    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=20.0)
        response.raise_for_status()
        resp_json = response.json()
        
        choices = resp_json.get("choices", [])
        if not choices:
            raise ValueError("No choices returned in OpenRouter response")

        content = choices[0].get("message", {}).get("content", "")
        parsed = _parse_llm_json(content)

        prediction_raw = str(parsed.get("prediction", "SAFE")).strip().upper()
        prediction = "FRAUD" if "FRAUD" in prediction_raw else "SAFE"
        confidence_val = float(parsed.get("confidence", 0.5))
        confidence = max(0.0, min(1.0, round(confidence_val, 4)))
        reasoning = str(parsed.get("reasoning", "Analysis completed by OpenRouter LLM agent.")).strip()

        return {
            "agent_name": "OpenRouterFraudAgent",
            "prediction": prediction,
            "value": confidence,
            "reasoning": reasoning,
        }

    except Exception as e:
        # Fallback with error details captured in reasoning
        return {
            "agent_name": "OpenRouterFraudAgent",
            "prediction": "FRAUD" if transaction_data.get("amount", 0) >= 20000 else "SAFE",
            "value": 0.85 if transaction_data.get("amount", 0) >= 20000 else 0.20,
            "reasoning": f"OpenRouter API request encountered error: {str(e)}. Fallback risk estimate applied.",
        }
