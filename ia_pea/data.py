from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import yfinance as yf

SOURCE = "Yahoo Finance (via yfinance) — cours différés"
PARIS = ZoneInfo("Europe/Paris")

INFO_FIELDS = {
    "longName": "Nom",
    "quoteType": "Type",
    "sector": "Secteur",
    "industry": "Industrie",
    "country": "Pays",
    "currency": "Devise",
    "marketCap": "Capitalisation",
    "totalAssets": "Encours (ETF)",
    "trailingPE": "PER (12 mois glissants)",
    "forwardPE": "PER prévisionnel",
    "priceToBook": "Cours / valeur comptable",
    "dividendYield": "Rendement du dividende (%)",
    "profitMargins": "Marge nette",
    "returnOnEquity": "Rentabilité des capitaux propres",
    "debtToEquity": "Dette / capitaux propres",
    "revenueGrowth": "Croissance du chiffre d'affaires",
    "beta": "Bêta",
    "fiftyTwoWeekLow": "Plus bas 52 semaines",
    "fiftyTwoWeekHigh": "Plus haut 52 semaines",
}


def _now():
    return datetime.now(PARIS)


@st.cache_data(ttl=900, show_spinner=False)
def get_history(ticker, period="1y"):
    """Historique de cours réel. Retourne dict(df, currency, name, error, fetched_at)."""
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period, auto_adjust=False)
        meta = t.history_metadata or {}
    except Exception as e:
        return {"df": pd.DataFrame(), "currency": None, "name": None, "error": str(e), "fetched_at": _now()}
    df = df.dropna(subset=["Close"]) if not df.empty else df
    error = None if not df.empty else "Aucune donnée disponible pour ce symbole."
    return {
        "df": df,
        "currency": meta.get("currency"),
        "name": meta.get("longName") or meta.get("shortName"),
        "error": error,
        "fetched_at": _now(),
    }


def get_quote(ticker):
    res = get_history(ticker, "1mo")
    df = res["df"]
    if df.empty:
        return {"ticker": ticker, "error": res["error"]}
    last = df["Close"].iloc[-1]
    prev = df["Close"].iloc[-2] if len(df) > 1 else None
    return {
        "ticker": ticker,
        "name": res["name"],
        "price": float(last),
        "change_pct": float((last / prev - 1) * 100) if prev else None,
        "currency": res["currency"],
        "market_date": df.index[-1].strftime("%d/%m/%Y"),
        "fetched_at": res["fetched_at"],
        "error": None,
    }


@st.cache_data(ttl=3600, show_spinner=False)
def get_info(ticker):
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception as e:
        return {"error": str(e), "fetched_at": _now(), "fields": {}}
    fields = {label: info.get(key) for key, label in INFO_FIELDS.items() if info.get(key) is not None}
    return {"error": None, "fetched_at": _now(), "fields": fields}


@st.cache_data(ttl=3600, show_spinner=False)
def search(query):
    try:
        quotes = yf.Search(query, max_results=12, news_count=0).quotes
    except Exception as e:
        return {"error": str(e), "results": []}
    results = [
        {
            "symbol": q.get("symbol"),
            "name": q.get("longname") or q.get("shortname"),
            "type": q.get("quoteType"),
            "exchange": q.get("exchange"),
            "exchange_name": q.get("exchDisp"),
        }
        for q in quotes
        if q.get("quoteType") in ("EQUITY", "ETF")
    ]
    return {"error": None, "results": results}


@st.cache_data(ttl=86400, show_spinner=False)
def get_dividends(ticker):
    try:
        s = yf.Ticker(ticker).dividends
    except Exception as e:
        return {"series": pd.Series(dtype=float), "error": str(e), "fetched_at": _now()}
    return {"series": s, "error": None, "fetched_at": _now()}
