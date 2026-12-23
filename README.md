# 📈 IA PEA SOLIDAIRE

Assistant d'information dédié à l'investissement en Plan d'Épargne en Actions (PEA).
Outil pédagogique : **aucun conseil en investissement personnalisé, aucun ordre de bourse, aucune promesse de gain.**

## Fonctionnalités (version 2)

- 📊 Dashboard sombre : cours réels des ETF éligibles au PEA, avec source et date
- 🔎 Recherche d'actions et d'ETF (nom, symbole, ISIN) avec statut PEA indicatif
- 📉 Analyse technique (MM50, MM200, RSI, volatilité, baisse maximale) et fondamentale
- ✅ / ⚠️ Constats d'opportunités et de risques calculés sur données réelles
- 🤖 Assistant IA en français : Ollama (local, gratuit), Google Gemini ou Groq (en ligne)
- 💰 Simulateur de versements mensuels et répartition par profil
- 🕓 Historique des profils (privé, dans la session, export/import CSV)
- 💼 Portefeuille PEA : achats, ventes, PRU, valeur actuelle, plus/moins-values (€ et %), répartition
- 💶 Suivi des dividendes perçus + dividendes historiques publiés (Yahoo)
- 🔔 Alertes de seuil de cours
- 📄 Rapport PDF téléchargeable, export / import CSV du portefeuille

- 👤 Comptes Google, formules Gratuit / Premium, export et suppression des données (RGPD)
- 🛡️ Administration : utilisateurs, formules, quotas et coût IA, statistiques anonymes
- 📈 Performances : courbe valeur / versements, TWR, comparaison MSCI World et CAC 40
- 📰 Actualités (Google Actualités, Yahoo) avec source, date et résumé IA en français

## Modes de fonctionnement

| Mode | Activation | Données |
|---|---|---|
| Démonstration | par défaut | portefeuille fictif aux cours réels, effacé à la fermeture |
| Local | `STORAGE_MODE = "local"` (sans connexion Google) | `data/ia_pea.db` sur votre ordinateur |
| Comptes | section `[auth]` + `DATABASE_URL` (Neon) | base Neon, données séparées par utilisateur |

## Configuration (gratuite) des comptes

1. **Neon** : créez un projet sur https://neon.tech (région UE), copiez la chaîne de connexion dans `DATABASE_URL`.
2. **Google** : sur https://console.cloud.google.com > API et services > Identifiants > *ID client OAuth* (application Web).
   URI de redirection autorisée : `https://VOTRE-APP.streamlit.app/oauth2callback` (et `http://localhost:8501/oauth2callback` en local).
3. Copiez le modèle `.streamlit/secrets.toml.example` dans les *Secrets* de Streamlit Cloud et complétez-le.

Les administrateurs sont définis uniquement par `ADMIN_EMAILS`. Les administrateurs ne voient aucune donnée financière des utilisateurs.

## Installation locale

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tests : `pip install pytest && pytest -q tests`

## Assistant IA

Copiez `.streamlit/secrets.toml.example` en `.streamlit/secrets.toml` (ce fichier n'est jamais envoyé sur GitHub).

- **En ligne, gratuit** : créez une clé Google Gemini sur https://aistudio.google.com/apikey
  puis renseignez `GEMINI_API_KEY`. Sur Streamlit Community Cloud : *App settings > Secrets*.
- **Local, gratuit** : installez [Ollama](https://ollama.com), lancez `ollama pull llama3.1`,
  puis choisissez « Ollama (local) » dans l'application.

## Déploiement Streamlit Community Cloud

Fichier principal : `app.py` — Python 3.11 ou plus récent.

## Données financières

Source : Yahoo Finance via `yfinance` (cours différés). Les conditions d'utilisation de Yahoo
réservent ces données à un **usage personnel** : une version commercialisée devra utiliser
un fournisseur de données sous licence commerciale.

## Auteur

**Fabrice Dussiel**
