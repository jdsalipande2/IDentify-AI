import uuid

from app.database import get_connection
from app.services.field_storage_service import save_extracted_fields
from app.services.record_review_service import evaluate_record_review


record_id = str(uuid.uuid4())

# Create a temporary record with both ID images.
connection = get_connection()

try:
    connection.execute(
        """
        INSERT INTO id_records (
            id,
            front_image_path,
            back_image_path,
            status
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            record_id,
            "uploads/test_front.jpg",
            "uploads/test_back.jpg",
            "ready"
        )
    )

    connection.commit()

finally:
    connection.close()


# Create all 11 required fields.
field_names = [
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
]

sample_fields = {}

for field_name in field_names:
    sample_fields[field_name] = {
        "value": f"TEST_{field_name}",
        "normalized_value": None,
        "confidence": 0.98,
        "confidence_level": "high",
        "status": "extracted",
        "validation_status": "valid",
        "validation_message": None,
        "review_status": "ready_for_review",
        "review_message": None
    }


save_extracted_fields(record_id, sample_fields)


# Test 1: No fields have been manually verified.
result = evaluate_record_review(record_id)

assert result["status"] == "needs_review"
assert result["verified_fields"] == 0
assert len(result["unverified_fields"]) == 11

print("SUCCESS: Unverified records require manual review!")


# Test 2: Verify all required fields.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_verified = 1
        WHERE record_id = ?
        """,
        (record_id,)
    )

    connection.commit()

finally:
    connection.close()


result = evaluate_record_review(record_id)

assert result["status"] == "verified"
assert result["verified_fields"] == 11
assert result["missing_fields"] == []
assert result["invalid_fields"] == []
assert result["unverified_fields"] == []

print("SUCCESS: Fully verified records are marked verified!")


# Test 3: An invalid field prevents record verification.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET validation_status = 'needs_review'
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "pcn")
    )

    connection.commit()

finally:
    connection.close()


result = evaluate_record_review(record_id)

assert result["status"] == "needs_review"
assert "pcn" in result["invalid_fields"]

print("SUCCESS: Invalid fields prevent record verification!")



# Test 4: Missing fields prevent record verification.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET value = NULL,
            corrected_value = NULL,
            validation_status = 'not_applicable',
            is_verified = 0
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "pcn")
    )

    connection.commit()

finally:
    connection.close()


result = evaluate_record_review(record_id)

assert result["status"] == "needs_review"
assert "pcn" in result["missing_fields"]
assert result["verified_fields"] == 10

print("SUCCESS: Missing fields prevent record verification!")



# Test 5: Not Applicable fields count as completed.
connection = get_connection()

try:
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_not_applicable = 1,
            is_verified = 0
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "pcn")
    )

    connection.commit()

finally:
    connection.close()


result = evaluate_record_review(record_id)

assert result["status"] == "verified"
assert result["not_applicable_count"] == 1
assert "pcn" in result["not_applicable_fields"]
assert result["verified_fields"] == 10
assert result["completed_fields"] == 11

print("SUCCESS: Not Applicable fields count as completed!")



# Test 6: Partially verified records require manual review.
connection = get_connection()

try:
    # Restore PCN after the previous Not Applicable test.
    connection.execute(
        """
        UPDATE extracted_fields
        SET value = ?,
            corrected_value = NULL,
            validation_status = 'valid',
            is_not_applicable = 0,
            is_verified = 1
        WHERE record_id = ? AND field_name = ?
        """,
        ("1234567890123456", record_id, "pcn")
    )

    # Leave one field unverified.
    connection.execute(
        """
        UPDATE extracted_fields
        SET is_verified = 0
        WHERE record_id = ? AND field_name = ?
        """,
        (record_id, "address")
    )

    connection.commit()

finally:
    connection.close()


result = evaluate_record_review(record_id)

assert result["status"] == "needs_review"
assert result["verified_fields"] == 10
assert "address" in result["unverified_fields"]
assert result["missing_fields"] == []
assert result["invalid_fields"] == []

print("SUCCESS: Partially verified records require manual review!")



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


print("SUCCESS: Record review service tests completed!")