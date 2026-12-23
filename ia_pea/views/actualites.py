import streamlit as st

from ia_pea import ai, news, session
from ia_pea.pea import PEA_ETFS


def _tracked(ctx):
    tx = session.get_store(ctx).transactions()
    held = sorted(tx["ticker"].unique()) if not tx.empty else []
    return held or ["CW8.PA", "PSP5.PA"]


def _query(ticker):
    info = PEA_ETFS.get(ticker)
    return f"{info['indice']} ETF" if info else ticker.split(".")[0]


def _summary(ctx, provider, item, idx):
    if not st.button("Résumer en français (IA)", key=f"news_sum_{idx}"):
        return
    date_txt = f", {item['date']:%d/%m/%Y}" if item["date"] else ""
    prompt = ("Résume en français, en 2 ou 3 phrases neutres, cette actualité UNIQUEMENT à partir du titre et de l'extrait. "
              f"N'ajoute aucune information.\nTitre : {item['titre']}\nExtrait : {item['extrait'] or '(aucun)'}\n"
              f"Source : {item['source']}{date_txt}")
    try:
        st.info(ai.ask(ctx, provider, [{"role": "system", "content": ai.SYSTEM_PROMPT}, {"role": "user", "content": prompt}], kind="actualite"))
        st.caption("Résumé généré par IA à partir du titre et de l'extrait publiés.")
    except ai.AIError as e:
        st.error(str(e))


def render():
    st.title("📰 Actualités économiques")
    ctx = session.current()
    if ctx.mode == "suspendu":
        st.error("Compte suspendu.")
        return
    tickers = _tracked(ctx)
    c1, c2 = st.columns([2, 1])
    ticker = c1.selectbox("Valeur suivie", tickers, key="news_ticker")
    provider = c2.selectbox("Moteur d'IA pour les résumés", list(ai.PROVIDERS), index=1, key="news_provider")
    with st.spinner("Chargement des actualités…"):
        items, errors = news.for_ticker(ticker, _query(ticker))
    for e in errors:
        st.caption(f"⚠️ {e}")
    if not items:
        st.info("Aucune actualité trouvée pour cette valeur.")
        return
    for i, it in enumerate(items[:10]):
        with st.container(border=True):
            title = it["titre"].replace("[", "(").replace("]", ")").replace("*", "")
            st.markdown(f"**[{title}]({it['lien']})**" if it["lien"].startswith("https://") else f"**{title}**")
            st.caption(f"{it['source']} · {it['date']:%d/%m/%Y %H:%M}" if it["date"] else it["source"])
            if it["extrait"] and it["extrait"] != it["titre"]:
                st.write(it["extrait"])
            _summary(ctx, provider, it, i)
    st.caption(news.NEWS_NOTICE)
