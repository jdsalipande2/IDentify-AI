import uuid

from app.database import get_connection, initialize_database
from app.services.field_applicability_service import mark_field_not_applicable


initialize_database()

record_id = str(uuid.uuid4())

connection = get_connection()

try:
    connection.execute(
        """
        INSERT INTO id_records (id, front_image_path, back_image_path)
        VALUES (?, 'test_front.jpg', 'test_back.jpg')
        """,
        (record_id,)
    )

    connection.execute(
        """
        INSERT INTO extracted_fields (
            record_id,
            field_name,
            value,
            status,
            validation_status,
            review_status,
            is_verified,
            is_not_applicable
        )
        VALUES (?, 'middle_name', NULL, 'missing', 'not_applicable',
                'needs_review', 0, 0)
        """,
        (record_id,)
    )

    connection.commit()

finally:
    connection.close()


try:
    result = mark_field_not_applicable(record_id, "middle_name")

    connection = get_connection()

    try:
        field = connection.execute(
            """
            SELECT *
            FROM extracted_fields
            WHERE record_id = ? AND field_name = ?
            """,
            (record_id, "middle_name")
        ).fetchone()

        assert field["is_not_applicable"] == 1
        assert field["is_verified"] == 0

        assert result["record_review"]["not_applicable_count"] == 1
        assert "middle_name" in result["record_review"]["not_applicable_fields"]

        print("SUCCESS: Fields can be marked as not applicable!")
        print("SUCCESS: Not applicable fields count as completed!")

        # Test that correcting a Not Applicable field clears its flag.
        from app.services.field_storage_service import update_corrected_value

        update_corrected_value(
            record_id,
            "middle_name",
            "DELA CRUZ"
        )

        updated_fields = None

        connection = get_connection()

        try:
            updated_fields = connection.execute(
                """
                SELECT *
                FROM extracted_fields
                WHERE record_id = ? AND field_name = ?
                """,
                (record_id, "middle_name")
            ).fetchone()

            assert updated_fields["corrected_value"] == "DELA CRUZ"
            assert updated_fields["is_not_applicable"] == 0
            assert updated_fields["is_verified"] == 0

            print("SUCCESS: Manual correction clears Not Applicable status!")

        finally:
            connection.close()

        # Test that OCR reprocessing clears Not Applicable status.
        from app.services.field_storage_service import save_extracted_fields

        save_extracted_fields(
            record_id,
            {
                "middle_name": {
                    "value": "NEW OCR VALUE",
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

        connection = get_connection()

        try:
            updated_fields = connection.execute(
                """
                SELECT *
                FROM extracted_fields
                WHERE record_id = ? AND field_name = ?
                """,
                (record_id, "middle_name")
            ).fetchone()

            assert updated_fields["value"] == "NEW OCR VALUE"
            assert updated_fields["corrected_value"] is None
            assert updated_fields["is_not_applicable"] == 0
            assert updated_fields["is_verified"] == 0

            print("SUCCESS: OCR reprocessing clears Not Applicable status!")

        finally:
            connection.close()

    finally:
        connection.close()

finally:
    connection = get_connection()

    try:
        connection.execute(
            "DELETE FROM id_records WHERE id = ?",
            (record_id,)
        )
        connection.commit()

    finally:
        connection.close()