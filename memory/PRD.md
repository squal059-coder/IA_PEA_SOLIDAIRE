# IA PEA SOLIDAIRE — PRD

App Streamlit (Python) d'aide à l'investissement PEA, en français.

## Fait (12/2026) — étapes 1-3
- Étape 1 : nettoyage (.venv retiré, requirements/.gitignore en UTF-8, pages séparées, fausses données retirées, source/date, cache, thème sombre, avertissement)
- Étape 2 : modules ia_pea/ (data, analysis, pea, ui, views), recherche, liste ETF PEA (12), analyse technique/fondamentale
- Étape 3 : assistant IA (Ollama / Gemini / Groq, API compatible OpenAI via requests)
- V1 conservée : legacy/app_v1.py
- Tests : 21 pytest OK

## Backlog
- P1 étape 4 : portefeuille, performances, PDF (fpdf2), alertes, actualités RSS
- P2 étape 5 : comptes (st.login OIDC), base gratuite, admin
- P3 étape 6 : abonnements, données sous licence commerciale

## Fait (12/2026) — étape 4
- Portefeuille (ia_pea/portfolio.py, storage.py SQLite, views/portefeuille*.py) : achats/ventes, PRU moyen pondéré frais inclus, PV latentes/réalisées, dividendes, répartition, alertes de seuil, CSV import/export validé, PDF (fpdf2, report.py)
- STORAGE_MODE demo (défaut, en ligne, session) / local (data/portefeuille.db)
- Tests : 32 pytest OK
