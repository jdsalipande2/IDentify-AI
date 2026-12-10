import sqlite3
from pathlib import Path

# Project root directory: Z:\IDentify-AI
BASE_DIR = Path(__file__).resolve().parents[2]

# Store the database in the project root.
DATABASE_PATH = BASE_DIR / "identify_ai.db"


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

        connection.commit()

    finally:
        connection.close()