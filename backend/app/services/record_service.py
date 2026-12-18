import uuid

from app.database import get_connection


def create_record():
    """Create a new person record with a unique internal ID."""

    record_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO id_records (id)
            VALUES (?)
            """,
            (record_id,)
        )

        connection.commit()

        return record_id

    finally:
        connection.close()


def update_image_path(record_id: str, side: str, image_path: str):
    """Attach an uploaded front or back image to a person record."""

    # Only allow these two image fields to be updated.
    image_columns = {
        "front": "front_image_path",
        "back": "back_image_path"
    }

    if side not in image_columns:
        raise ValueError("Side must be either 'front' or 'back'.")

    connection = get_connection()

    try:
        record = connection.execute(
            "SELECT * FROM id_records WHERE id = ?",
            (record_id,)
        ).fetchone()

        if record is None:
            raise ValueError("Person record not found.")

        column = image_columns[side]

        connection.execute(
            f"""
            UPDATE id_records
            SET {column} = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (image_path, record_id)
        )

        # Check whether both images are available.
        front_path = (
            image_path if side == "front"
            else record["front_image_path"]
        )

        back_path = (
            image_path if side == "back"
            else record["back_image_path"]
        )

        new_status = (
            "ready" if front_path and back_path
            else "incomplete"
        )

        connection.execute(
            """
            UPDATE id_records
            SET status = ?
            WHERE id = ?
            """,
            (new_status, record_id)
        )

        connection.commit()

    finally:
        connection.close()


def get_record(record_id: str):
    """Retrieve one person record by its internal ID."""

    connection = get_connection()

    try:
        record = connection.execute(
            "SELECT * FROM id_records WHERE id = ?",
            (record_id,)
        ).fetchone()

        return dict(record) if record else None

    finally:
        connection.close()


def get_all_records():
    """Retrieve all person records, newest first."""

    connection = get_connection()

    try:
        records = connection.execute(
            """
            SELECT * FROM id_records
            ORDER BY created_at DESC, rowid DESC
            """
        ).fetchall()

        return [dict(record) for record in records]

    finally:
        connection.close()



def update_record_status(record_id: str, status: str):
    """Update the processing or review status of a person record."""

    allowed_statuses = {
        "incomplete",
        "ready",
        "processing",
        "needs_review",
        "verified",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid record status.")

    connection = get_connection()

    try:
        record = connection.execute(
            "SELECT id FROM id_records WHERE id = ?",
            (record_id,)
        ).fetchone()

        if record is None:
            raise ValueError("Person record not found.")

        connection.execute(
            """
            UPDATE id_records
            SET status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (status, record_id)
        )

        connection.commit()

    finally:
        connection.close()


def delete_record(record_id: str):
    """Delete a person record and its extracted fields."""

    connection = get_connection()

    try:
        record = connection.execute(
            """
            SELECT id
            FROM id_records
            WHERE id = ?
            """,
            (record_id,)
        ).fetchone()

        if record is None:
            return False

        connection.execute(
            """
            DELETE FROM id_records
            WHERE id = ?
            """,
            (record_id,)
        )

        connection.commit()

        return True

    finally:
        connection.close()