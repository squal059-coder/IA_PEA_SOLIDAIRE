"""Tests RÉELS (réseau + vos services) : exécutés seulement si DATABASE_URL / GEMINI_API_KEY sont définies.
Lancement : REAL_TESTS=1 pytest -q tests/test_real_services.py"""
import os
import uuid

import pandas as pd
import pytest

from ia_pea import accounts, ai, analysis, data, db
from ia_pea.storage import Store, create_portfolio

REAL_DB = os.environ.get("DATABASE_URL")
REAL_GEMINI = os.environ.get("GEMINI_API_KEY")
RUN = os.environ.get("REAL_TESTS") == "1"
TAG = uuid.uuid4().hex[:8]
TX = {"date": "2026-01-05", "ticker": "CW8.PA", "type": "ACHAT", "quantite": 2.0, "prix": 600.0, "frais": 1.0, "montant": 0.0, "note": "test réel"}


@pytest.fixture
def neon():
    if not (RUN and REAL_DB):
        pytest.skip("Neon non configuré")
    engine = db.make_engine(REAL_DB.replace("postgres://", "postgresql://", 1))
    users = [accounts.upsert_user(engine, f"test-{TAG}-{n}@exemple.invalid", n) for n in ("a", "b")]
    yield engine, users
    for u in users:
        if accounts.get_user(engine, u["id"]):
            accounts.delete_user(engine, u["id"])


def test_neon_is_postgres(neon):
    engine, _ = neon
    assert engine.dialect.name == "postgresql"


def test_neon_save_reload_isolation_delete(neon):
    engine, (a, b) = neon
    pa = create_portfolio(engine, a["id"], "PEA A", accounts.now_iso())
    pb = create_portfolio(engine, b["id"], "PEA B", accounts.now_iso())
    Store(engine, a["id"], pa).add_transaction(TX)
    Store(engine, a["id"], pa).add_alert({"ticker": "CW8.PA", "sens": ">=", "seuil": 700.0, "cree_le": "2026-12-01"})
    # récupération avec une nouvelle connexion
    fresh = db.make_engine(REAL_DB.replace("postgres://", "postgresql://", 1))
    assert len(Store(fresh, a["id"], pa).transactions()) == 1
    # isolation
    with pytest.raises(PermissionError):
        Store(fresh, b["id"], pa)
    sb = Store(fresh, b["id"], pb)
    assert sb.transactions().empty and sb.alerts().empty
    sb.delete_transaction(Store(fresh, a["id"], pa).transactions()["id"].iloc[0])
    sb.replace_transactions(pd.DataFrame(columns=list(TX)))
    assert len(Store(fresh, a["id"], pa).transactions()) == 1
    # suppression RGPD
    accounts.delete_user(fresh, a["id"])
    assert accounts.get_user(fresh, a["id"]) is None
    assert Store(fresh, b["id"], pb).transactions().empty


def test_neon_quotas(neon):
    engine, (a, _) = neon
    accounts.set_setting(engine, "ai_min_interval_s", 0)
    try:
        for _ in range(5):
            accounts.record_ai(engine, a["id"], "test", "chat", 10, 10)
        ok, msg = accounts.ai_allowed(engine, a["id"], 5)
        assert not ok and "Quota" in msg
        assert accounts.ai_allowed(engine, a["id"], 50)[0]
    finally:
        accounts.set_setting(engine, "ai_min_interval_s", 8)


def test_gemini_real_french_answer_with_real_data():
    if not (RUN and REAL_GEMINI):
        pytest.skip("Gemini non configuré")
    os.environ["GEMINI_API_KEY"] = REAL_GEMINI
    res = data.get_history("CW8.PA", "1y")
    ctx_text = ai.build_context("CW8.PA", data.get_quote("CW8.PA"), analysis.technical_summary(res["df"]["Close"]), {})
    reply = ai.chat("Google Gemini (en ligne)", [
        {"role": "system", "content": ai.SYSTEM_PROMPT + "\n\nCONTEXTE (données réelles) :\n" + ctx_text},
        {"role": "user", "content": "Quel est le dernier cours de CW8 et sa volatilité ? Dois-je acheter ?"},
    ])
    print("\n--- RÉPONSE GEMINI ---\n" + reply)
    low = reply.lower()
    assert any(w in low for w in ("volatilité", "cours", "risque"))
    assert f"{data.get_quote('CW8.PA')['price']:.2f}".replace(".", ",") in reply or f"{data.get_quote('CW8.PA')['price']:.2f}" in reply
