"""
Camada de acesso ao SQLite. Conexões por requisição via Flask g.
"""
import sqlite3
from contextlib import contextmanager
from flask import g
from config import Config


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(Config.DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def standalone_connection():
    """Para uso fora do contexto de request (ex: scheduler)."""
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_schema():
    schema_sql = Config.SCHEMA_PATH.read_text(encoding="utf-8")
    with standalone_connection() as conn:
        conn.executescript(schema_sql)
