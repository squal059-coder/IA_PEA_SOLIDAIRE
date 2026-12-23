import streamlit as st

from ia_pea import ai, analysis, data, portfolio, session
from ia_pea.config import get_setting

SUGGESTIONS = [
    "Analyse la diversification et les risques de mon portefeuille.",
    "Y a-t-il des concentrations excessives dans mon portefeuille ?",
    "Explique-moi simplement le RSI et la volatilité.",
    "Quelle est la différence entre un ETF capitalisant et distribuant ?",
]


def _value_context(ticker):
    if not ticker:
        return ""
    res = data.get_history(ticker, "1y")
    summary = analysis.technical_summary(res["df"]["Close"]) if not res["df"].empty else None
    return ai.build_context(ticker, data.get_quote(ticker), summary, data.get_info(ticker)["fields"])


def _portfolio_context(ctx, deep):
    tx = session.get_store(ctx).transactions()
    pos = portfolio.positions(tx)
    valued, fetched = portfolio.valuate(pos)
    if valued.empty:
        return "Portefeuille de l'utilisateur : vide."
    return ai.portfolio_context(valued, portfolio.totals(valued, pos), portfolio.diversification(valued), fetched or data._now(), deep)


def _settings(ctx):
    names = list(ai.PROVIDERS)
    preferred = get_setting("AI_PROVIDER")
    index = next((i for i, n in enumerate(names) if preferred and preferred.lower() in n.lower()), 1)
    c1, c2 = st.columns([2, 1])
    provider = c1.selectbox("Moteur d'IA", names, index=index, key="ai_provider")
    ticker = c2.text_input("Valeur analysée (optionnel)", value=st.session_state.get("ticker", ""), key="ai_ticker").strip().upper()
    c1, c2 = st.columns(2)
    use_pf = c1.toggle("Inclure mon portefeuille", value=True, key="ai_use_pf")
    deep = c2.toggle("Analyse approfondie", value=False, key="ai_deep", disabled=not ctx.plan["ai_deep"],
                     help=None if ctx.plan["ai_deep"] else "Disponible avec la formule Premium.")
    ready, msg = ai.provider_status(provider)
    left, total = ai.remaining(ctx)
    (st.caption if ready else st.warning)(f"{msg} · Questions restantes aujourd'hui : {max(left, 0)}/{total}")
    return provider, ticker, use_pf, deep, ready


def _answer(ctx, provider, ticker, use_pf, deep, history):
    parts = [_portfolio_context(ctx, deep) if use_pf else "", _value_context(ticker)]
    context = "\n\n".join(p for p in parts if p) or "Aucune donnée spécifique : réponds de manière générale et pédagogique."
    messages = [{"role": "system", "content": ai.SYSTEM_PROMPT + "\n\nCONTEXTE (données réelles) :\n" + context}]
    return ai.ask(ctx, provider, messages + history[-10:], kind="portefeuille" if use_pf else "chat")


def _suggestions():
    cols = st.columns(2)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 2].button(s, key=f"ai_sugg_{i}", width="stretch"):
            return s
    return None


def render():
    st.title("🤖 Assistant IA")
    st.write("Posez vos questions en français. L'assistant s'appuie uniquement sur des données réelles et datées ; "
             "il ne passe aucun ordre et ne promet aucun rendement.")
    ctx = session.current()
    if ctx.mode == "suspendu":
        st.error("Compte suspendu.")
        return
    provider, ticker, use_pf, deep, ready = _settings(ctx)
    history = st.session_state.setdefault("chat", [])
    if history and st.button("Effacer la conversation", key="ai_clear_btn"):
        history.clear()
    question = _suggestions() if not history else None
    for m in history:
        st.chat_message(m["role"]).write(m["content"])
    question = st.chat_input("Ex. : Quels sont les risques de mon portefeuille ?", disabled=not ready) or question
    if not question or not ready:
        return
    history.append({"role": "user", "content": question})
    st.chat_message("user").write(question)
    with st.chat_message("assistant"), st.spinner("Réflexion…"):
        try:
            reply = _answer(ctx, provider, ticker, use_pf, deep, history)
        except ai.AIError as e:
            history.pop()
            st.error(str(e))
            return
        st.write(reply)
        st.caption("Réponse générée par une intelligence artificielle — information générale, pas un conseil en investissement.")
    history.append({"role": "assistant", "content": reply})
