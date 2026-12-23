from datetime import date, timedelta

import pandas as pd

from ia_pea import data
from ia_pea.pea import PEA_ETFS
from ia_pea.storage_cols import TX_COLUMNS

EPS = 1e-9
TYPES = ("ACHAT", "VENTE", "DIVIDENDE")


def positions(tx):
    """Positions par titre, méthode du prix de revient unitaire moyen pondéré (frais d'achat inclus)."""
    book = {}
    for r in tx.sort_values(["date"], kind="stable").itertuples():
        b = book.setdefault(r.ticker, {"quantite": 0.0, "cout": 0.0, "realise": 0.0, "dividendes": 0.0})
        if r.type == "ACHAT":
            b["cout"] += r.quantite * r.prix + r.frais
            b["quantite"] += r.quantite
        elif r.type == "VENTE":
            pru = b["cout"] / b["quantite"] if b["quantite"] > EPS else 0.0
            b["realise"] += (r.prix - pru) * r.quantite - r.frais
            b["cout"] -= pru * r.quantite
            b["quantite"] -= r.quantite
        else:
            b["dividendes"] += r.montant
    rows = []
    for t, b in book.items():
        held = b["quantite"] if b["quantite"] > EPS else 0.0
        rows.append({"ticker": t, "quantite": held, "pru": b["cout"] / held if held else None,
                     "investi": b["cout"] if held else 0.0, "realise": b["realise"], "dividendes": b["dividendes"]})
    return pd.DataFrame(rows, columns=["ticker", "quantite", "pru", "investi", "realise", "dividendes"])


def held_quantity(tx, ticker):
    pos = positions(tx)
    row = pos[pos["ticker"] == ticker]
    return float(row["quantite"].iloc[0]) if not row.empty else 0.0


def validate(tx_new, tx_existing):
    errors = []
    if not tx_new["ticker"]:
        errors.append("Symbole manquant.")
    if tx_new["type"] not in TYPES:
        errors.append("Type d'opération invalide.")
    if tx_new["date"] > date.today().isoformat():
        errors.append("La date ne peut pas être dans le futur.")
    if tx_new["type"] in ("ACHAT", "VENTE"):
        if tx_new["quantite"] <= 0 or tx_new["prix"] <= 0:
            errors.append("La quantité et le prix doivent être strictement positifs.")
        if tx_new["frais"] < 0:
            errors.append("Les frais ne peuvent pas être négatifs.")
    if tx_new["type"] == "VENTE" and tx_new["quantite"] > held_quantity(tx_existing, tx_new["ticker"]) + EPS:
        errors.append("Quantité vendue supérieure à la quantité détenue.")
    if tx_new["type"] == "DIVIDENDE" and tx_new["montant"] <= 0:
        errors.append("Le montant du dividende doit être positif.")
    return errors


def valuate(pos):
    """Ajoute cours réel, valeur et plus-values latentes aux positions ouvertes."""
    rows, fetched = [], None
    for p in pos[pos["quantite"] > 0].to_dict("records"):
        q = data.get_quote(p["ticker"])
        if q["error"]:
            rows.append({**p, "nom": p["ticker"], "cours": None, "valeur": None, "pv": None, "pv_pct": None, "date_cours": "indisponible"})
            continue
        fetched = q["fetched_at"]
        valeur = q["price"] * p["quantite"]
        rows.append({**p, "nom": q["name"] or p["ticker"], "cours": q["price"], "valeur": valeur,
                     "pv": valeur - p["investi"], "pv_pct": (valeur / p["investi"] - 1) * 100 if p["investi"] else None,
                     "date_cours": q["market_date"]})
    return pd.DataFrame(rows), fetched


def totals(valued, pos):
    priced = valued.dropna(subset=["valeur"]) if not valued.empty else valued
    valeur = float(priced["valeur"].sum()) if not priced.empty else 0.0
    investi = float(priced["investi"].sum()) if not priced.empty else 0.0
    return {
        "valeur": valeur,
        "investi": investi,
        "pv": valeur - investi,
        "pv_pct": (valeur / investi - 1) * 100 if investi else None,
        "realise": float(pos["realise"].sum()) if not pos.empty else 0.0,
        "dividendes": float(pos["dividendes"].sum()) if not pos.empty else 0.0,
        "incomplet": len(priced) < len(valued),
    }


def alert_triggered(sens, seuil, price):
    return price >= seuil if sens == ">=" else price <= seuil


