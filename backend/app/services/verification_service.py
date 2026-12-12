from app.database import get_connection


def verify_field(record_id: str, field_name: str):
    """Mark a field as verified after manual review."""

    connection = get_connection()

    try:
        field = connection.execute(
            """
            SELECT *
            FROM extracted_fields
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, field_name)
        ).fetchone()

        if field is None:
            raise ValueError("Extracted field not found.")

        field_data = dict(field)

        effective_value = field_data.get("corrected_value")

        if effective_value is None:
            effective_value = field_data.get("value")

        if effective_value is None or not effective_value.strip():
            raise ValueError("Cannot verify a missing field.")

        if field_data["validation_status"] != "valid":
            raise ValueError("Cannot verify a field that failed validation.")

        connection.execute(
            """
            UPDATE extracted_fields
            SET is_verified = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, field_name)
        )

        connection.commit()

        return {
            "field_name": field_name,
            "is_verified": True
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()