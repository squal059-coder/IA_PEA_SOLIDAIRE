import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from ia_pea.config import get_setting

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    ticker TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('ACHAT', 'VENTE', 'DIVIDENDE')),
    quantite REAL NOT NULL DEFAULT 0,
    prix REAL NOT NULL DEFAULT 0,
    frais REAL NOT NULL DEFAULT 0,
    montant REAL NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS alertes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    sens TEXT NOT NULL CHECK (sens IN ('>=', '<=')),
    seuil REAL NOT NULL,
    cree_le TEXT NOT NULL
);
"""

TX_COLUMNS = ["date", "ticker", "type", "quantite", "prix", "frais", "montant", "note"]
ALERT_COLUMNS = ["ticker", "sens", "seuil", "cree_le"]


class Store:
    """Stockage SQLite (fichier local ou mémoire pour la démonstration)."""

    def __init__(self, path=":memory:"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript(SCHEMA)
        if path != ":memory:":
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass

    def _insert(self, table, columns, rows):
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})"
        with self.conn:
            self.conn.executemany(sql, [[r[c] for c in columns] for r in rows])

    def transactions(self):
        return pd.read_sql_query("SELECT * FROM transactions ORDER BY date, id", self.conn)

    def add_transaction(self, tx):
        self._insert("transactions", TX_COLUMNS, [tx])

    def delete_transaction(self, tx_id):
        with self.conn:
            self.conn.execute("DELETE FROM transactions WHERE id = ?", (int(tx_id),))

    def replace_transactions(self, df):
        with self.conn:
            self.conn.execute("DELETE FROM transactions")
        self._insert("transactions", TX_COLUMNS, df[TX_COLUMNS].to_dict("records"))

    def alerts(self):
        return pd.read_sql_query("SELECT * FROM alertes ORDER BY id", self.conn)

    def add_alert(self, alert):
        self._insert("alertes", ALERT_COLUMNS, [alert])

    def delete_alert(self, alert_id):
        with self.conn:
            self.conn.execute("DELETE FROM alertes WHERE id = ?", (int(alert_id),))


def mode():
    return "local" if str(get_setting("STORAGE_MODE", "demo")).lower() == "local" else "demo"


@st.cache_resource
def _local_store(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Store(path)


def local_path():
    return str(Path(get_setting("DATA_DIR", "data")) / "portefeuille.db")


def get_store():
    if mode() == "local":
        return _local_store(local_path())
    if "demo_store" not in st.session_state:
        from ia_pea.portfolio import demo_transactions

        store = Store()
        demo = demo_transactions()
        if not demo.empty:
            store.replace_transactions(demo)
        st.session_state["demo_store"] = store
    return st.session_state["demo_store"]
