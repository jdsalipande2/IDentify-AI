from app.services.field_storage_service import get_extracted_fields
from app.services.record_service import (
    get_record,
    update_record_status
)


REQUIRED_FIELDS = {
    "pcn",
    "last_name",
    "given_name",
    "middle_name",
    "date_of_birth",
    "address",
    "date_of_issue",
    "sex",
    "blood_type",
    "marital_status",
    "place_of_birth"
}


def evaluate_record_review(record_id: str) -> dict:
    """Evaluate whether all required fields are valid and verified."""

    record = get_record(record_id)

    if record is None:
        raise ValueError("Person record not found.")

    fields = get_extracted_fields(record_id)

    missing_fields = []
    invalid_fields = []
    unverified_fields = []
    not_applicable_fields = []

    verified_count = 0
    not_applicable_count = 0

    for field_name in REQUIRED_FIELDS:
        field = fields.get(field_name)

        if field is None:
            missing_fields.append(field_name)
            continue

        # Check whether the user explicitly marked this field
        # as not applicable.
        if field["is_not_applicable"] == 1:
            not_applicable_fields.append(field_name)
            not_applicable_count += 1
            continue

        effective_value = field.get("corrected_value")

        if effective_value is None:
            effective_value = field.get("value")

        if effective_value is None or not effective_value.strip():
            missing_fields.append(field_name)
            continue

        if field["validation_status"] != "valid":
            invalid_fields.append(field_name)
            continue

        if field["is_verified"] != 1:
            unverified_fields.append(field_name)
            continue

        verified_count += 1

    # Check whether both ID images are available.
    missing_images = []

    if not record["front_image_path"]:
        missing_images.append("front")

    if not record["back_image_path"]:
        missing_images.append("back")

    # Determine the overall record status.
    if missing_images:
        status = "incomplete"

    elif missing_fields or invalid_fields or unverified_fields:
        status = "needs_review"

    else:
        status = "verified"

    update_record_status(record_id, status)

    return {
        "record_id": record_id,
        "status": status,
        "total_fields": len(REQUIRED_FIELDS),
        "verified_fields": verified_count,
        "not_applicable_count": not_applicable_count,
        "not_applicable_fields": sorted(not_applicable_fields),
        "completed_fields": verified_count + not_applicable_count,
        "missing_images": missing_images,
        "missing_fields": sorted(missing_fields),
        "invalid_fields": sorted(invalid_fields),
        "unverified_fields": sorted(unverified_fields)
    }