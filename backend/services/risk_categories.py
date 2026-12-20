import math


RISK_THRESHOLDS = {
    "high": {"minimum": 0.75, "maximum": 1.0, "label": "High Risk"},
    "medium": {"minimum": 0.5, "maximum": 0.75, "label": "Medium Risk"},
    "low": {"minimum": 0.25, "maximum": 0.5, "label": "Low Risk"},
    "no_significant_risk": {
        "minimum": 0.0,
        "maximum": 0.25,
        "label": "No Significant Risk",
    },
}


def classify_probability(probability):
    if isinstance(probability, bool):
        return "unknown"
    try:
        value = float(probability)
    except (TypeError, ValueError):
        return "unknown"
    if not math.isfinite(value) or not 0 <= value <= 1:
        return "unknown"
    if value >= RISK_THRESHOLDS["high"]["minimum"]:
        return "high"
    if value >= RISK_THRESHOLDS["medium"]["minimum"]:
        return "medium"
    if value >= RISK_THRESHOLDS["low"]["minimum"]:
        return "low"
    return "no_significant_risk"
