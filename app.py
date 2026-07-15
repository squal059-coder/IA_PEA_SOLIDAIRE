import streamlit as st
from streamlit_option_menu import option_menu
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import os
st.set_page_config(page_title="IA PEA Solidaire", layout="wide")

st.title("📈 IA PEA SOLIDAIRE")
with st.sidebar:

    selected = option_menu(
        menu_title="IA PEA",
        options=[
            "Dashboard",
            "Simulateur",
            "Stratégie IA",
            "Historique",
            "Export PDF",
            "Marché Temps Réel"
        ],

        icons=[
            "speedometer2",
            "graph-up",
            "robot",
            "clock-history",
            "file-earmark-pdf",
            "currency-exchange"
        ],

        menu_icon="bank",
        default_index=0,

        styles={
            "container": {
                "padding": "5!important",
                "background-color": "#0e1117"
            },

            "icon": {
                "color": "#ff9900",
                "font-size": "18px"
            },

            "nav-link": {
                "font-size": "16px",
                "text-align": "left",
                "margin":"2px",
                "--hover-color": "#262730",
            },

            "nav-link-selected": {
                "background-color": "#ff9900",
                "color": "black",
            },
        }
    )
if selected == "Dashboard":
    st.title("📊 Dashboard Investisseur")

elif selected == "Simulateur":
    st.title("📈 Simulateur ETF")

elif selected == "Stratégie IA":
    st.title("🤖 Conseils IA")

elif selected == "Historique":
    st.title("🕓 Historique")

elif selected == "Export PDF":
    st.title("📄 Export PDF")

elif selected == "Marché Temps Réel":
    st.title("💹 Marché en direct")
st.write("Assistant ETF / PEA privé et local")

budget = st.number_input("💶 Budget mensuel (€)", min_value=10, value=50)

etfs = {
    "CW8.PA": "Amundi MSCI World",
"EWLD.PA": "BNP Easy MSCI World",
"PSP5.PA": "Amundi S&P 500",
"PAEEM.PA": "Amundi Emerging"
}
data = []

for ticker, nom in etfs.items():
    try:
        etf = yf.Ticker(ticker)
        prix = etf.history(period="1d")["Close"].iloc[-1]

        data.append({
            "ETF": ticker,
            "Nom": nom,
            "Prix actuel (€)": round(prix, 2),
        })

    except:
        pass

df = pd.DataFrame(data)

st.subheader("📊 ETF surveillés")
st.dataframe(df)
st.subheader("📈 Graphique ETF")
choix_etf = st.selectbox(
    "Choisis un ETF à analyser",
    list(etfs.keys())
)

historique = yf.Ticker(choix_etf).history(period="6mo")

if not historique.empty:
    st.line_chart(historique["Close"])
    st.write(f"Graphique des 6 derniers mois pour : {etfs[choix_etf]}")
else:
    st.warning("Impossible de récupérer le graphique pour cet ETF.")

st.subheader("🧠 Analyse IA")


if budget < 50:
    st.info("💡 Petit budget : privilégier CW8 ou EWLD pour investir progressivement.")

elif budget < 150:
    st.success("✅ Budget équilibré : diversification possible entre World et S&P500.")

elif budget < 500:
    st.warning("🚀 Bon potentiel : possibilité d'ajouter Emerging Markets.")

else:
    st.success("🏆 Excellent budget : stratégie PEA complète envisageable.")

st.markdown("---")

st.subheader("📋 Conseil automatique")

conseil = {
    "CW8.PA": "ETF World très populaire, idéal long terme.",
    "EWLD.PA": "Alternative moins chère au CW8.",
    "PSP5.PA": "Fort potentiel USA / S&P500.",
    "PAEEM.PA": "Marchés émergents plus risqués mais dynamiques."
}

etf_selectionne = choix_etf

st.write(conseil[etf_selectionne])
st.markdown("---")

st.subheader("💰 Simulation d'investissement")

duree = st.slider("Durée d'investissement (années)", 1, 40, 20)
rendement = st.slider("Rendement annuel estimé (%)", 1, 12, 7)

mois = duree * 12
taux_mensuel = rendement / 100 / 12

capital = 0

for i in range(mois):
    capital = (capital + budget) * (1 + taux_mensuel)

total_investi = budget * mois
gain_estime = capital - total_investi

st.write(f"Total investi : {total_investi:,.2f} €")
st.write(f"Capital estimé : {capital:,.2f} €")
st.write(f"Gain estimé : {gain_estime:,.2f} €")
evolution = []
capital_graph = 0

for annee in range(duree + 1):
    if annee > 0:
        for mois_graph in range(12):
            capital_graph = (capital_graph + budget) * (1 + taux_mensuel)

    evolution.append(capital_graph)

df_graph = pd.DataFrame({
    "Année": list(range(duree + 1)),
    "Capital": evolution
})

