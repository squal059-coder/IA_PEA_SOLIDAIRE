import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ia_pea import analysis, ui


def _simulation():
    c = st.columns(3)
    budget = c[0].number_input("💶 Versement mensuel (€)", min_value=10, value=50, step=10, key="sim_budget")
    duree = c[1].slider("Durée (années)", 1, 40, 20, key="sim_years")
    taux = c[2].slider("Hypothèse de rendement annuel (%)", 0, 12, 5, key="sim_rate")
    df = analysis.simulate(budget, duree, taux)
    last = df.iloc[-1]
    m = st.columns(3)
    m[0].metric("Total versé", f"{last['Versé']:,.0f} €".replace(",", " "))
    m[1].metric("Capital simulé", f"{last['Capital']:,.0f} €".replace(",", " "))
    m[2].metric("Écart simulé", f"{last['Capital'] - last['Versé']:,.0f} €".replace(",", " "))
    fig = go.Figure([
        go.Scatter(x=df["Année"], y=df["Versé"], name="Versements", line=dict(color="#8892a6")),
        go.Scatter(x=df["Année"], y=df["Capital"], name="Capital simulé", line=dict(color="#ff9900", width=2), fill="tonexty"),
    ])
    st.plotly_chart(ui.dark_layout(fig, 340), width="stretch")
    st.caption("Simulation théorique à rendement constant, hors frais et fiscalité. Ce n'est pas une prévision : "
               "les marchés fluctuent et le capital n'est pas garanti.")


def _allocation():
    profil = st.radio("Profil", list(analysis.ALLOCATIONS), horizontal=True, index=1, key="sim_profile")
    alloc = analysis.ALLOCATIONS[profil]
    budget = st.session_state.get("sim_budget", 50)
    fig = go.Figure(go.Pie(labels=list(alloc), values=list(alloc.values()), hole=0.55,
                           marker=dict(colors=["#00D4FF", "#FF9800", "#00E676"])))
    c1, c2 = st.columns([1, 1])
    c1.plotly_chart(ui.dark_layout(fig, 300), width="stretch")
    c2.dataframe(pd.DataFrame([{"Poche": k, "Part (%)": v, "Montant mensuel (€)": round(budget * v / 100, 2)}
                               for k, v in alloc.items()]), hide_index=True, width="stretch")
    c2.caption("Exemple pédagogique de répartition, à adapter à votre situation.")


def _profile():
    c = st.columns(2)
    age = c[0].number_input("Âge", min_value=18, max_value=100, value=30, key="prof_age")
    risque = c[1].select_slider("Tolérance au risque", options=["faible", "moyen", "élevé"], value="moyen", key="prof_risk")
    profil = analysis.risk_profile(age, risque)
    st.success(f"Indication : {profil}")
    if st.button("💾 Enregistrer dans l'historique", key="prof_save_btn"):
        st.session_state.setdefault("historique", []).append({
            "date": pd.Timestamp.now(tz="Europe/Paris").strftime("%d/%m/%Y %H:%M"),
            "age": age, "budget": st.session_state.get("sim_budget"), "risque": risque, "conseil": profil,
        })
        st.toast("Profil enregistré dans l'historique de la session")


def render():
    st.title("💰 Simulateur d'investissement")
    _simulation()
    st.subheader("🧩 Répartition par profil")
    _allocation()
    st.subheader("🧭 Mon profil investisseur")
    _profile()
