"""SQLite database: users, scans (with saved reports) and an audit log."""
import os, sqlite3, time
from flask import g, session
from .config import Config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user',
  active INTEGER NOT NULL DEFAULT 1,
  created_at REAL NOT NULL, last_login REAL, email TEXT);
CREATE TABLE IF NOT EXISTS scans(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, service TEXT NOT NULL, filename TEXT,
  created_at REAL NOT NULL, checks INTEGER, faces INTEGER DEFAULT 0, ms INTEGER,
  flagged_json TEXT DEFAULT '[]', thumb TEXT, report_json TEXT,
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
  action TEXT, detail TEXT, created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ix_scans_user ON scans(user_id, created_at);
CREATE TABLE IF NOT EXISTS exports(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, scan_id INTEGER,
  name TEXT, service TEXT, created_at REAL NOT NULL, size INTEGER, pdf BLOB,
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS resets(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, token_hash TEXT NOT NULL, expires REAL NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(Config.DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    os.makedirs(os.path.dirname(Config.DB), exist_ok=True)
    con = sqlite3.connect(Config.DB)
    con.executescript(SCHEMA)
    if "email" not in [r[1] for r in con.execute("PRAGMA table_info(users)")]:
        con.execute("ALTER TABLE users ADD COLUMN email TEXT")  # upgrade older databases
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users(lower(email)) WHERE email IS NOT NULL")
    con.commit()
    con.close()


def audit(action, detail="", uid=None, username=None):
    db = get_db()
    uid = uid if uid is not None else session.get("uid")
    if username is None and uid:
        r = db.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
        username = r["username"] if r else None
    db.execute("INSERT INTO audit(user_id,username,action,detail,created_at) VALUES(?,?,?,?,?)",
               (uid, username, action, detail, time.time()))
    db.commit()
