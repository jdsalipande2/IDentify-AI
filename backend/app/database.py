import sqlite3
from pathlib import Path

# Project root directory: Z:\IDentify-AI
BASE_DIR = Path(__file__).resolve().parents[2]

# Store the database in the project root.
import os

DATABASE_PATH = Path(
    os.getenv("IDENTIFY_AI_DATABASE", BASE_DIR / "identify_ai.db")
)


def get_connection():
    """Create and return a SQLite database connection."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    # Enforce foreign key constraints.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create the ID records table if it does not exist."""

    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS id_records (
                id TEXT PRIMARY KEY,
                front_image_path TEXT,
                back_image_path TEXT,

                status TEXT NOT NULL DEFAULT 'incomplete'
                    CHECK (
                        status IN (
                            'incomplete',
                            'ready',
                            'processing',
                            'needs_review',
                            'verified',
                            'failed'
                        )
                    ),

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_id_records_status
            ON id_records(status)
        """)


        connection.execute("""
            CREATE TABLE IF NOT EXISTS extracted_fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                record_id TEXT NOT NULL,

                field_name TEXT NOT NULL,
                value TEXT,
                normalized_value TEXT,

                confidence REAL,
                confidence_level TEXT,

                status TEXT NOT NULL,
                validation_status TEXT NOT NULL,
                validation_message TEXT,

                review_status TEXT NOT NULL,
                review_message TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (record_id)
                    REFERENCES id_records(id)
                    ON DELETE CASCADE,

                UNIQUE (record_id, field_name)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_extracted_fields_record_id
            ON extracted_fields(record_id)
        """)


        # Check existing columns before applying database migrations.
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(extracted_fields)"
            ).fetchall()
        }

        if "corrected_value" not in existing_columns:
            connection.execute("""
                ALTER TABLE extracted_fields
                ADD COLUMN corrected_value TEXT
            """)

        if "is_verified" not in existing_columns:
            connection.execute("""
                ALTER TABLE extracted_fields
                ADD COLUMN is_verified INTEGER NOT NULL DEFAULT 0
            """)

        if "is_not_applicable" not in existing_columns:
            connection.execute("""
                ALTER TABLE extracted_fields
                ADD COLUMN is_not_applicable INTEGER NOT NULL DEFAULT 0
            """)


        connection.commit()

    finally:
        connection.close()