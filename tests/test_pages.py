"""Tests de fumée et parcours : données réelles (réseau requis)."""
import pytest
from streamlit.testing.v1 import AppTest

from ia_pea import accounts, auth, db

PAGES = ["dashboard", "recherche", "analyse", "assistant", "simulateur", "historique", "export_pdf", "portefeuille",
         "actualites", "compte", "admin", "accueil", "abonnements", "aide", "legal"]
TX_BTN = "FormSubmitter:pf_tx_form-Enregistrer l'opération"
ALERT_BTN = "FormSubmitter:pf_alert_form-Créer l'alerte"


def _runner(page):
    import importlib
    import sys
    sys.path.insert(0, ".")
    importlib.import_module(f"ia_pea.views.{page}").render()


def _app(page, timeout=120):
    return AppTest.from_function(_runner, args=(page,), default_timeout=timeout).run()


def _login(monkeypatch, email, name="Test"):
    monkeypatch.setattr(auth, "current_identity", lambda: {"email": email, "name": name})


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_demo(page):
    assert not _app(page).exception


def test_full_app_renders():
    at = AppTest.from_file(str(__import__("pathlib").Path(__file__).resolve().parents[1] / "app.py"), default_timeout=90).run()
    assert not at.exception
    assert any("Comprenez votre PEA" in m.value for m in at.markdown)


def test_dashboard_shows_real_quotes_with_source():
    at = _app("dashboard")
    df = at.dataframe[0].value
    assert len(df) >= 4 and (df["Dernier cours"] > 0).all()
    assert any("Yahoo Finance" in c.value for c in at.caption)


def test_search_and_analyse():
    at = _app("recherche")
    at.text_input(key="search_q").input("Air Liquide").run()
    assert "AI.PA" in list(at.dataframe[0].value["Symbole"])
    at = _app("analyse")
    at.text_input(key="analyse_ticker").input("AI.PA").run()
    assert not at.exception and len(at.metric) == 8


def test_simulator_saves_history():
    at = _app("simulateur", 30)
    at.button(key="prof_save_btn").click().run()
    assert len(at.session_state["historique"]) == 1


def test_demo_portfolio_with_real_prices():
    at = _app("portefeuille")
    assert not at.exception
    assert any("démonstration" in w.value for w in at.warning)
    positions = at.dataframe[0].value
    assert set(positions["Symbole"]) >= {"CW8.PA", "PSP5.PA"}
    assert (positions["Cours (€)"] > 0).all()
    at.text_input(key="pf_alert_ticker").input("CW8.PA")
    at.number_input(key="pf_alert_seuil").set_value(1.0)
    at.button(key=ALERT_BTN).click().run()
    assert any("CW8.PA : cours" in e.value for e in at.error)


def test_demo_performance_and_benchmarks():
    at = _app("portefeuille")
    labels = [m.label for m in at.metric]
    assert "Versements nets" in labels and "Performance hors versements" in labels
    assert len(at.get("plotly_chart")) >= 4  # diversification x2 + valeur + comparaison


def test_oversell_is_rejected():
    at = _app("portefeuille")
    at.selectbox(key="pf_tx_type").select("VENTE")
    at.text_input(key="pf_tx_ticker").input("CW8.PA")
    at.number_input(key="pf_tx_qty").set_value(999.0)
    at.number_input(key="pf_tx_price").set_value(10.0)
    at.button(key=TX_BTN).click().run()
    assert any("supérieure" in e.value for e in at.error)


def test_logged_user_persistent_and_isolated(monkeypatch):
    _login(monkeypatch, "alice@test.fr", "Alice")
    at = _app("portefeuille")
    assert any("alice@test.fr" in s.value for s in at.success)
    at.text_input(key="pf_tx_ticker").input("CW8.PA")
    at.number_input(key="pf_tx_qty").set_value(1.0)
    at.number_input(key="pf_tx_price").set_value(600.0)
    at.button(key=TX_BTN).click().run()
    assert not at.exception
    at2 = _app("portefeuille")  # nouvelle session, même utilisateur : données persistées
    assert list(at2.dataframe[0].value["Symbole"]) == ["CW8.PA"]
    _login(monkeypatch, "bob@test.fr", "Bob")
    at3 = _app("portefeuille")  # autre utilisateur : portefeuille vide
    assert any("Aucune position" in i.value for i in at3.info)


def test_free_plan_limits(monkeypatch):
    _login(monkeypatch, "free@test.fr")
    at = _app("portefeuille")
    at.text_input(key="pf_tx_ticker").input("CW8.PA")
    at.number_input(key="pf_tx_qty").set_value(1.0)
    at.number_input(key="pf_tx_price").set_value(600.0)
    at.selectbox(key="pf_tx_type").select("ACHAT")
    at.date_input(key="pf_tx_date").set_value(__import__("datetime").date(2026, 6, 1))
    at.button(key=TX_BTN).click().run()
    for seuil in (1.0, 2.0, 3.0, 4.0):
        at.text_input(key="pf_alert_ticker").input("CW8.PA")
        at.number_input(key="pf_alert_seuil").set_value(seuil)
        at.button(key=ALERT_BTN).click().run()
    assert any("3 alertes maximum" in e.value for e in at.error)
    assert any("Premium" in i.value for i in at.info)  # performances avancées réservées


def test_admin_page_access(monkeypatch):
    _login(monkeypatch, "user@test.fr")
    at = _app("admin")
    assert any("réservé" in e.value for e in at.error)
    _login(monkeypatch, "admin@test.fr")
    at = _app("admin")
    assert not at.exception and not at.error
    emails = list(at.dataframe[0].value["E-mail"])
    assert "admin@test.fr" in emails


def test_account_export_and_delete(monkeypatch):
    _login(monkeypatch, "del@test.fr")
    _app("portefeuille")
    at = _app("compte")
    assert not at.exception
    at.text_input(key="account_delete_confirm").input("SUPPRIMER").run()
    monkeypatch.setattr(auth, "auth_configured", lambda: False)
    at.button(key="account_delete_btn").click().run()
    assert any("supprimé" in s.value for s in at.success)
    emails = [u["email"] for u in accounts.admin_users(db.main_engine())]
    assert "del@test.fr" not in emails


def test_suspended_user_blocked(monkeypatch):
    _login(monkeypatch, "sus@test.fr")
    _app("portefeuille")
    engine = db.main_engine()
    uid = next(u["id"] for u in accounts.admin_users(engine) if u["email"] == "sus@test.fr")
    accounts.admin_update_user(engine, uid, status="suspendu")
    at = _app("portefeuille")
    assert any("suspendu" in e.value for e in at.error)


def test_news_page_real_sources():
    at = _app("actualites")
    assert not at.exception
    assert any("Google Actualités" in c.value for c in at.caption)
