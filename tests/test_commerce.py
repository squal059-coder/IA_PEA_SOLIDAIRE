"""Abonnements (Stripe mode test), consentements, alertes e-mail, CSV sécurisé, bilan PDF."""
from email.message import EmailMessage

import pandas as pd
import pytest

from ia_pea import accounts, billing, db, portfolio, report
from ia_pea.storage import Store, create_portfolio


@pytest.fixture
def engine(tmp_path):
    return db.make_engine(f"sqlite:///{tmp_path / 'c.db'}")


def test_three_plans_seeded(engine):
    assert [p["name"] for p in accounts.list_plans(engine)] == ["gratuit", "premium", "pro"]


def test_billing_refuses_live_keys(monkeypatch):
    monkeypatch.setenv("PAYMENTS_MODE", "test")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_live_xxx")
    assert not billing.enabled()
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_xxx")
    assert billing.enabled()
    with pytest.raises(billing.BillingError):
        billing.verify_checkout("cs_live_abc", {"id": 1})


def test_verify_checkout_checks_owner(monkeypatch):
    monkeypatch.setenv("PAYMENTS_MODE", "test")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_xxx")
    fake = {"client_reference_id": "2", "status": "complete", "metadata": {"plan": "premium"}, "subscription": "sub_1"}
    monkeypatch.setattr(billing, "_call", lambda *a, **k: fake)
    with pytest.raises(billing.BillingError):
        billing.verify_checkout("cs_test_abc", {"id": 1})
    assert billing.verify_checkout("cs_test_abc", {"id": 2}) == ("premium", "sub_1")


def test_subscription_lifecycle(engine):
    u = accounts.upsert_user(engine, "sub@test.fr", "S")
    accounts.activate_subscription(engine, u["id"], "premium", "sub_1")
    accounts.activate_subscription(engine, u["id"], "premium", "sub_1")  # idempotent
    assert accounts.get_user(engine, u["id"])["plan"] == "premium"
    assert len(accounts.list_subscriptions(engine)) == 1
    accounts.request_cancel(engine, u["id"])
    assert accounts.active_subscription(engine, u["id"])["status"] == "résiliation demandée"
    accounts.end_subscription(engine, u["id"])
    assert accounts.get_user(engine, u["id"])["plan"] == "gratuit" and accounts.active_subscription(engine, u["id"]) is None


def test_email_alerts_only_with_consent(engine, monkeypatch):
    from scripts import check_alerts

    monkeypatch.setenv("SMTP_FROM", "alertes@test.fr")
    monkeypatch.setattr(check_alerts.data, "get_quote", lambda t: {"error": None, "price": 700.0, "currency": "EUR", "market_date": "17/12/2026"})
    users = [accounts.upsert_user(engine, f"{n}@test.fr", n) for n in ("oui", "non")]
    for u in users:
        pid = create_portfolio(engine, u["id"], "P", accounts.now_iso())
        Store(engine, u["id"], pid).add_alert({"ticker": "CW8.PA", "sens": ">=", "seuil": 600.0, "cree_le": "2026-12-01"})
    accounts.set_consent(engine, users[0]["id"], True)
    outbox = []
    assert check_alerts.run(engine, outbox.append) == 1
    assert outbox[0]["To"] == "oui@test.fr" and "pas un conseil" in outbox[0].get_content()
    assert check_alerts.run(engine, outbox.append) == 0  # pas de doublon le même jour
    accounts.set_consent(engine, users[0]["id"], False)
    assert check_alerts.pending(engine) == []
    assert isinstance(outbox[0], EmailMessage)


def test_csv_export_neutralises_formulas():
    df = pd.DataFrame({"note": ["=HYPERLINK(\"x\")", "ok"], "ticker": ["CW8.PA", "@SUM"]})
    text = portfolio.safe_csv(df).decode()
    assert "'=HYPERLINK" in text and "'@SUM" in text


def test_monthly_pdf():
    from datetime import datetime
    pdf = report.monthly_pdf("**Bilan** : volatilité modérée — 100 €", "Démo", datetime.now())
    assert pdf[:4] == b"%PDF"


def test_delete_user_removes_consent_and_subscription(engine):
    u = accounts.upsert_user(engine, "gone@test.fr", "G")
    accounts.set_consent(engine, u["id"], True)
    accounts.activate_subscription(engine, u["id"], "premium", "sub_x")
    accounts.delete_user(engine, u["id"])
    assert not accounts.get_consent(engine, u["id"]) and accounts.list_subscriptions(engine) == []
