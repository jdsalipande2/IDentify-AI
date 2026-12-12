def determine_review_status(field_data: dict) -> dict:
    """Determine whether an extracted field needs manual review."""

    # Missing fields always require manual review.
    effective_value = field_data.get("corrected_value")

    if effective_value is None:
        effective_value = field_data.get("value")

    if effective_value is None or not effective_value.strip():

        return {
            "review_status": "needs_review",
            "review_message": "Field is missing."
        }

    # Invalid values require manual review.
    if field_data["validation_status"] != "valid":
        return {
            "review_status": "needs_review",
            "review_message": field_data.get("validation_message")
                or "Field failed validation."
        }

    # Medium or low OCR confidence requires manual review.
    if field_data["review_recommended"]:
        return {
            "review_status": "needs_review",
            "review_message": "OCR confidence is below the recommended threshold."
        }

    # All initial automated checks passed.
    return {
        "review_status": "ready_for_review",
        "review_message": None
    }


def determine_fields_review_status(extracted_fields: dict) -> dict:
    """Determine review status for every field in a person record."""

    return {
        field_name: {
            **field_data,
            **determine_review_status(field_data)
        }
        for field_name, field_data in extracted_fields.items()
    }