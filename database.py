import sqlite3

DB_PATH = "letters.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row # ให้อ่านผลลัพธ์แบบ row["title"] ได้ เหมือน dict
    conn.execute("PRAGMA foreign_keys = ON")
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
        
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS memories (
                         id INTEGER PRIMARY KEY,
                         letter_id INTEGER NOT NULL REFERENCES letters(id) ON DELETE CASCADE,
                         text TEXT NOT NULL
                     )
                     """
        )
        
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS quiz_questions (
                         id INTEGER PRIMARY KEY,
                         letter_id INTEGER NOT NULL REFERENCES letters(id) ON DELETE CASCADE,
                         question TEXT NOT NULL,
                         choices TEXT NOT NULL,
                         answer INTEGER NOT NULL
                     )
                     """
        )
        
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS quiz_answers (
                         id INTEGER PRIMARY KEY,
                         question_id INTEGER NOT NULL UNIQUE REFERENCES quiz_questions(id) ON DELETE CASCADE,
                         choice INTEGER NOT NULL,
                         is_correct INTEGER NOT NULL,
                         answer_time TEXT DEFAULT CURRENT_TIMESTAMP
                     )
                     """
        )