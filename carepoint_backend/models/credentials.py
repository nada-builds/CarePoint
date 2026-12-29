from db import db


def init_credentials():
    with db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS credentials (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")


def get_hash(email):
    init_credentials()
    with db() as conn:
        row = conn.execute("SELECT password_hash FROM credentials WHERE email=?", (email,)).fetchone()
    return row["password_hash"] if row else None


def set_hash(email, password_hash):
    init_credentials()
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO credentials VALUES (?, ?)", (email, password_hash))
