import re
from datetime import date, datetime


VALID_SEX_VALUES = {"MALE", "FEMALE", "M", "F"}

VALID_BLOOD_TYPES = {
    "A", "B", "AB", "O",
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-",
}



def parse_date(value: str):
    """Parse supported, unambiguous date formats."""

    supported_formats = [
        "%d %B %Y",       # 15 JANUARY 2000
        "%d %b %Y",       # 15 JAN 2000
        "%B %d, %Y",      # AUGUST 01, 2000
        "%b %d, %Y",      # AUG 01, 2000
        "%Y-%m-%d",       # 2000-01-15
        "%d-%B-%Y",       # 15-JANUARY-2000
        "%d-%b-%Y",       # 15-JAN-2000
    ]

    for date_format in supported_formats:
        try:
            return datetime.strptime(
                value.strip().upper(),
                date_format
            ).date()
        except ValueError:
            continue

    return None


def normalize_date(value: str) -> str | None:
    """Convert a recognized date into ISO format (YYYY-MM-DD)."""

    parsed_date = parse_date(value)

    if parsed_date is None:
        return None

    return parsed_date.isoformat()


def validate_field(field_name: str, field_data: dict) -> dict:
    """Validate an extracted field without changing its original value."""

    value = field_data.get("corrected_value")

    if value is None:
        value = field_data.get("value")

    # Missing fields do not need value validation.
    if value is None:
        return {
            **field_data,
            "validation_status": "not_applicable",
            "validation_message": None
        }

    cleaned_value = value.strip()
    normalized_value = cleaned_value.upper()

    # PCN validation: exactly 16 digits.
    if field_name == "pcn":
        digits_only = re.sub(r"[\s-]", "", cleaned_value)

        if not re.fullmatch(r"\d{16}", digits_only):
            return {
                **field_data,
                "validation_status": "needs_review",
                "validation_message": "PCN must contain exactly 16 digits."
            }

    # Date validation.
    elif field_name in {"date_of_birth", "date_of_issue"}:
        parsed_date = parse_date(cleaned_value)

        if parsed_date is None:
            return {
                **field_data,
                "validation_status": "needs_review",
                "validation_message": "Date format is not recognized."
            }

        if parsed_date > date.today():
            return {
                **field_data,
                "validation_status": "needs_review",
                "validation_message": "Date cannot be in the future."
            }

        # Preserve the original OCR value.
        # Store the normalized date separately.
        return {
            **field_data,
            "normalized_value": normalize_date(cleaned_value),
            "validation_status": "valid",
            "validation_message": None
        }

    # Sex validation.
    elif field_name == "sex":
        if normalized_value not in VALID_SEX_VALUES:
            return {
                **field_data,
                "validation_status": "needs_review",
                "validation_message": "Unrecognized sex value."
            }

    # Blood type validation.
    elif field_name == "blood_type":
        if normalized_value not in VALID_BLOOD_TYPES:
            return {
                **field_data,
                "validation_status": "needs_review",
                "validation_message": "Unrecognized blood type."
            }

    # Other extracted fields receive a basic non-empty check.
    elif not cleaned_value:
        return {
            **field_data,
            "validation_status": "needs_review",
            "validation_message": "Extracted value is empty."
        }

    return {
        **field_data,
        "validation_status": "valid",
        "validation_message": None
    }


def validate_fields(extracted_fields: dict) -> dict:
    """Validate all fields in a consolidated person record."""

    return {
        field_name: validate_field(field_name, field_data)
        for field_name, field_data in extracted_fields.items()
    }