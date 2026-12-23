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
        "default_model": "gemini-2.5-flash",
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
- Tu ne donnes pas de conseil en investissement personnalisé et tu ne passes aucun ordre : tu expliques, compares et présentes les risques.
- Présente systématiquement les opportunités ET les risques.
- Pour l'éligibilité PEA, invite à vérifier le DIC/KID de l'émetteur."""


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
    try:
        r = requests.post(f"{base}/chat/completions", json=payload, headers=headers, timeout=timeout)
    except requests.RequestException:
        raise AIError(f"Impossible de joindre le service IA ({name}). Vérifiez qu'il est démarré et accessible.")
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