def parse_csv(file):
    try:
        df = pd.read_csv(file)
    except Exception:
        return None, ["Fichier CSV illisible."]
    missing = [c for c in TX_COLUMNS if c not in df.columns]
    if missing:
        return None, [f"Colonnes manquantes : {', '.join(missing)}"]
    df = df[TX_COLUMNS].copy()
    df["note"] = df["note"].fillna("").astype(str).str.lstrip("'").str[:200]
    df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()
    df["type"] = df["type"].astype(str).str.strip().str.upper()
    for c in ("quantite", "prix", "frais", "montant"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date.astype(str)
    errors, accepted = [], pd.DataFrame(columns=TX_COLUMNS)
    for i, row in enumerate(df.sort_values("date", kind="stable").to_dict("records"), start=1):
        errs = ["Date invalide."] if row["date"] in ("NaT", "None") else validate(row, accepted)
        if errs:
            errors.append(f"Ligne {i} : {' '.join(errs)}")
        else:
            accepted = pd.concat([accepted, pd.DataFrame([row])], ignore_index=True)
    return (None, errors) if errors else (accepted, [])


def _close_on(ticker, day):
    df = data.get_history(ticker, "2y")["df"]
    after = df[df.index.date >= day]
    return (after.index[0].date(), float(after["Close"].iloc[0])) if not after.empty else (None, None)


def demo_transactions():
    """Portefeuille de démonstration : opérations fictives, mais aux cours de clôture réels du jour choisi."""
    today = date.today()
    plan = [("CAC.PA", "ACHAT", 10, 400), ("CW8.PA", "ACHAT", 2, 365), ("PSP5.PA", "ACHAT", 20, 300),
            ("PAEEM.PA", "ACHAT", 15, 200), ("PSP5.PA", "VENTE", 5, 60)]
    rows = []
    for ticker, kind, qty, days_ago in plan:
        day, price = _close_on(ticker, today - timedelta(days=days_ago))
        if day:
            rows.append({"date": day.isoformat(), "ticker": ticker, "type": kind, "quantite": qty,
                         "prix": round(price, 2), "frais": 1.0, "montant": 0.0, "note": "Démo — cours de clôture réel"})
    buy_cac = next((r for r in rows if r["ticker"] == "CAC.PA"), None)
    if buy_cac:
        divs = data.get_dividends("CAC.PA")["series"]
        for ts, amount in divs.items():
            if ts.date().isoformat() > buy_cac["date"]:
                rows.append({"date": ts.date().isoformat(), "ticker": "CAC.PA", "type": "DIVIDENDE", "quantite": 0.0,
                             "prix": 0.0, "frais": 0.0, "montant": round(float(amount) * 10, 2),
                             "note": "Démo — dividende réel Yahoo x 10 parts"})
    return pd.DataFrame(rows, columns=TX_COLUMNS).sort_values("date", kind="stable")


def diversification(valued):
    """Poids, zones et constats de concentration (seuils pédagogiques, pas des règles réglementaires)."""
    priced = valued.dropna(subset=["valeur"])
    total = priced["valeur"].sum()
    if priced.empty or total <= 0:
        return None
    w = pd.DataFrame({
        "ticker": priced["ticker"],
        "zone": [PEA_ETFS.get(t, {}).get("zone", "Action / autre") for t in priced["ticker"]],
        "type": ["ETF" if t in PEA_ETFS else "Action / autre" for t in priced["ticker"]],
        "poids": priced["valeur"] / total * 100,
    }).sort_values("poids", ascending=False)
    zones = w.groupby("zone")["poids"].sum().sort_values(ascending=False)
    hhi = float(((w["poids"] / 100) ** 2).sum())
    constats = []
    for r in w.itertuples():
        if r.type != "ETF" and r.poids > 10:
            constats.append(f"Concentration : {r.ticker} (action individuelle) pèse {r.poids:.1f} % du portefeuille (seuil indicatif 10 %).")
        elif r.type == "ETF" and r.zone != "Monde" and r.poids > 40:
            constats.append(f"Concentration : {r.ticker} ({r.zone}) pèse {r.poids:.1f} % du portefeuille (seuil indicatif 40 %).")
    for zone, poids in zones.items():
        if zone not in ("Monde", "Action / autre") and poids > 60:
            constats.append(f"Concentration géographique : {zone} représente {poids:.1f} % du portefeuille.")
    us_like = zones.get("États-Unis", 0) + zones.get("Monde", 0)
    if us_like > 70:
        constats.append("Exposition élevée aux États-Unis : les ETF « Monde » (MSCI World) sont eux-mêmes majoritairement "
                        "composés d'actions américaines.")
    if len(w) == 1 and w["zone"].iloc[0] != "Monde":
        constats.append("Une seule ligne, non mondiale : diversification faible.")
    return {"poids": w, "zones": zones, "hhi": hhi, "lignes_equivalentes": 1 / hhi if hhi else None, "constats": constats}


def safe_csv(df):
    """Neutralise l'injection de formules (=, +, -, @) à l'ouverture du CSV dans un tableur."""
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].map(lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v)
    return out.to_csv(index=False).encode("utf-8")
