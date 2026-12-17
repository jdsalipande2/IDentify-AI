from app.services.field_validation_service import validate_field


def make_field(value):
    return {
        "value": value,
        "confidence": 0.99,
        "status": "extracted"
    }


# Test valid PCN.
result = validate_field("pcn", make_field("1234567890123456"))
assert result["validation_status"] == "valid"

# Test invalid PCN.
result = validate_field("pcn", make_field("12345"))
assert result["validation_status"] == "needs_review"

# Test valid date.
result = validate_field(
    "date_of_birth",
    make_field("15 JANUARY 2000")
)
assert result["validation_status"] == "valid"

assert result["value"] == "15 JANUARY 2000"
assert result["normalized_value"] == "2000-01-15"

# Test invalid date.
result = validate_field(
    "date_of_birth",
    make_field("35 JANUARY 2000")
)
assert result["validation_status"] == "needs_review"

# Test ISO date format.
result = validate_field(
    "date_of_birth",
    make_field("2000-01-15")
)

assert result["validation_status"] == "valid"
assert result["normalized_value"] == "2000-01-15"

# Test valid sex.
result = validate_field("sex", make_field("MALE"))
assert result["validation_status"] == "valid"

# Test invalid sex.
result = validate_field("sex", make_field("UNKNOWN"))
assert result["validation_status"] == "needs_review"

# Test valid blood type.
result = validate_field("blood_type", make_field("O+"))
assert result["validation_status"] == "valid"

# Test invalid blood type.
result = validate_field("blood_type", make_field("X+"))
assert result["validation_status"] == "needs_review"

# Test future date.
result = validate_field(
    "date_of_birth",
    make_field("15 JANUARY 2099")
)
assert result["validation_status"] == "needs_review"

# Test missing value.
result = validate_field(
    "pcn",
    {
        "value": None,
        "confidence": None,
        "status": "missing"
    }
)
assert result["validation_status"] == "not_applicable"


# Test PCN with hyphens and spaces.
result = validate_field("pcn", make_field("1234-5678-1234-5678"))
assert result["validation_status"] == "valid"

result = validate_field("pcn", make_field("1234 5678 1234 5678"))
assert result["validation_status"] == "valid"

# Test PCN containing letters.
result = validate_field("pcn", make_field("123456789012345A"))
assert result["validation_status"] == "needs_review"

# Test all supported blood types.
for blood_type in (
    "A", "B", "AB", "O",
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-",
):
    result = validate_field("blood_type", make_field(blood_type))
    assert result["validation_status"] == "valid", (
        f"Blood type {blood_type} should be valid."
    )

# Test date of issue.
result = validate_field(
    "date_of_issue",
    make_field("01 SEPTEMBER 2018")
)
assert result["validation_status"] == "valid"
assert result["normalized_value"] == "2018-09-01"

# Test invalid date of issue.
result = validate_field(
    "date_of_issue",
    make_field("35 SEPTEMBER 2018")
)
assert result["validation_status"] == "needs_review"

# Test corrected value takes priority over original OCR value.
corrected_field = {
    "value": "INVALID",
    "corrected_value": "O+",
    "confidence": 0.50,
    "status": "extracted",
}

result = validate_field("blood_type", corrected_field)
assert result["validation_status"] == "valid"

# Test invalid correction takes priority over valid original OCR value.
corrected_field = {
    "value": "O+",
    "corrected_value": "X+",
    "confidence": 0.99,
    "status": "extracted",
}

result = validate_field("blood_type", corrected_field)
assert result["validation_status"] == "needs_review"

print("SUCCESS: Additional field validation tests passed!")


print("SUCCESS: All field validation tests passed!")