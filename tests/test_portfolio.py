import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ia_pea import portfolio, report  # noqa: E402
from ia_pea.storage import TX_COLUMNS, Store  # noqa: E402


def _tx(rows):
    return pd.DataFrame([dict(zip(TX_COLUMNS, r)) for r in rows], columns=TX_COLUMNS)


TX = _tx([
    ("2025-01-10", "CW8.PA", "ACHAT", 10, 100.0, 10.0, 0, ""),
    ("2025-03-10", "CW8.PA", "ACHAT", 10, 120.0, 10.0, 0, ""),
    ("2025-06-10", "CW8.PA", "VENTE", 5, 130.0, 5.0, 0, ""),
    ("2025-07-10", "CW8.PA", "DIVIDENDE", 0, 0, 0, 12.5, ""),
])


def test_pru_and_realized():
    p = portfolio.positions(TX).iloc[0]
    assert p["quantite"] == 15
    assert round(p["pru"], 4) == 111.0  # (1000+10+1200+10)/20
    assert round(p["realise"], 2) == 90.0  # (130-111)*5 - 5
    assert round(p["investi"], 2) == 1665.0
    assert p["dividendes"] == 12.5


def test_validation_rules():
    sell = {"date": "2025-08-01", "ticker": "CW8.PA", "type": "VENTE", "quantite": 16, "prix": 1, "frais": 0, "montant": 0, "note": ""}
    assert any("supérieure" in e for e in portfolio.validate(sell, TX))
    future = {**sell, "type": "ACHAT", "quantite": 1, "date": "2999-01-01"}
    assert any("futur" in e for e in portfolio.validate(future, TX))
    ok = {**sell, "quantite": 15}
    assert portfolio.validate(ok, TX) == []


def test_alerts():
    assert portfolio.alert_triggered(">=", 100, 101)
    assert not portfolio.alert_triggered("<=", 100, 101)


def test_csv_roundtrip_and_errors(tmp_path):
    f = tmp_path / "p.csv"
    TX.to_csv(f, index=False)
    df, errors = portfolio.parse_csv(f)
    assert errors == [] and len(df) == 4
    bad = TX.copy()
    bad.loc[2, "quantite"] = 50
    bad.to_csv(f, index=False)
    df, errors = portfolio.parse_csv(f)
    assert df is None and "Ligne 3" in errors[0]


def test_store_persistence(tmp_path):
    path = str(tmp_path / "pf.db")
    s = Store(path)
    s.replace_transactions(TX)
    s.add_alert({"ticker": "CW8.PA", "sens": ">=", "seuil": 700.0, "cree_le": "2026-12-01"})
    s2 = Store(path)
    assert len(s2.transactions()) == 4 and len(s2.alerts()) == 1
    s2.delete_transaction(s2.transactions()["id"].iloc[0])
    assert len(Store(path).transactions()) == 3


def test_pdf_generation():
    from datetime import datetime
    pos = portfolio.positions(TX)
    valued = pos.assign(nom="Amundi MSCI World", cours=120.0, valeur=1800.0, pv=135.0, pv_pct=8.1, date_cours="17/12/2026")
    tot = portfolio.totals(valued, pos)
    pdf = report.portfolio_pdf(valued, tot, TX, "Test — démo €", datetime.now(), datetime.now())
    assert pdf[:4] == b"%PDF" and len(pdf) > 1500
