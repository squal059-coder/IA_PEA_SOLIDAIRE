"""Tests de fumée : chaque page s'affiche sans erreur avec des données réelles (réseau requis)."""
import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["dashboard", "recherche", "analyse", "assistant", "simulateur", "historique", "export_pdf"]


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
