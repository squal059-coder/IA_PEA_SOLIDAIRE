from datetime import date

import pandas as pd
import streamlit as st

from ia_pea import data, portfolio, ui
from ia_pea.pea import PEA_ETFS
from ia_pea.storage_cols import TX_COLUMNS


def _ticker_exists(ticker):
    return not data.get_history(ticker, "1mo")["df"].empty


def _save(store, tx_new, tx):
    errors = portfolio.validate(tx_new, tx)
    if not errors and not _ticker_exists(tx_new["ticker"]):
        errors.append(f"Symbole {tx_new['ticker']} introuvable sur Yahoo Finance.")
    if errors:
        for e in errors:
            st.error(e)
        return
    store.add_transaction(tx_new)
    st.toast("Opération enregistrée")
    st.rerun()


def operations(store, tx):
    with st.form("pf_tx_form", clear_on_submit=True):
        c = st.columns(3)
        kind = c[0].selectbox("Opération", ["ACHAT", "VENTE"], key="pf_tx_type")
        ticker = c[1].text_input("Symbole (ex. CW8.PA)", key="pf_tx_ticker").strip().upper()
        day = c[2].date_input("Date", value=date.today(), max_value=date.today(), format="DD/MM/YYYY", key="pf_tx_date")
        c = st.columns(3)
        qty = c[0].number_input("Quantité", min_value=0.0, step=1.0, key="pf_tx_qty")
        price = c[1].number_input("Prix unitaire (€)", min_value=0.0, step=0.01, format="%.2f", key="pf_tx_price")
        fees = c[2].number_input("Frais (€)", min_value=0.0, step=0.1, format="%.2f", key="pf_tx_fees")
        note = st.text_input("Note (optionnel)", key="pf_tx_note")
        if st.form_submit_button("Enregistrer l'opération"):
            _save(store, {"date": day.isoformat(), "ticker": ticker, "type": kind, "quantite": qty, "prix": price,
                          "frais": fees, "montant": 0.0, "note": note}, tx)
    st.caption("Symboles éligibles connus : " + ", ".join(PEA_ETFS))
    st.subheader("Historique des transactions")
    if tx.empty:
        st.info("Aucune transaction.")
        return
    st.dataframe(tx.drop(columns=["id"]).iloc[::-1], hide_index=True, width="stretch")
    _delete_tx(store, tx)


def _delete_tx(store, tx):
    labels = {f"{r['date']} · {r['type']} · {r['ticker']} · {r['quantite']:g} × {r['prix']:.2f}": r["id"] for r in tx.to_dict("records")}
    c1, c2 = st.columns([3, 1])
    choice = c1.selectbox("Supprimer une transaction", list(labels), key="pf_del_choice")
    if c2.button("Supprimer", key="pf_del_btn"):
        store.delete_transaction(labels[choice])
        st.rerun()


def dividends(store, tx):
    tickers = sorted(tx.loc[tx["type"] == "ACHAT", "ticker"].unique()) if not tx.empty else []
    if not tickers:
        st.info("Enregistrez d'abord un achat.")
        return
    with st.form("pf_div_form", clear_on_submit=True):
        c = st.columns(3)
        ticker = c[0].selectbox("Titre", tickers, key="pf_div_ticker")
        day = c[1].date_input("Date de versement", value=date.today(), max_value=date.today(), format="DD/MM/YYYY", key="pf_div_date")
        amount = c[2].number_input("Montant net perçu (€)", min_value=0.0, step=0.01, format="%.2f", key="pf_div_amount")
        if st.form_submit_button("Enregistrer le dividende"):
            _save(store, {"date": day.isoformat(), "ticker": ticker, "type": "DIVIDENDE", "quantite": 0.0, "prix": 0.0,
                          "frais": 0.0, "montant": amount, "note": ""}, tx)
    divs = tx[tx["type"] == "DIVIDENDE"]
    if not divs.empty:
        by_year = divs.assign(Année=divs["date"].str[:4]).groupby(["Année", "ticker"])["montant"].sum().reset_index()
        by_year.columns = ["Année", "Symbole", "Total perçu (€)"]
        st.dataframe(by_year, hide_index=True, width="stretch")
    _official_dividends(st.selectbox("Dividendes historiques versés par le titre", tickers, key="pf_div_hist"))


