from app.services.review_service import (
    determine_review_status,
    determine_fields_review_status
)


# Helper for creating simulated field data.
def make_field(
    value,
    validation_status="valid",
    confidence_level="high",
    review_recommended=False,
    validation_message=None
):
    return {
        "value": value,
        "confidence": 0.99 if value is not None else None,
        "status": "extracted" if value is not None else "missing",
        "confidence_level": confidence_level,
        "review_recommended": review_recommended,
        "validation_status": validation_status,
        "validation_message": validation_message
    }


# 1. Valid field with high confidence.
result = determine_review_status(make_field("SANTOS"))

assert result["review_status"] == "ready_for_review"
assert result["review_message"] is None


# 2. Missing field.
result = determine_review_status(make_field(None))

assert result["review_status"] == "needs_review"
assert result["review_message"] == "Field is missing."


# 3. Invalid field.
result = determine_review_status(
    make_field(
        "12345",
        validation_status="needs_review",
        validation_message="PCN must contain exactly 16 digits."
    )
)

assert result["review_status"] == "needs_review"
assert result["review_message"] == "PCN must contain exactly 16 digits."


# 4. Medium-confidence field.
result = determine_review_status(
    make_field(
        "SANTOS",
        confidence_level="medium",
        review_recommended=True
    )
)

assert result["review_status"] == "needs_review"


# 5. Low-confidence field.
result = determine_review_status(
    make_field(
        "SANTOS",
        confidence_level="low",
        review_recommended=True
    )
)

assert result["review_status"] == "needs_review"


# 6. Test multiple fields together.
sample_fields = {
    "last_name": make_field("SANTOS"),
    "given_name": make_field("JUAN"),
    "pcn": make_field(None)
}

results = determine_fields_review_status(sample_fields)

assert results["last_name"]["review_status"] == "ready_for_review"
assert results["given_name"]["review_status"] == "ready_for_review"
assert results["pcn"]["review_status"] == "needs_review"


print("SUCCESS: All review service tests passed!")