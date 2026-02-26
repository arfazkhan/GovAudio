import sqlite3
from pathlib import Path
import os

# Default to project level storage
DB_PATH = Path(os.getenv("DB_PATH", "./storage/pipeline_state.db"))
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")

if __name__ == "__main__":
    init_db()
