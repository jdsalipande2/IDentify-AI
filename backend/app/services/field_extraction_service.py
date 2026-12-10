from app.services.confidence_service import evaluate_confidence

def normalize_label(label: str) -> str:
    """Normalize a field label for matching."""

    return " ".join(label.strip().lower().split())


# Fields expected on the front of the Philippine National ID.
FRONT_FIELD_LABELS = {
    "pcn": ["pcn", "philSys card number"],
    "last_name": ["last name", "surname"],
    "given_name": ["first name", "given name"],
    "middle_name": ["middle name"],
    "date_of_birth": ["date of birth", "birth date", "dob"],
    "address": ["address", "residential address"],
}


# Fields expected on the back of the Philippine National ID.
BACK_FIELD_LABELS = {
    "date_of_issue": ["date of issue", "issued date"],
    "sex": ["sex", "gender"],
    "blood_type": ["blood type", "blood group"],
    "marital_status": ["marital status", "civil status"],
    "place_of_birth": ["place of birth", "birthplace"],
}


def extract_fields(ocr_results: list[dict], side: str) -> dict:
    """Extract structured fields from a specific side of an ID."""

    # Select the appropriate field definitions.
    if side == "front":
        field_labels = FRONT_FIELD_LABELS
    elif side == "back":
        field_labels = BACK_FIELD_LABELS
    else:
        raise ValueError("Side must be either 'front' or 'back'.")

    extracted_fields = {}

    # Initialize only the fields expected on this side.
    for field_name in field_labels:
        extracted_fields[field_name] = {
            "value": None,
            "confidence": None,
            "status": "missing",
            **evaluate_confidence(None)
        }

    # Process each recognized OCR line.
    for item in ocr_results:
        recognized_text = item["text"]
        confidence = item["confidence"]

        if ":" not in recognized_text:
            continue

        label, value = recognized_text.split(":", 1)

        normalized_label = normalize_label(label)
        cleaned_value = value.strip()

        if not cleaned_value:
            continue

        # Match the recognized label against the selected side's fields.
        for field_name, aliases in field_labels.items():
            normalized_aliases = [
                normalize_label(alias) for alias in aliases
            ]

            if normalized_label in normalized_aliases:
                confidence_result = evaluate_confidence(confidence)

                extracted_fields[field_name] = {
                    "value": cleaned_value,
                    "confidence": confidence,
                    "status": "extracted",
                    **confidence_result
                }
                break

    return extracted_fields