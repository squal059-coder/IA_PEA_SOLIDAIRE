import streamlit as st

from ia_pea import ai, analysis, data
from ia_pea.config import get_setting


def _context(ticker):
    if not ticker:
        return "Aucune valeur sélectionnée : réponds de manière générale sur le PEA."
    quote = data.get_quote(ticker)
    res = data.get_history(ticker, "1y")
    summary = analysis.technical_summary(res["df"]["Close"]) if not res["df"].empty else None
    info = data.get_info(ticker)["fields"]
    return ai.build_context(ticker, quote, summary, info)


def _settings():
    names = list(ai.PROVIDERS)
    preferred = get_setting("AI_PROVIDER")
    index = next((i for i, n in enumerate(names) if preferred and preferred.lower() in n.lower()), 1)
    c1, c2 = st.columns([2, 1])
    provider = c1.selectbox("Moteur d'IA", names, index=index, key="ai_provider")
    ticker = c2.text_input("Valeur analysée (optionnel)", value=st.session_state.get("ticker", ""), key="ai_ticker").strip().upper()
    ready, msg = ai.provider_status(provider)
    (st.caption if ready else st.warning)(msg)
    return provider, ticker, ready


def _answer(provider, ticker, history):
    context = _context(ticker)
    messages = [{"role": "system", "content": ai.SYSTEM_PROMPT + "\n\nCONTEXTE (données réelles) :\n" + context}]
    messages += history[-10:]
    return ai.chat(provider, messages)


def render():
    st.title("🤖 Assistant IA")
    st.write("Posez vos questions en français sur le PEA, les ETF ou une valeur. L'assistant s'appuie uniquement sur des données réelles et datées.")
    provider, ticker, ready = _settings()
    history = st.session_state.setdefault("chat", [])
    if history and st.button("Effacer la conversation", key="ai_clear_btn"):
        history.clear()
    for m in history:
        st.chat_message(m["role"]).write(m["content"])
    question = st.chat_input("Ex. : Quels sont les risques de cet ETF ?", disabled=not ready)
    if not question:
        return
    history.append({"role": "user", "content": question})
    st.chat_message("user").write(question)
    with st.chat_message("assistant"), st.spinner("Réflexion…"):
        try:
            reply = _answer(provider, ticker, history)
        except ai.AIError as e:
            history.pop()
            st.error(str(e))
            return
        st.write(reply)
    history.append({"role": "assistant", "content": reply})
