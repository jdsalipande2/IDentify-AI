from app.services.confidence_service import evaluate_confidence


# High confidence
result = evaluate_confidence(0.95)
assert result["confidence_level"] == "high"
assert result["review_recommended"] is False

# Medium confidence
result = evaluate_confidence(0.80)
assert result["confidence_level"] == "medium"
assert result["review_recommended"] is True

# Low confidence
result = evaluate_confidence(0.50)
assert result["confidence_level"] == "low"
assert result["review_recommended"] is True

# Missing confidence
result = evaluate_confidence(None)
assert result["confidence_level"] == "unavailable"
assert result["review_recommended"] is True

print("SUCCESS: All confidence evaluation tests passed!")