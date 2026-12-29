import sqlite3
DB_PATH = "carepoint.db"

def db():
  conn = sqlite3.connect(DB_PATH)
  conn.row_factory = sqlite3.Row
  return conn