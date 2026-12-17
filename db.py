import sqlite3
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).with_name("documind.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    file_name TEXT NOT NULL,
    page_count INTEGER NOT NULL,
    status TEXT NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS study_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    available_days INTEGER NOT NULL,
    plan_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
"""


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    connection = get_connection()
    try:
        connection.executescript(SCHEMA)
    finally:
        connection.close()


def save_document_with_chunks(
    title: str,
    file_name: str,
    page_count: int,
    status: str,
    uploaded_at: str,
    chunks: list[tuple[int, str, int]],
) -> int:
    initialize_database()
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO documents (
                    title, file_name, page_count, status, uploaded_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (title, file_name, page_count, status, uploaded_at),
            )
            document_id = cursor.lastrowid
            connection.executemany(
                """
                INSERT INTO chunks (
                    document_id, page_number, chunk_text, chunk_index
                )
                VALUES (?, ?, ?, ?)
                """,
                [
                    (document_id, page_number, chunk_text, chunk_index)
                    for page_number, chunk_text, chunk_index in chunks
                ],
            )
            return document_id
    finally:
        connection.close()


def save_study_plan(
    session_id: int,
    topic: str,
    available_days: int,
    plan_json: str,
) -> int:
    initialize_database()
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO study_plans (
                    session_id, topic, available_days, plan_json, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    topic,
                    available_days,
                    plan_json,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            return cursor.lastrowid
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
