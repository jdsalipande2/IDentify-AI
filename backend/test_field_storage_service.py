import uuid

from app.database import get_connection
from app.services.field_storage_service import (
    save_extracted_fields,
    get_extracted_fields,
    update_corrected_value
)


# Generate a temporary test record ID.
record_id = str(uuid.uuid4())

# Create synthetic extracted data.
sample_fields = {
    "pcn": {
        "value": "1234567890123456",
        "normalized_value": None,
        "confidence": 0.98,
        "confidence_level": "high",
        "status": "extracted",
        "validation_status": "valid",
        "validation_message": None,
        "review_status": "ready_for_review",
        "review_message": None
    },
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
    "date_of_birth": {
        "value": "32 JANUARY 2000",
        "normalized_value": None,
        "confidence": 0.95,
        "confidence_level": "high",
        "status": "extracted",
        "validation_status": "needs_review",
        "validation_message": "Date format is not recognized.",
        "review_status": "needs_review",
        "review_message": "Date format is not recognized."
    }
}

# Create a parent record first.
connection = get_connection()

try:
    connection.execute(
        "INSERT INTO id_records (id) VALUES (?)",
        (record_id,)
    )
    connection.commit()
finally:
    connection.close()

# Save the extracted fields.
save_extracted_fields(record_id, sample_fields)

# Retrieve fields using the storage service.
saved_fields = get_extracted_fields(record_id)

assert len(saved_fields) == 3
assert saved_fields["pcn"]["value"] == "1234567890123456"
assert saved_fields["last_name"]["value"] == "SANTOS"

print("\nSUCCESS: Field retrieval service works!")

# Test manual field correction.
# Simulate a field that was previously verified.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_verified = 1
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "last_name")
    )
    connection.commit()
finally:
    connection.close()

# Correct the original OCR result.
update_corrected_value(
    record_id,
    "last_name",
    "SANTOS JR."
)

# Retrieve the updated field.
saved_fields = get_extracted_fields(record_id)

assert saved_fields["last_name"]["value"] == "SANTOS"
assert saved_fields["last_name"]["corrected_value"] == "SANTOS JR."
assert saved_fields["last_name"]["is_verified"] == 0

print("SUCCESS: Manual correction preserves original OCR value!")
print("SUCCESS: Verification resets after correction!")

# Test validation of an invalid manual correction.
update_corrected_value(
    record_id,
    "pcn",
    "12345"
)

saved_fields = get_extracted_fields(record_id)

assert saved_fields["pcn"]["value"] == "1234567890123456"
assert saved_fields["pcn"]["corrected_value"] == "12345"
assert saved_fields["pcn"]["validation_status"] == "needs_review"
assert saved_fields["pcn"]["review_status"] == "needs_review"
assert saved_fields["pcn"]["confidence"] == 0.98
assert saved_fields["pcn"]["is_verified"] == 0

print("SUCCESS: Invalid corrections are flagged for review!")
print("SUCCESS: Original OCR confidence is preserved!")

# Test correction of an invalid date.
update_corrected_value(
    record_id,
    "date_of_birth",
    "15 JANUARY 2000"
)

saved_fields = get_extracted_fields(record_id)

assert saved_fields["date_of_birth"]["value"] == "32 JANUARY 2000"
assert saved_fields["date_of_birth"]["corrected_value"] == "15 JANUARY 2000"
assert saved_fields["date_of_birth"]["normalized_value"] == "2000-01-15"
assert saved_fields["date_of_birth"]["validation_status"] == "valid"
assert saved_fields["date_of_birth"]["review_status"] == "ready_for_review"
assert saved_fields["date_of_birth"]["confidence"] == 0.95
assert saved_fields["date_of_birth"]["is_verified"] == 0

print("SUCCESS: Corrected dates are validated and normalized!")

# Test that fresh OCR results reset Not Applicable markings.

connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_not_applicable = 1
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "pcn")
    )
    connection.commit()

finally:
    connection.close()


saved_fields = get_extracted_fields(record_id)

assert saved_fields["pcn"]["is_not_applicable"] == 1

# Simulate fresh OCR output for the same field.
save_extracted_fields(
    record_id,
    {
        "pcn": {
            "value": "1234567890123456",
            "normalized_value": None,
            "confidence": 0.99,
            "confidence_level": "high",
            "status": "extracted",
            "validation_status": "valid",
            "validation_message": None,
            "review_status": "ready_for_review",
            "review_message": None
        }
    }
)

saved_fields = get_extracted_fields(record_id)

assert saved_fields["pcn"]["is_not_applicable"] == 0
assert saved_fields["pcn"]["value"] == "1234567890123456"

print("SUCCESS: OCR reprocessing resets Not Applicable markings!")

# Test that fresh OCR results reset previous manual corrections.

# First, mark the last name as verified.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_verified = 1
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "last_name")
    )
    connection.commit()

finally:
    connection.close()


# Simulate fresh OCR output with a different last name.
save_extracted_fields(
    record_id,
    {
        "last_name": {
            "value": "SANTOS REYES",
            "normalized_value": None,
            "confidence": 0.96,
            "confidence_level": "high",
            "status": "extracted",
            "validation_status": "valid",
            "validation_message": None,
            "review_status": "ready_for_review",
            "review_message": None
        }
    }
)

# Retrieve the updated field.
saved_fields = get_extracted_fields(record_id)
updated_last_name = saved_fields["last_name"]

assert updated_last_name["value"] == "SANTOS REYES"
assert updated_last_name["corrected_value"] is None
assert updated_last_name["is_verified"] == 0

print("SUCCESS: OCR reprocessing resets old corrections and verification!")

# Retrieve the saved fields.
connection = get_connection()

try:
    rows = connection.execute(
        """
        SELECT field_name, value, confidence, review_status
        FROM extracted_fields
        WHERE record_id = ?
        ORDER BY field_name
        """,
        (record_id,)
    ).fetchall()

    for row in rows:
        print(dict(row))

    assert len(rows) == 3
    assert any(row["field_name"] == "pcn" for row in rows)
    assert any(row["field_name"] == "last_name" for row in rows)

    print("\nSUCCESS: Extracted fields were saved and retrieved!")

    # Remove the temporary test record.
    connection.execute(
        "DELETE FROM id_records WHERE id = ?",
        (record_id,)
    )
    connection.commit()

finally:
    connection.close()