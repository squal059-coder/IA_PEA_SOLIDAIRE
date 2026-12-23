import pandas as pd

from ia_pea import data

BENCHMARKS = {"CW8.PA": "MSCI World (ETF CW8)", "^FCHI": "CAC 40 (indice)"}


def _closes(tickers, start):
    out = {}
    for t in tickers:
        df = data.get_history(t, "5y")["df"]
        if df.empty:
            continue
        s = df["Close"].copy()
        s.index = s.index.tz_localize(None).normalize()
        out[t] = s[s.index >= start - pd.Timedelta(days=7)]
    return out


def history(tx):
    """Valeur quotidienne réelle du portefeuille, versements nets et indice de performance (TWR, base 100)."""
    tx = tx.copy()
    tx["date"] = pd.to_datetime(tx["date"])
    start = tx["date"].min()
    closes = _closes(sorted(tx.loc[tx["type"] != "DIVIDENDE", "ticker"].unique()), start)
    if not closes:
        return pd.DataFrame(), closes
    prices = pd.DataFrame(closes).sort_index().ffill()
    idx = prices.index[prices.index >= start]
    if len(idx) == 0:
        return pd.DataFrame(), closes
    tx["jour"] = idx[idx.searchsorted(tx["date"]).clip(max=len(idx) - 1)]
    sign = tx["type"].map({"ACHAT": 1, "VENTE": -1}).fillna(0)
    qty = (tx.assign(q=tx["quantite"] * sign).pivot_table(index="jour", columns="ticker", values="q", aggfunc="sum")
           .reindex(idx).fillna(0).cumsum())
    qty = qty.reindex(columns=prices.columns, fill_value=0)
    valeur = (qty * prices.loc[idx]).sum(axis=1)
    flow = tx["quantite"] * tx["prix"] * sign + tx["frais"] * (tx["type"] == "ACHAT") - tx["frais"] * (tx["type"] == "VENTE")
    flows = flow.groupby(tx["jour"]).sum().reindex(idx, fill_value=0)
    divs = tx.loc[tx["type"] == "DIVIDENDE"].groupby("jour")["montant"].sum().reindex(idx, fill_value=0)
    prev = valeur.shift(1).fillna(0)
    ret = pd.Series(0.0, index=idx)
    with_prev = prev > 0
    ret[with_prev] = (valeur[with_prev] + divs[with_prev] - flows[with_prev]) / prev[with_prev] - 1
    first = ~with_prev & (flows > 0)
    ret[first] = (valeur[first] + divs[first]) / flows[first] - 1
    out = pd.DataFrame({
        "valeur": valeur,
        "versements_nets": flows.cumsum(),
        "dividendes": divs.cumsum(),
        "indice": 100 * (1 + ret).cumprod(),
    })
    out["gain"] = out["valeur"] + out["dividendes"] - out["versements_nets"]
    return out, closes


def periodic_returns(index_series, rule):
    s = index_series.resample(rule).last()
    base = pd.concat([pd.Series([100.0], index=[index_series.index[0] - pd.Timedelta(days=1)]), s])
    return (base.pct_change().dropna() * 100).round(2)


def benchmarks(start):
    out = {}
    for t, label in BENCHMARKS.items():
        s = _closes([t], start).get(t)
        if s is not None:
            s = s[s.index >= start]
            if not s.empty:
                out[label] = 100 * s / s.iloc[0]
    return out
