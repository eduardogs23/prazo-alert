"""
database.py — Inicialização e conexão com SQLite
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "prazos.db")


def get_conn():
    """Retorna uma conexão com o banco de dados."""
    return sqlite3.connect(DB_PATH)


def init_db():
    """Cria a tabela de registros se não existir."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS registros (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                numero      TEXT    NOT NULL UNIQUE,
                data_entrada    TEXT NOT NULL,
                data_vencimento TEXT NOT NULL,
                status          TEXT NOT NULL DEFAULT 'Pendente',
                alerta_enviado  INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()
    print("[DB] Banco de dados inicializado em:", DB_PATH)
