from app.database import get_connection
from app.services.record_review_service import evaluate_record_review


def mark_field_not_applicable(record_id: str, field_name: str) -> dict:
    """Mark a field as explicitly not applicable."""

    connection = get_connection()

    try:
        field = connection.execute(
            """
            SELECT id
            FROM extracted_fields
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, field_name)
        ).fetchone()

        if field is None:
            raise ValueError("Field not found.")

        connection.execute(
            """
            UPDATE extracted_fields
            SET
                corrected_value = NULL,
                is_verified = 0,
                is_not_applicable = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, field_name)
        )

        connection.commit()

    finally:
        connection.close()

    record_review = evaluate_record_review(record_id)

    return {
        "field_name": field_name,
        "is_not_applicable": True,
        "record_review": record_review
    }