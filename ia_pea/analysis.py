import math

import pandas as pd

TRADING_DAYS = {"1 mois": 21, "6 mois": 126, "1 an": 252}


def sma(series, window):
    return series.rolling(window).mean()


def rsi(series, window=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / window, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / window, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def performance(series, days):
    if len(series) <= days:
        return None
    return float((series.iloc[-1] / series.iloc[-1 - days] - 1) * 100)


def volatility(series):
    returns = series.pct_change().dropna()
    if len(returns) < 20:
        return None
    return float(returns.std() * math.sqrt(252) * 100)


def max_drawdown(series):
    return float(((series / series.cummax()) - 1).min() * 100)


def risk_level(vol):
    if vol is None:
        return "Indéterminé"
    if vol < 15:
        return "Modéré"
    if vol < 25:
        return "Élevé"
    return "Très élevé"


def technical_summary(close):
    """Indicateurs calculés uniquement à partir de l'historique réel fourni."""
    s200 = sma(close, 200).iloc[-1] if len(close) >= 200 else None
    s50 = sma(close, 50).iloc[-1] if len(close) >= 50 else None
    last_rsi = rsi(close).iloc[-1] if len(close) > 15 else None
    vol = volatility(close)
    return {
        "dernier_cours": float(close.iloc[-1]),
        "perf": {k: performance(close, d) for k, d in TRADING_DAYS.items()},
        "mm50": None if s50 is None or pd.isna(s50) else float(s50),
        "mm200": None if s200 is None or pd.isna(s200) else float(s200),
        "rsi14": None if last_rsi is None or pd.isna(last_rsi) else float(last_rsi),
        "volatilite": vol,
        "drawdown_max": max_drawdown(close),
        "niveau_risque": risk_level(vol),
    }


def observations(summary):
    """Constats factuels (opportunités / risques), jamais des recommandations."""
    pos, neg = [], []
    last, mm50, mm200, r = summary["dernier_cours"], summary["mm50"], summary["mm200"], summary["rsi14"]
    if mm200:
        (pos if last > mm200 else neg).append(
            f"Cours {'au-dessus' if last > mm200 else 'en dessous'} de sa moyenne mobile 200 jours "
            f"({'tendance de fond haussière' if last > mm200 else 'tendance de fond baissière'})."
        )
    if mm50 and mm200:
        (pos if mm50 > mm200 else neg).append(
            f"Moyenne 50 jours {'supérieure' if mm50 > mm200 else 'inférieure'} à la moyenne 200 jours."
        )
    if r is not None:
        if r > 70:
            neg.append(f"RSI à {r:.0f} : zone de surachat, risque de repli à court terme.")
        elif r < 30:
            pos.append(f"RSI à {r:.0f} : zone de survente, rebond technique possible mais non garanti.")
    vol = summary["volatilite"]
    if vol is not None:
        (neg if vol >= 25 else pos).append(f"Volatilité annualisée de {vol:.1f} % (risque {summary['niveau_risque'].lower()}).")
    neg.append(f"Baisse maximale observée sur la période : {summary['drawdown_max']:.1f} %.")
    return pos, neg


def simulate(monthly, years, annual_rate):
    """Versements mensuels capitalisés (formule de la version 1). Hypothèse, pas une prévision."""
    rate = annual_rate / 100 / 12
    capital, rows = 0.0, [{"Année": 0, "Capital": 0.0, "Versé": 0.0}]
    for year in range(1, years + 1):
        for _ in range(12):
            capital = (capital + monthly) * (1 + rate)
        rows.append({"Année": year, "Capital": round(capital, 2), "Versé": float(monthly * 12 * year)})
    return pd.DataFrame(rows)


def risk_profile(age, risque):
    if age < 35 and risque == "élevé":
        return "Profil dynamique"
    if risque == "faible":
        return "Profil prudent"
    return "Profil équilibré"


ALLOCATIONS = {
    "Prudent": {"Monde (CW8 / EWLD)": 80, "États-Unis (PSP5)": 20},
    "Équilibré": {"Monde (CW8 / EWLD)": 60, "États-Unis (PSP5)": 30, "Émergents (PAEEM)": 10},
    "Dynamique": {"Monde (CW8 / EWLD)": 45, "États-Unis (PSP5)": 35, "Émergents (PAEEM)": 20},
}
