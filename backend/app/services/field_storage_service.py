from app.database import get_connection


def save_extracted_fields(record_id: str, extracted_fields: dict):
    """Save or update extracted fields for a person record."""

    connection = get_connection()

    try:
        for field_name, field_data in extracted_fields.items():
            connection.execute(
                """
                INSERT INTO extracted_fields (
                    record_id,
                    field_name,
                    value,
                    normalized_value,
                    confidence,
                    confidence_level,
                    status,
                    validation_status,
                    validation_message,
                    review_status,
                    review_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(record_id, field_name)
                DO UPDATE SET
                    value = excluded.value,
                    normalized_value = excluded.normalized_value,
                    confidence = excluded.confidence,
                    confidence_level = excluded.confidence_level,
                    status = excluded.status,
                    validation_status = excluded.validation_status,
                    validation_message = excluded.validation_message,
                    review_status = excluded.review_status,
                    review_message = excluded.review_message,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    record_id,
                    field_name,
                    field_data.get("value"),
                    field_data.get("normalized_value"),
                    field_data.get("confidence"),
                    field_data.get("confidence_level"),
                    field_data.get("status", "missing"),
                    field_data.get("validation_status", "not_applicable"),
                    field_data.get("validation_message"),
                    field_data.get("review_status", "needs_review"),
                    field_data.get("review_message")
                )
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_extracted_fields(record_id: str) -> dict:
    """Retrieve all extracted fields for a person record."""

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT *
            FROM extracted_fields
            WHERE record_id = ?
            ORDER BY field_name
            """,
            (record_id,)
        ).fetchall()

        return {
            row["field_name"]: dict(row)
            for row in rows
        }

    finally:
        connection.close()
