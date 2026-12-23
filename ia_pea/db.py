from pathlib import Path

import streamlit as st
from sqlalchemy import (Boolean, Column, Float, ForeignKey, Integer, MetaData, String, Table, Text, create_engine,
                        insert, select)
from sqlalchemy.pool import StaticPool

from ia_pea.config import get_setting

meta = MetaData()

users = Table(
    "users", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("email", String(320), unique=True, nullable=False),
    Column("name", String(200), nullable=False, default=""),
    Column("role", String(20), nullable=False, default="user"),
    Column("plan", String(20), nullable=False, default="gratuit"),
    Column("status", String(20), nullable=False, default="actif"),
    Column("created_at", String(32), nullable=False),
    Column("last_login", String(32)),
)

plans = Table(
    "plans", meta,
    Column("name", String(20), primary_key=True),
    Column("label", String(60), nullable=False),
    Column("ai_daily", Integer, nullable=False),
    Column("max_portfolios", Integer, nullable=False),
    Column("max_alerts", Integer, nullable=False),
    Column("pdf_full", Boolean, nullable=False),
    Column("ai_deep", Boolean, nullable=False),
    Column("perf_advanced", Boolean, nullable=False),
    Column("price_eur_month", Float),
)

portfolios = Table(
    "portfolios", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("name", String(80), nullable=False),
    Column("created_at", String(32), nullable=False),
)

transactions = Table(
    "transactions", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("portfolio_id", Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("date", String(10), nullable=False),
    Column("ticker", String(32), nullable=False),
    Column("type", String(12), nullable=False),
    Column("quantite", Float, nullable=False, default=0),
    Column("prix", Float, nullable=False, default=0),
    Column("frais", Float, nullable=False, default=0),
    Column("montant", Float, nullable=False, default=0),
    Column("note", Text, nullable=False, default=""),
)

alertes = Table(
    "alertes", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("ticker", String(32), nullable=False),
    Column("sens", String(2), nullable=False),
    Column("seuil", Float, nullable=False),
    Column("cree_le", String(32), nullable=False),
)

ai_usage = Table(
    "ai_usage", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, index=True),
    Column("day", String(10), nullable=False, index=True),
    Column("created_at", String(32), nullable=False),
    Column("provider", String(60), nullable=False),
    Column("kind", String(20), nullable=False),
    Column("chars_in", Integer, nullable=False, default=0),
    Column("chars_out", Integer, nullable=False, default=0),
)

settings = Table(
    "settings", meta,
    Column("key", String(60), primary_key=True),
    Column("value", String(200), nullable=False),
)

subscriptions = Table(
    "subscriptions", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("plan", String(20), nullable=False),
    Column("provider_ref", String(120)),
    Column("status", String(30), nullable=False),
    Column("started_at", String(32), nullable=False),
    Column("canceled_at", String(32)),
)

consents = Table(
    "consents", meta,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("email_alerts", Boolean, nullable=False, default=False),
    Column("updated_at", String(32), nullable=False),
)

alert_notifications = Table(
    "alert_notifications", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, nullable=False, index=True),
    Column("alert_id", Integer, nullable=False, index=True),
    Column("day", String(10), nullable=False),
)

DEFAULT_PLANS = [
    {"name": "gratuit", "label": "Gratuit", "ai_daily": 5, "max_portfolios": 1, "max_alerts": 3,
     "pdf_full": False, "ai_deep": False, "perf_advanced": False, "price_eur_month": None},
    {"name": "premium", "label": "Premium", "ai_daily": 50, "max_portfolios": 5, "max_alerts": 30,
     "pdf_full": True, "ai_deep": True, "perf_advanced": True, "price_eur_month": None},
    {"name": "pro", "label": "Pro (bientôt)", "ai_daily": 200, "max_portfolios": 20, "max_alerts": 100,
     "pdf_full": True, "ai_deep": True, "perf_advanced": True, "price_eur_month": None},
]

DEFAULT_SETTINGS = {"ai_global_daily_cap": "200", "ai_min_interval_s": "8", "ai_cost_per_1k_tokens_eur": "0"}


def init(engine):
    meta.create_all(engine)
    with engine.begin() as c:
        names = {r.name for r in c.execute(select(plans.c.name))}
        new_plans = [p for p in DEFAULT_PLANS if p["name"] not in names]
        if new_plans:
            c.execute(insert(plans), new_plans)
        existing = {r.key for r in c.execute(select(settings.c.key))}
        missing = [{"key": k, "value": v} for k, v in DEFAULT_SETTINGS.items() if k not in existing]
        if missing:
            c.execute(insert(settings), missing)
    return engine


def make_engine(url):
    if url.startswith("sqlite") and ":memory:" not in url and url != "sqlite://":
        Path(url.split("///", 1)[1]).parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    if url in ("sqlite://", "sqlite:///:memory:"):
        kwargs["poolclass"] = StaticPool
    return init(create_engine(url, **kwargs))


def database_url():
    url = get_setting("DATABASE_URL")
    if url:
        return url.replace("postgres://", "postgresql://", 1)
    return f"sqlite:///{Path(get_setting('DATA_DIR', 'data')) / 'ia_pea.db'}"


def is_remote():
    return database_url().startswith("postgresql")


@st.cache_resource(show_spinner=False)
def _engine(url):
    return make_engine(url)


def main_engine():
    return _engine(database_url())
