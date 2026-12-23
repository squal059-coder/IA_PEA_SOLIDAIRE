import plotly.graph_objects as go
import streamlit as st

from ia_pea import data, portfolio, storage, ui
from ia_pea.views import portefeuille_ops


def _eur(v):
    return "—" if v is None else f"{v:,.2f} €".replace(",", " ")


def mode_banner():
    if storage.mode() == "local":
        st.success(f"🔒 Mode local : données sauvegardées sur cet ordinateur ({storage.local_path()}), jamais envoyées en ligne.")
    else:
        st.warning("🧪 Mode démonstration : portefeuille fictif aux cours réels, propre à votre session et effacé à la fermeture. "
                   "La sauvegarde en ligne sera activée avec les comptes sécurisés.")


def _metrics(tot):
    c = st.columns(3)
    c[0].metric("Valeur actuelle", _eur(tot["valeur"]))
    c[1].metric("Montant investi", _eur(tot["investi"]))
    c[2].metric("Plus/moins-value latente", _eur(tot["pv"]), None if tot["pv_pct"] is None else f"{tot['pv_pct']:+.2f} %")
    c = st.columns(3)
    c[0].metric("Plus/moins-values réalisées", _eur(tot["realise"]))
    c[1].metric("Dividendes perçus", _eur(tot["dividendes"]))
    c[2].metric("Performance totale", _eur(tot["pv"] + tot["realise"] + tot["dividendes"]))


def _table(valued):
    df = valued[["ticker", "nom", "quantite", "pru", "cours", "date_cours", "valeur", "pv", "pv_pct"]].copy()
    df.columns = ["Symbole", "Nom", "Quantité", "PRU (€)", "Cours (€)", "Date du cours", "Valeur (€)", "+/- value (€)", "+/- value (%)"]
    st.dataframe(df.round(2), hide_index=True, width="stretch")


def _pie(valued):
    priced = valued.dropna(subset=["valeur"])
    fig = go.Figure(go.Pie(labels=priced["ticker"], values=priced["valeur"], hole=0.55, textinfo="label+percent",
                           marker=dict(colors=["#ff9900", "#00d4ff", "#00e676", "#b388ff", "#ff5252", "#ffd54f"])))
    fig.update_layout(title="Répartition par valeur actuelle")
    st.plotly_chart(ui.dark_layout(fig, 340), width="stretch")


def _triggered_alerts(store):
    alerts = store.alerts()
    hits = []
    for a in alerts.to_dict("records"):
        q = data.get_quote(a["ticker"])
        if not q["error"] and portfolio.alert_triggered(a["sens"], a["seuil"], q["price"]):
            hits.append(f"🔔 {a['ticker']} : cours {q['price']:.2f} {'≥' if a['sens'] == '>=' else '≤'} seuil {a['seuil']:.2f} (clôture du {q['market_date']})")
    for h in hits:
        st.error(h)


def _synthese(store, tx):
    _triggered_alerts(store)
    pos = portfolio.positions(tx)
    valued, fetched = portfolio.valuate(pos)
    if valued.empty:
        st.info("Aucune position ouverte. Ajoutez un achat dans l'onglet « Opérations ».")
        return
    tot = portfolio.totals(valued, pos)
    _metrics(tot)
    if tot["incomplet"]:
        st.warning("Certains cours sont indisponibles : ces lignes sont exclues des totaux.")
    c1, c2 = st.columns([3, 1])
    with c1:
        if fetched:
            ui.source_caption(fetched, ", ".join(sorted(set(valued["date_cours"]))))
    if c2.button("🔄 Actualiser les cours", key="pf_refresh_btn"):
        data.get_history.clear()
        st.rerun()
    _table(valued)
    _pie(valued)


def render():
    st.title("💼 Portefeuille PEA")
    mode_banner()
    store = storage.get_store()
    tx = store.transactions()
    tabs = st.tabs(["Synthèse", "Opérations", "Dividendes", "Alertes", "Import / Export"])
    with tabs[0]:
        _synthese(store, tx)
    with tabs[1]:
        portefeuille_ops.operations(store, tx)
    with tabs[2]:
        portefeuille_ops.dividends(store, tx)
    with tabs[3]:
        portefeuille_ops.alerts(store)
    with tabs[4]:
        portefeuille_ops.import_export(store, tx)
