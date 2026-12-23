"""Tests de fumée : chaque page s'affiche sans erreur avec des données réelles (réseau requis)."""
import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["dashboard", "recherche", "analyse", "assistant", "simulateur", "historique", "export_pdf", "portefeuille"]


def _runner(page):
    import importlib
    import sys
    sys.path.insert(0, ".")
    importlib.import_module(f"ia_pea.views.{page}").render()


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page):
    at = AppTest.from_function(_runner, args=(page,), default_timeout=90).run()
    assert not at.exception, at.exception


def test_full_app_renders():
    at = AppTest.from_file("app.py", default_timeout=90).run()
    assert not at.exception
    assert at.title[0].value.startswith("📊 Dashboard")


def test_dashboard_shows_real_quotes_with_source():
    at = AppTest.from_function(_runner, args=("dashboard",), default_timeout=90).run()
    df = at.dataframe[0].value
    assert len(df) >= 4 and (df["Dernier cours"] > 0).all()
    assert any("Yahoo Finance" in c.value for c in at.caption)


def test_search_and_analyse():
    at = AppTest.from_function(_runner, args=("recherche",), default_timeout=90).run()
    at.text_input(key="search_q").input("Air Liquide").run()
    assert "AI.PA" in list(at.dataframe[0].value["Symbole"])
    at = AppTest.from_function(_runner, args=("analyse",), default_timeout=90).run()
    at.text_input(key="analyse_ticker").input("AI.PA").run()
    assert not at.exception and len(at.metric) == 8


def test_simulator_saves_history():
    at = AppTest.from_function(_runner, args=("simulateur",), default_timeout=30).run()
    at.button(key="prof_save_btn").click().run()
    assert len(at.session_state["historique"]) == 1


def test_demo_portfolio_with_real_prices():
    at = AppTest.from_function(_runner, args=("portefeuille",), default_timeout=120).run()
    assert not at.exception
    assert any("démonstration" in w.value for w in at.warning)
    positions = at.dataframe[0].value
    assert set(positions["Symbole"]) >= {"CW8.PA", "PSP5.PA"}
    assert (positions["Cours (€)"] > 0).all()
    assert len(at.metric) == 6
    tx_count = len(at.session_state["demo_store"].transactions())
    at.text_input(key="pf_tx_ticker").input("EWLD.PA")
    at.number_input(key="pf_tx_qty").set_value(3.0)
    at.number_input(key="pf_tx_price").set_value(40.0)
    at.button(key="FormSubmitter:pf_tx_form-Enregistrer l'opération").click().run()
    assert len(at.session_state["demo_store"].transactions()) == tx_count + 1
    at.text_input(key="pf_alert_ticker").input("CW8.PA")
    at.number_input(key="pf_alert_seuil").set_value(1.0)
    at.button(key="FormSubmitter:pf_alert_form-Créer l'alerte").click().run()
    assert not at.exception
    assert any("CW8.PA : cours" in e.value for e in at.error)


def test_oversell_is_rejected():
    at = AppTest.from_function(_runner, args=("portefeuille",), default_timeout=120).run()
    at.selectbox(key="pf_tx_type").select("VENTE")
    at.text_input(key="pf_tx_ticker").input("CW8.PA")
    at.number_input(key="pf_tx_qty").set_value(999.0)
    at.number_input(key="pf_tx_price").set_value(10.0)
    at.button(key="FormSubmitter:pf_tx_form-Enregistrer l'opération").click().run()
    assert any("supérieure" in e.value for e in at.error)


def test_pdf_page():
    at = AppTest.from_function(_runner, args=("export_pdf",), default_timeout=120).run()
    assert not at.exception


def test_local_mode_persists(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_MODE", "local")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = AppTest.from_function(_runner, args=("portefeuille",), default_timeout=120).run()
    assert any("Mode local" in s.value for s in at.success)
    at.text_input(key="pf_tx_ticker").input("CW8.PA")
    at.number_input(key="pf_tx_qty").set_value(1.0)
    at.number_input(key="pf_tx_price").set_value(600.0)
    at.button(key="FormSubmitter:pf_tx_form-Enregistrer l'opération").click().run()
    from ia_pea.storage import Store
    assert len(Store(str(tmp_path / "portefeuille.db")).transactions()) == 1
