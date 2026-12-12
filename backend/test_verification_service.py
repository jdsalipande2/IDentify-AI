import uuid

from app.database import get_connection
from app.services.field_storage_service import (
    save_extracted_fields,
    get_extracted_fields
)
from app.services.verification_service import verify_field


record_id = str(uuid.uuid4())

# Create a temporary parent record.
connection = get_connection()

try:
    connection.execute(
        "INSERT INTO id_records (id) VALUES (?)",
        (record_id,)
    )
    connection.commit()
finally:
    connection.close()


# Create sample fields.
sample_fields = {
    "last_name": {
        "value": "SANTOS",
        "normalized_value": None,
        "confidence": 0.97,
        "confidence_level": "high",
        "status": "extracted",
        "validation_status": "valid",
        "validation_message": None,
        "review_status": "ready_for_review",
        "review_message": None
    },
    "pcn": {
        "value": "1234567890123456",
        "normalized_value": None,
        "confidence": 0.98,
        "confidence_level": "high",
        "status": "extracted",
        "validation_status": "needs_review",
        "validation_message": "PCN must contain exactly 16 digits.",
        "review_status": "needs_review",
        "review_message": "PCN must contain exactly 16 digits."
    }
}

save_extracted_fields(record_id, sample_fields)


# Test successful verification.
result = verify_field(record_id, "last_name")

assert result["is_verified"] is True

saved_fields = get_extracted_fields(record_id)

assert saved_fields["last_name"]["is_verified"] == 1

print("SUCCESS: Valid fields can be verified!")


# Test rejection of invalid fields.
try:
    verify_field(record_id, "pcn")
    raise AssertionError("Invalid field should not be verified.")

except ValueError as error:
    assert str(error) == "Cannot verify a field that failed validation."

print("SUCCESS: Invalid fields cannot be verified!")


# Test rejection of nonexistent fields.
try:
    verify_field(record_id, "unknown_field")
    raise AssertionError("Nonexistent field should not be verified.")

except ValueError as error:
    assert str(error) == "Extracted field not found."

print("SUCCESS: Nonexistent fields cannot be verified!")


# Clean up the temporary record.
connection = get_connection()

try:
    connection.execute(
        "DELETE FROM id_records WHERE id = ?",
        (record_id,)
    )
    connection.commit()
finally:
    connection.close()