from app.database import get_connection
from app.services.field_validation_service import validate_field
from app.services.confidence_service import evaluate_confidence
from app.services.review_service import determine_review_status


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
                    corrected_value = NULL,
                    is_verified = 0,
                    is_not_applicable = 0,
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



def update_corrected_value(
    record_id: str,
    field_name: str,
    corrected_value: str
):
    """Save a manual correction and revalidate the field."""

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT *
            FROM extracted_fields
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, field_name)
        ).fetchone()

        if row is None:
            raise ValueError("Extracted field not found.")

        # Convert the database row into a dictionary.
        field_data = dict(row)

        # Store the manual correction separately.
        field_data["corrected_value"] = corrected_value

        # Recalculate confidence metadata using the original OCR score.
        confidence_data = evaluate_confidence(
            field_data["confidence"]
        )

        field_data.update(confidence_data)

        # Clear the previous normalized date before revalidation.
        if field_name in {"date_of_birth", "date_of_issue"}:
            field_data["normalized_value"] = None

        # Validate the corrected value.
        validated_field = validate_field(
            field_name,
            field_data
        )

        # Recalculate the review status.
        review_data = determine_review_status(validated_field)

        validated_field.update(review_data)

        # Save the correction and updated validation results.
        connection.execute(
            """
            UPDATE extracted_fields
            SET corrected_value = ?,
                normalized_value = ?,
                validation_status = ?,
                validation_message = ?,
                review_status = ?,
                review_message = ?,
                is_verified = 0,
                is_not_applicable = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE record_id = ? AND field_name = ?
            """,
            (
                corrected_value,
                validated_field.get("normalized_value"),
                validated_field["validation_status"],
                validated_field.get("validation_message"),
                validated_field["review_status"],
                validated_field.get("review_message"),
                record_id,
                field_name
            )
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

