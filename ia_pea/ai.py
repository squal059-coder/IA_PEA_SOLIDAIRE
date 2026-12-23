import time

import requests

from ia_pea.config import get_setting

PROVIDERS = {
    "Ollama (local, gratuit)": {
        "url_setting": "OLLAMA_BASE_URL",
        "default_url": "http://localhost:11434/v1",
        "key_setting": None,
        "model_setting": "OLLAMA_MODEL",
        "default_model": "llama3.1",
    },
    "Google Gemini (en ligne)": {
        "url_setting": "GEMINI_BASE_URL",
        "default_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_setting": "GEMINI_API_KEY",
        "model_setting": "GEMINI_MODEL",
        "default_model": "gemini-3.5-flash-lite",
    },
    "Groq (en ligne)": {
        "url_setting": "GROQ_BASE_URL",
        "default_url": "https://api.groq.com/openai/v1",
        "key_setting": "GROQ_API_KEY",
        "model_setting": "GROQ_MODEL",
        "default_model": "llama-3.3-70b-versatile",
    },
}

SYSTEM_PROMPT = """Tu es l'assistant d'IA PEA Solidaire, spécialisé dans l'investissement en PEA (Plan d'Épargne en Actions) en France.
Règles impératives :
- Réponds toujours en français, de façon claire et pédagogique.
- N'invente jamais de chiffre : n'utilise que les données fournies dans le CONTEXTE (avec leur source et leur date). Si une donnée manque, dis-le.
- Ne promets jamais de gain ni de rendement. Rappelle que les performances passées ne préjugent pas des performances futures.
- Tu n'es pas un conseiller en investissement financier (CIF) agréé : tu ne formules JAMAIS de recommandation personnalisée (acheter, vendre, conserver, montant ou pourcentage à investir pour cet utilisateur). Tu expliques, compares, décris les risques et invites l'utilisateur à consulter un professionnel agréé pour toute décision. Tu ne passes aucun ordre.
- Présente systématiquement les opportunités ET les risques.
- Pour l'éligibilité PEA, invite à vérifier le DIC/KID de l'émetteur.
- Quand tu cites un indicateur (RSI, moyenne mobile, volatilité, PER, PRU, TWR...), explique-le simplement pour un débutant.
- Cite la source et la date des données que tu utilises."""


DEMO_AI_LIMIT = 5


class AIError(Exception):
    pass


def provider_status(name):
    """Retourne (prêt: bool, message)."""
    p = PROVIDERS[name]
    if p["key_setting"] and not get_setting(p["key_setting"]):
        return False, f"Clé « {p['key_setting']} » non configurée (voir le README, section Assistant IA)."
    return True, f"Modèle : {get_setting(p['model_setting'], p['default_model'])}"


def chat(name, messages, timeout=90):
    p = PROVIDERS[name]
    base = get_setting(p["url_setting"], p["default_url"]).rstrip("/")
    headers = {"Content-Type": "application/json"}
    if p["key_setting"]:
        key = get_setting(p["key_setting"])
        if not key:
            raise AIError(f"Clé « {p['key_setting']} » non configurée.")
        headers["Authorization"] = f"Bearer {key}"
    payload = {
        "model": get_setting(p["model_setting"], p["default_model"]),
        "messages": messages,
        "temperature": 0.3,
    }
    for attempt in range(2):
        try:
            r = requests.post(f"{base}/chat/completions", json=payload, headers=headers, timeout=timeout)
        except requests.RequestException:
            raise AIError(f"Impossible de joindre le service IA ({name}). Vérifiez qu'il est démarré et accessible.")
        if r.status_code not in (429, 503) or attempt:
            break
        time.sleep(3)
    if r.status_code == 429:
        raise AIError("Quota gratuit du fournisseur d'IA atteint. Réessayez plus tard ou choisissez un autre moteur.")
    if r.status_code == 503:
        raise AIError("Le service IA est momentanément surchargé. Réessayez dans quelques instants.")
    if r.status_code != 200:
        raise AIError(f"Le service IA a répondu avec une erreur (code {r.status_code}).")
    try:
        return r.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError):
        raise AIError("Réponse du service IA illisible.")


