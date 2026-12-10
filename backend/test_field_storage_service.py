import uuid

from app.database import get_connection
from app.services.field_storage_service import (
    save_extracted_fields,
    get_extracted_fields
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

assert len(saved_fields) == 2
assert saved_fields["pcn"]["value"] == "1234567890123456"
assert saved_fields["last_name"]["value"] == "SANTOS"

print("\nSUCCESS: Field retrieval service works!")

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

    assert len(rows) == 2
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