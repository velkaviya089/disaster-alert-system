"""
init_db.py
----------
Run this file ONCE (optional) to manually create the SQLite database
and the "users" table before starting the app:

    python database/init_db.py

Note: app.py ALSO calls this same setup automatically every time it
starts, so running this file manually is optional - it's here mainly
so beginners can see exactly what the database structure looks like.
"""

import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'users.db')


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create the users table if it does not already exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print(f"Database ready at: {DB_PATH}")


if __name__ == '__main__':
    init_db()
