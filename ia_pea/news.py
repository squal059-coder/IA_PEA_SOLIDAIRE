import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import yfinance as yf

PARIS = ZoneInfo("Europe/Paris")
NEWS_NOTICE = ("Sources : Google Actualités (flux RSS) et Yahoo Finance. Titres et extraits reproduits tels que publiés ; "
               "ces flux sont réservés à un usage personnel non commercial.")


def _clean(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


@st.cache_data(ttl=1800, show_spinner=False)
def google_news(query, limit=8):
    url = f"https://news.google.com/rss/search?q={quote(query)}&hl=fr&gl=FR&ceid=FR:fr"
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0 IA-PEA-Solidaire"})
        r.raise_for_status()
        root = ET.fromstring(r.content)
    except Exception as e:
        return {"items": [], "error": f"Google Actualités indisponible ({type(e).__name__})."}
    items = []
    for it in root.iter("item"):
        src = it.find("source")
        try:
            published = parsedate_to_datetime(it.findtext("pubDate")).astimezone(PARIS)
        except Exception:
            published = None
        items.append({"titre": it.findtext("title", ""), "lien": it.findtext("link", ""), "source": src.text if src is not None else "Google Actualités",
                      "date": published, "extrait": _clean(it.findtext("description", ""))[:400], "flux": "Google Actualités"})
    return {"items": items[:limit], "error": None}


@st.cache_data(ttl=1800, show_spinner=False)
def yahoo_news(ticker, limit=6):
    try:
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return {"items": [], "error": "Actualités Yahoo Finance indisponibles."}
    items = []
    for n in raw[:limit]:
        c = n.get("content", n)
        try:
            published = datetime.fromisoformat(str(c.get("pubDate")).replace("Z", "+00:00")).astimezone(PARIS)
        except Exception:
            published = None
        items.append({"titre": c.get("title", ""), "lien": (c.get("canonicalUrl") or {}).get("url", ""),
                      "source": (c.get("provider") or {}).get("displayName", "Yahoo Finance"), "date": published,
                      "extrait": _clean(c.get("summary", ""))[:400], "flux": "Yahoo Finance"})
    return {"items": items, "error": None}


def for_ticker(ticker, query):
    g, y = google_news(query), yahoo_news(ticker)
    seen, items = set(), []
    for it in g["items"] + y["items"]:
        key = it["titre"].lower()[:80]
        if it["titre"] and key not in seen:
            seen.add(key)
            items.append(it)
    items.sort(key=lambda i: i["date"] or datetime.min.replace(tzinfo=PARIS), reverse=True)
    return items, [e for e in (g["error"], y["error"]) if e]