def build_context(ticker, quote, summary, info):
    """Contexte factuel transmis à l'IA, construit uniquement à partir de données réelles."""
    if not quote or quote.get("error"):
        return f"Aucune donnée de marché disponible pour {ticker}."
    lines = [
        f"Valeur : {quote.get('name') or ticker} ({ticker})",
        f"Source : Yahoo Finance, cours de clôture du {quote['market_date']}, récupéré le {quote['fetched_at']:%d/%m/%Y %H:%M}",
        f"Dernier cours : {quote['price']:.2f} {quote.get('currency') or ''}",
    ]
    if summary:
        perf = ", ".join(f"{k} : {v:+.1f} %" for k, v in summary["perf"].items() if v is not None)
        lines += [
            f"Performances passées : {perf or 'indisponibles'}",
            f"Moyenne mobile 50 j : {summary['mm50']:.2f}" if summary["mm50"] else "Moyenne mobile 50 j : indisponible",
            f"Moyenne mobile 200 j : {summary['mm200']:.2f}" if summary["mm200"] else "Moyenne mobile 200 j : indisponible",
            f"RSI 14 : {summary['rsi14']:.0f}" if summary["rsi14"] is not None else "RSI 14 : indisponible",
            f"Volatilité annualisée : {summary['volatilite']:.1f} %" if summary["volatilite"] else "Volatilité : indisponible",
            f"Baisse maximale sur 1 an : {summary['drawdown_max']:.1f} %",
        ]
    for label, value in (info or {}).items():
        lines.append(f"{label} : {value}")
    return "\n".join(lines)


def portfolio_context(valued, tot, diversif, fetched_at, deep=False):
    """Résumé factuel du portefeuille de l'utilisateur (données réelles, sans identité)."""
    if valued is None or valued.empty:
        return "Portefeuille de l'utilisateur : aucune position ouverte."
    lines = [f"PORTEFEUILLE DE L'UTILISATEUR (cours Yahoo Finance récupérés le {fetched_at:%d/%m/%Y %H:%M}) :",
             f"Valeur actuelle : {tot['valeur']:.2f} EUR ; investi : {tot['investi']:.2f} EUR ; "
             f"plus/moins-value latente : {tot['pv']:.2f} EUR ({tot['pv_pct'] or 0:+.2f} %) ; "
             f"réalisé : {tot['realise']:.2f} EUR ; dividendes : {tot['dividendes']:.2f} EUR"]
    for r in valued.to_dict("records"):
        lines.append(f"- {r['ticker']} ({r['nom']}) : {r['quantite']:g} titres, PRU {r['pru']:.2f}, cours {r['cours'] or 0:.2f} "
                     f"au {r['date_cours']}, +/- {r['pv_pct'] or 0:+.1f} %")
    if diversif:
        lines.append("Répartition par zone : " + ", ".join(f"{z} {p:.1f} %" for z, p in diversif["zones"].items()))
        lines.append(f"Nombre de lignes équivalentes (inverse de l'indice de Herfindahl) : {diversif['lignes_equivalentes']:.1f}")
        lines += [f"Constat : {c}" for c in diversif["constats"]]
    if deep:
        from ia_pea import analysis, data
        for t in valued["ticker"]:
            df = data.get_history(t, "1y")["df"]
            if not df.empty:
                s = analysis.technical_summary(df["Close"])
                lines.append(f"Analyse {t} : volatilité {s['volatilite'] or 0:.1f} %, baisse max {s['drawdown_max']:.1f} %, "
                             f"RSI {s['rsi14'] or 0:.0f}, risque {s['niveau_risque']}")
    return "\n".join(lines)


def ask(ctx, name, messages, kind="chat"):
    """Appel IA protégé : quota par formule, plafond global, délai anti-abus, journalisation anonyme des volumes."""
    import streamlit as st

    from ia_pea import accounts, auth, db

    if ctx.mode == "suspendu":
        raise AIError("Compte suspendu.")
    if ctx.mode == "demo":
        if auth.auth_configured():
            raise AIError("Connectez-vous avec Google pour utiliser l'assistant IA.")
        if st.session_state.get("demo_ai_count", 0) >= DEMO_AI_LIMIT:
            raise AIError(f"Limite de la démonstration atteinte ({DEMO_AI_LIMIT} questions).")
    usage_engine = db.main_engine()
    ok, msg = accounts.ai_allowed(usage_engine, ctx.usage_user_id, ctx.plan["ai_daily"])
    if not ok:
        raise AIError(msg)
    reply = chat(name, messages)
    accounts.record_ai(usage_engine, ctx.usage_user_id, name, kind, sum(len(m["content"]) for m in messages), len(reply))
    if ctx.mode == "demo":
        st.session_state["demo_ai_count"] = st.session_state.get("demo_ai_count", 0) + 1
    return reply


def remaining(ctx):
    import streamlit as st

    from ia_pea import accounts, db

    if ctx.mode == "demo":
        return DEMO_AI_LIMIT - st.session_state.get("demo_ai_count", 0), DEMO_AI_LIMIT
    return ctx.plan["ai_daily"] - accounts.ai_usage_today(db.main_engine(), ctx.user["id"]), ctx.plan["ai_daily"]
