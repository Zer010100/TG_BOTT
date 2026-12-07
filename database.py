import sqlite3
from contextlib import closing

def init_db():
    with closing(sqlite3.connect("users.db")) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                name text,
                city TEXT
                )
            """)

def save_user(user_id: int, name: str, city: str):
    with closing(sqlite3.connect("users.db")) as conn:
        with conn:
            conn.execute("""
                INSERT INTO users (user_id, name, city)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET 
                name = excluded.name,
                city = excluded.city            
            """, (user_id, name, city))

def get_user_city(user_id: int) -> str | None:
    with closing(sqlite3.connect("users.db")) as conn:
        cursor = conn.execute("SELECT city FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        return row[0] if row else None