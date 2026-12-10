def evaluate_confidence(confidence: float | None) -> dict:
    """Evaluate OCR confidence and determine whether manual review is recommended."""

    if confidence is None:
        return {
            "confidence_level": "unavailable",
            "review_recommended": True
        }

    if confidence >= 0.90:
        return {
            "confidence_level": "high",
            "review_recommended": False
        }

    elif confidence >= 0.70:
        return {
            "confidence_level": "medium",
            "review_recommended": True
        }

    return {
        "confidence_level": "low",
        "review_recommended": True
    }