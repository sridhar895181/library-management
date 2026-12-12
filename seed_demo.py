"""Create demo users and initialize the local SQLite database."""
import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "library.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")
with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    conn.executescript(f.read())

accounts = [
    ("admin", "Admin@123", "Admin"),
    ("librarian", "Lib@123", "Librarian"),
    ("member", "Member@123", "Member"),
]
for username, password, role in accounts:
    conn.execute(
        "INSERT INTO users(username,password_hash,role) VALUES(?,?,?) "
        "ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash, role=excluded.role",
        (username, generate_password_hash(password), role),
    )
member_user = conn.execute("SELECT user_id FROM users WHERE username='member'").fetchone()
existing = conn.execute("SELECT member_id FROM members WHERE user_id=?", (member_user['user_id'],)).fetchone()
if existing is None:
    conn.execute(
        "INSERT INTO members(user_id,name,email,phone) VALUES(?,?,?,?)",
        (member_user['user_id'], "Demo Member", "member@example.com", "9000000000"),
    )
conn.commit()
conn.close()
print("SQLite database initialized and demo accounts created:")
print("admin / Admin@123")
print("librarian / Lib@123")
print("member / Member@123")
print("Database file: library.db")
