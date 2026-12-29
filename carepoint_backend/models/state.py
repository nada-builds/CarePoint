import json
from datetime import datetime, timezone
from db import db


def init_db():
    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS app_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )''')


def read_state():
    with db() as conn:
        row = conn.execute('SELECT payload FROM app_state WHERE id=1').fetchone()
    return json.loads(row['payload']) if row else None


def write_state(payload):
    if not isinstance(payload, dict):
        raise ValueError('State must be a JSON object')
    encoded = json.dumps(payload, ensure_ascii=False)
    with db() as conn:
        conn.execute('''INSERT INTO app_state(id,payload,updated_at) VALUES(1,?,?)
            ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, updated_at=excluded.updated_at''',
            (encoded, datetime.now(timezone.utc).isoformat()))