def _official_dividends(ticker):
    res = data.get_dividends(ticker)
    s = res["series"]
    if res["error"] or s.empty:
        st.caption(f"Aucun dividende publié pour {ticker} (fonds de capitalisation ou donnée indisponible).")
        return
    df = pd.DataFrame({"Date": s.index.strftime("%d/%m/%Y"), "Dividende par part": s.values.round(4)}).iloc[::-1].head(10)
    st.dataframe(df, hide_index=True, width="stretch")
    ui.source_caption(res["fetched_at"])


def alerts(store, max_alerts):
    with st.form("pf_alert_form", clear_on_submit=True):
        c = st.columns(3)
        ticker = c[0].text_input("Symbole", key="pf_alert_ticker").strip().upper()
        sens = c[1].selectbox("Condition", [">=", "<="], format_func={">=": "Cours au-dessus de", "<=": "Cours en dessous de"}.get, key="pf_alert_sens")
        seuil = c[2].number_input("Seuil (€)", min_value=0.0, step=0.5, format="%.2f", key="pf_alert_seuil")
        if st.form_submit_button("Créer l'alerte"):
            if store.alert_count() >= max_alerts:
                st.error(f"Limite de votre formule atteinte : {max_alerts} alertes maximum.")
            elif not ticker or seuil <= 0 or not _ticker_exists(ticker):
                st.error("Symbole introuvable ou seuil invalide.")
            else:
                store.add_alert({"ticker": ticker, "sens": sens, "seuil": seuil, "cree_le": date.today().isoformat()})
                st.rerun()
    _alert_list(store)


def _alert_list(store):
    df = store.alerts()
    if df.empty:
        st.info("Aucune alerte. Les alertes sont vérifiées à chaque ouverture du portefeuille.")
        return
    rows = []
    for a in df.to_dict("records"):
        q = data.get_quote(a["ticker"])
        price = None if q["error"] else q["price"]
        status = "Indisponible" if price is None else ("🔔 Déclenchée" if portfolio.alert_triggered(a["sens"], a["seuil"], price) else "En attente")
        rows.append({"Symbole": a["ticker"], "Condition": f"{a['sens']} {a['seuil']:.2f} €", "Dernier cours": price,
                     "Date du cours": q.get("market_date"), "Statut": status})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    labels = {f"{a['ticker']} {a['sens']} {a['seuil']:.2f}": a["id"] for a in df.to_dict("records")}
    c1, c2 = st.columns([3, 1])
    choice = c1.selectbox("Supprimer une alerte", list(labels), key="pf_alert_del_choice")
    if c2.button("Supprimer l'alerte", key="pf_alert_del_btn"):
        store.delete_alert(labels[choice])
        st.rerun()


def import_export(store, tx):
    st.download_button("⬇️ Exporter le portefeuille (CSV)", tx[TX_COLUMNS].to_csv(index=False).encode("utf-8"),
                       "portefeuille_pea.csv", "text/csv", key="pf_export_btn", disabled=tx.empty)
    st.caption("Colonnes attendues à l'import : " + ", ".join(TX_COLUMNS) + " (types : ACHAT, VENTE, DIVIDENDE).")
    file = st.file_uploader("Importer un portefeuille (CSV)", type="csv", key="pf_import_file")
    if file is None:
        return
    df, errors = portfolio.parse_csv(file)
    if errors:
        for e in errors[:10]:
            st.error(e)
        return
    st.dataframe(df, hide_index=True, width="stretch")
    if st.button(f"Remplacer le portefeuille actuel par ces {len(df)} opérations", key="pf_import_btn"):
        store.replace_transactions(df)
        st.success("Portefeuille importé.")
        st.rerun()
