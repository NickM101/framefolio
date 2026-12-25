import sqlite3

SCHEMA = '''CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY,
                path TEXT UNIQUE,
                sha256 TEXT,
                phash TEXT,
                thumb_path TEXT,
                description TEXT,
                category TEXT,
                tags TEXT,
                confidence REAL
            )'''

# Columns added after the initial schema; init_db() ALTERs existing DBs to match.
AI_COLUMNS = ["description TEXT", "category TEXT", "tags TEXT", "confidence REAL"]

def init_db(db_path="data/inventory.db"):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute(SCHEMA)
    existing = {row[1] for row in c.execute("PRAGMA table_info(images)")}
    for col_def in AI_COLUMNS:
        col_name = col_def.split()[0]
        if col_name not in existing:
            c.execute(f"ALTER TABLE images ADD COLUMN {col_def}")
    conn.commit()
    return conn