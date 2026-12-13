import sqlite3

DB_PATH = "letters.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row # ให้อ่านผลลัพธ์แบบ row["title"] ได้ เหมือน dict
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS letters (
                         id INTEGER PRIMARY KEY,
                         slug TEXT NOT NULL UNIQUE,
                         edit_token TEXT NOT NULL,
                         title TEXT NOT NULL,
                         message TEXT NOT NULL,
                         sender_name TEXT NOT NULL,
                         created_at TEXT DEFAULT CURRENT_TIMESTAMP 
                     )
                     """
        )