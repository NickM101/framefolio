import sqlite3

def init_db(db_path="data/inventory.db"):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS images (
                    id INTEGER PRIMARY KEY,
                    path TEXT UNIQUE,
                    sha256 TEXT,
                    phash TEXT,
                    thumb_path TEXT
                )''')
    conn.commit()
    return conn