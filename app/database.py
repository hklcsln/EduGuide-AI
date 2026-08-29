import sqlite3
import json
from pathlib import Path


DB_PATH = Path("data/eduguide.db")


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS curriculum_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            chunk_id INTEGER NOT NULL,
            page INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def clear_curriculum_chunks():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM curriculum_chunks")

    connection.commit()
    connection.close()


def save_chunks(filename: str, chunks: list, embeddings):
    connection = get_connection()
    cursor = connection.cursor()

    for chunk, embedding in zip(chunks, embeddings):
        cursor.execute("""
            INSERT INTO curriculum_chunks (
                filename,
                chunk_id,
                page,
                text,
                embedding
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            filename,
            chunk["chunk_id"],
            chunk["page"],
            chunk["text"],
            json.dumps(embedding.tolist())
        ))

    connection.commit()
    connection.close()

def get_all_chunks():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            chunk_id,
            page,
            text,
            embedding
        FROM curriculum_chunks
    """)

    rows = cursor.fetchall()

    connection.close()

    results = []

    for row in rows:
        results.append({
            "chunk_id": row[0],
            "page": row[1],
            "text": row[2],
            "embedding": json.loads(row[3])
        })

    return results 