from dataclasses import dataclass

import streamlit as st
from sqlalchemy.pool import StaticPool  # noqa: F401  (garantit la dépendance)

from ia_pea import accounts, auth, db
from ia_pea.storage import Store, create_portfolio, list_portfolios


@dataclass
class Ctx:
    mode: str  # "compte", "local", "demo", "suspendu"
    engine: object
    user: dict
    plan: dict

    @property
    def is_admin(self):
        return self.mode in ("compte", "local") and self.user["role"] == "admin"

    @property
    def usage_user_id(self):
        """Identifiant pour les quotas IA (None en démonstration : seul le plafond global s'applique)."""
        return None if self.mode == "demo" else self.user["id"]


def _demo_engine():
    if "demo_engine" not in st.session_state:
        st.session_state["demo_engine"] = db.make_engine("sqlite://")
    return st.session_state["demo_engine"]


def _user_for(engine, email, name, default_plan, force_admin=False):
    key = f"user::{email}"
    if key not in st.session_state:
        st.session_state[key] = accounts.upsert_user(engine, email, name, default_plan, force_admin)["id"]
    return accounts.get_user(engine, st.session_state[key])


def current():
    ident = auth.current_identity()
    if ident:
        engine = db.main_engine()
        user = _user_for(engine, ident["email"], ident["name"], "gratuit")
        if user is None:
            st.session_state.pop(f"user::{ident['email']}", None)
            user = _user_for(engine, ident["email"], ident["name"], "gratuit")
        mode = "suspendu" if user["status"] == "suspendu" else "compte"
    elif auth.local_mode():
        engine = db.main_engine()
        user = _user_for(engine, "local@poste", "Utilisateur local", "premium", force_admin=True)
        mode = "local"
    else:
        engine = _demo_engine()
        user = _user_for(engine, "demo@demo", "Démonstration", "premium")
        mode = "demo"
    return Ctx(mode, engine, user, accounts.get_plan(engine, user["plan"]))


def _ensure_portfolio(ctx):
    pfs = list_portfolios(ctx.engine, ctx.user["id"])
    if pfs:
        return pfs
    pid = create_portfolio(ctx.engine, ctx.user["id"], "Mon PEA", accounts.now_iso())
    if ctx.mode == "demo":
        from ia_pea.portfolio import demo_transactions

        demo = demo_transactions()
        if not demo.empty:
            Store(ctx.engine, ctx.user["id"], pid).replace_transactions(demo)
    return list_portfolios(ctx.engine, ctx.user["id"])


def get_store(ctx):
    pfs = _ensure_portfolio(ctx)
    ids = [p["id"] for p in pfs]
    pid = st.session_state.get("portfolio_id")
    if pid not in ids:
        pid = ids[0]
        st.session_state["portfolio_id"] = pid
    return Store(ctx.engine, ctx.user["id"], pid)
