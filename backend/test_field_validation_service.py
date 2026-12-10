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

print("SUCCESS: All field validation tests passed!")