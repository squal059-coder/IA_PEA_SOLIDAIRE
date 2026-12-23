"""Sécurité : isolation des données entre utilisateurs, rôles, quotas IA, suppression RGPD."""
import json

import pandas as pd
import pytest
from sqlalchemy import func, select

from ia_pea import accounts, db
from ia_pea.storage import Store, create_portfolio, delete_portfolio, list_portfolios
from ia_pea.storage_cols import TX_COLUMNS

TX = {"date": "2026-01-05", "ticker": "CW8.PA", "type": "ACHAT", "quantite": 2.0, "prix": 600.0, "frais": 1.0, "montant": 0.0, "note": "secret A"}
ALERT = {"ticker": "CW8.PA", "sens": ">=", "seuil": 700.0, "cree_le": "2026-12-01"}


@pytest.fixture
def setup(tmp_path):
    engine = db.make_engine(f"sqlite:///{tmp_path / 'sec.db'}")
    a = accounts.upsert_user(engine, "alice@test.fr", "Alice")
    b = accounts.upsert_user(engine, "bob@test.fr", "Bob")
    pa = create_portfolio(engine, a["id"], "PEA Alice", accounts.now_iso())
    pb = create_portfolio(engine, b["id"], "PEA Bob", accounts.now_iso())
    sa, sb = Store(engine, a["id"], pa), Store(engine, b["id"], pb)
    sa.add_transaction(TX)
    sa.add_alert(ALERT)
    return engine, a, b, pa, pb, sa, sb


def test_user_cannot_open_other_portfolio(setup):
    engine, a, b, pa, pb, sa, sb = setup
    with pytest.raises(PermissionError):
        Store(engine, b["id"], pa)
    with pytest.raises(PermissionError):
        delete_portfolio(engine, b["id"], pa)


def test_user_sees_only_own_data(setup):
    engine, a, b, pa, pb, sa, sb = setup
    assert sb.transactions().empty and sb.alerts().empty
    assert len(sa.transactions()) == 1 and len(sa.alerts()) == 1
    assert [p["name"] for p in list_portfolios(engine, b["id"])] == ["PEA Bob"]


def test_user_cannot_delete_other_rows_by_id(setup):
    engine, a, b, pa, pb, sa, sb = setup
    sb.delete_transaction(sa.transactions()["id"].iloc[0])
    sb.delete_alert(sa.alerts()["id"].iloc[0])
    sb.replace_transactions(pd.DataFrame(columns=TX_COLUMNS))
    assert len(sa.transactions()) == 1 and len(sa.alerts()) == 1


def test_admin_role_only_from_configured_email(setup):
    engine, a, *_ = setup
    assert a["role"] == "user" and a["plan"] == "gratuit"
    admin = accounts.upsert_user(engine, "Admin@Test.fr", "Admin")
    assert admin["role"] == "admin"


def test_admin_listing_has_no_financial_data(setup):
    engine, *_ = setup
    rows = accounts.admin_users(engine)
    blob = json.dumps(rows)
    assert "secret A" not in blob and "600" not in blob and "CW8" not in blob
    assert set(rows[0]) == {"id", "email", "name", "role", "plan", "status", "created_at", "last_login", "ia_30j", "portefeuilles"}


def test_ai_quota_and_global_cap(setup):
    engine, a, b, *_ = setup
    accounts.set_setting(engine, "ai_min_interval_s", 0)
    for _ in range(5):
        assert accounts.ai_allowed(engine, a["id"], 5)[0]
        accounts.record_ai(engine, a["id"], "test", "chat", 100, 100)
    ok, msg = accounts.ai_allowed(engine, a["id"], 5)
    assert not ok and "Quota" in msg
    accounts.set_setting(engine, "ai_global_daily_cap", 5)
    ok, msg = accounts.ai_allowed(engine, b["id"], 50)
    assert not ok and "global" in msg


def test_ai_rate_limit(setup):
    engine, a, *_ = setup
    accounts.record_ai(engine, a["id"], "test", "chat", 1, 1)
    ok, msg = accounts.ai_allowed(engine, a["id"], 5)
    assert not ok and "patienter" in msg


def test_export_and_delete_account(setup):
    engine, a, b, pa, pb, sa, sb = setup
    accounts.record_ai(engine, a["id"], "test", "chat", 1, 1)
    data = json.loads(accounts.export_user_data(engine, a["id"]))
    assert data["profil"]["email"] == "alice@test.fr" and data["portefeuilles"][0]["operations"][0]["note"] == "secret A"
    accounts.delete_user(engine, a["id"])
    assert accounts.get_user(engine, a["id"]) is None
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(db.transactions)).scalar() == 0
        assert c.execute(select(func.count()).select_from(db.alertes)).scalar() == 0
        assert c.execute(select(db.ai_usage.c.user_id)).scalar() is None
    assert accounts.get_user(engine, b["id"]) is not None


def test_admin_update_validation(setup):
    engine, a, *_ = setup
    with pytest.raises(ValueError):
        accounts.admin_update_user(engine, a["id"], role="superadmin")
    accounts.admin_update_user(engine, a["id"], plan="premium", status="suspendu")
    u = accounts.get_user(engine, a["id"])
    assert u["plan"] == "premium" and u["status"] == "suspendu"


def test_persistence_across_engines(tmp_path):
    url = f"sqlite:///{tmp_path / 'p.db'}"
    e1 = db.make_engine(url)
    u = accounts.upsert_user(e1, "x@test.fr", "X")
    pid = create_portfolio(e1, u["id"], "P", accounts.now_iso())
    Store(e1, u["id"], pid).add_transaction(TX)
    e2 = db.make_engine(url)
    assert len(Store(e2, u["id"], pid).transactions()) == 1