st.subheader("📈 Evolution du capital")

st.line_chart(df_graph.set_index("Année"))
st.markdown("---")

st.subheader("🧩 Répartition automatique")

if budget < 100:
    repartition = {
        "CW8.PA": 70,
        "EWLD.PA": 30
    }

elif budget < 300:
    repartition = {
        "CW8.PA": 60,
        "PSP5.PA": 30,
        "PAEEM.PA": 10
    }

else:
    repartition = {
        "CW8.PA": 50,
        "PSP5.PA": 30,
        "PAEEM.PA": 20
    }

for etf, pourcentage in repartition.items():
    montant = budget * pourcentage / 100

    st.write(f"📌 {etf} → {pourcentage}% = {montant:.2f} €")
    st.markdown("---")

if st.button("🤖 Générer une stratégie IA"):

    if choix_etf == "CW8.PA":
        strategie = """
✅ ETF Monde très solide.

📌 Stratégie :
- idéal long terme
- diversification mondiale
- parfait pour DCA mensuel
"""

    elif choix_etf == "PSP5.PA":
        strategie = """
🇺🇸 Forte exposition USA.

📌 Stratégie :
- plus dynamique
- technologie américaine
- rendement potentiellement plus élevé
"""

    elif choix_etf == "PAEEM.PA":
        strategie = """
🌍 Marchés émergents.

📌 Stratégie :
- plus risqué
- potentiel croissance élevé
- intéressant en complément
"""

    else:
        strategie = """
📈 ETF World équilibré.

📌 Stratégie :
- excellent compromis
- accessible
- bon ETF de départ
"""
if selected == "Simulateur":
        # st.success(strategie)
        st.markdown("---")

        st.markdown("---")

        st.subheader("🧩 Profil d'investissement")
        profil = st.radio(
            "Choisis ton profil",
            ["Prudent", "Équilibré", "Agressif"],
            horizontal=True
        )

        if profil == "Prudent":
            labels = ["World", "S&P500"]
            sizes = [80, 20]

        elif profil == "Équilibré":
            labels = ["World", "S&P500", "Emerging"]
            sizes = [60, 30, 10]

        else:
            labels = ["World", "S&P500", "Emerging"]
            sizes = [45, 35, 20]

        st.subheader("🎯 Répartition visuelle moderne")

        fig, ax = plt.subplots(figsize=(5, 5))
        fig.patch.set_facecolor("#0E1117")  
        ax.set_facecolor("#0E1117")

        colors = ["#00D4FF", "#FF9800", "#00E676"]

        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct="%1.0f%%",
            startangle=90,
            colors=colors[:len(sizes)],
            wedgeprops=dict(width=0.45),
            textprops={"fontsize": 8, "color": "white"}
        )

        centre_circle = plt.Circle((0, 0), 0.55, fc="#0E1117")
        ax.add_artist(centre_circle)
        ax.set_aspect("equal")

        st.pyplot(fig, width="content")

        st.markdown("---")
        st.metric("CW8", "612 €", "+1.25%")
        st.metric("EWLD", "32 €", "+0.44%")
import plotly.graph_objects as go
age = st.number_input("Âge", min_value=18, max_value=100, value=30)

budget = st.number_input("Budget (€)", min_value=50, value=500)

risque = st.select_slider(
    "Tolérance au risque",
    options=["faible", "moyen", "élevé"],
    value="moyen"
)

if age < 35 and risque == "élevé":
    conseil = "🚀 Profil agressif recommandé"

elif risque == "faible":
    conseil = "🛡️ Profil prudent recommandé"

else:
    conseil = "⚖️ Profil équilibré recommandé"

st.success(conseil)
import os

st.markdown("---")
st.subheader("💾 Sauvegarder mon profil")

if st.button("Enregistrer dans l'historique"):

    nouvelle_ligne = pd.DataFrame([{
        "date": pd.Timestamp.now().strftime("%d/%m/%Y %H:%M"),
        "age": age,
        "budget": budget,
        "risque": risque,
        "conseil": conseil
    }])
    fichier = "historique.csv"

    if os.path.exists(fichier):
        ancienne_base = pd.read_csv(fichier)
        historique = pd.concat(
            [ancienne_base, nouvelle_ligne],
            ignore_index=True
        )
    else:
        historique = nouvelle_ligne

    historique.to_csv(fichier, index=False)

    st.success("✅ Profil enregistré")

import pandas as pd
from datetime import datetime
# ===== HISTORIQUE =====

if selected == "Historique":

    st.title("📜 Historique des profils")

    fichier = "historique.csv"

    if os.path.exists(fichier):

        historique = pd.read_csv(fichier)

        st.dataframe(
            historique,
            use_container_width=True
        )

    else:
        st.warning("Aucun historique enregistré.")