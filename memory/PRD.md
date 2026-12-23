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

## Fait (12/2026) — étape 5 (comptes, IA, perfs, actualités, admin)
- db.py (SQLAlchemy : SQLite local / Neon Postgres via DATABASE_URL), accounts.py (users, plans, quotas IA, admin, RGPD), auth.py (st.login Google), session.py (Ctx: compte/local/demo/suspendu)
- Isolation : Store(engine, user_id, portfolio_id) vérifie propriétaire ; deletes filtrés par propriétaire
- Plans : gratuit (5 IA/j, 1 pf, 3 alertes, PDF simplifié) / premium (50, 5, 30, complet) — éditables admin
- IA : ai.ask (quota, plafond global, délai), contexte portefeuille + diversification ; demo = 5 questions/session, IA interdite en démo si auth configurée
- performance.py (TWR, benchmarks CW8 / ^FCHI), news.py (Google News RSS + Yahoo), views admin/compte/actualites/perf_view
- Admin : ADMIN_EMAILS (dussiel.fab972@gmail.com)
- Tests : 51 pytest OK. Non testé réel : Google OAuth (redirection OK), Neon Postgres, appel Gemini/Groq réel
## Backlog
- Paiements (Stripe) non activés ; données sous licence commerciale ; actualités sous licence ; mentions légales/RGPD à valider

## Fait (12/2026) — étape 6 (commercialisation préparée)
- Streamlit 1.69 + Pillow 13 (CVE corrigées), CSV anti-injection, liens news https, prompt AMF + mention IA (AI Act art.50)
- Formule Pro, billing.py Stripe test-only (sk_live refusé, vérif serveur session), abonnements/résiliation (compte + admin)
- Consentement e-mail + scripts/check_alerts.py + .github/workflows/alertes.yml (SMTP)
- Bilan mensuel IA PDF ; pages Accueil, Abonnements, Aide et contact, Informations légales (docs/legal/*.md)
- docs/RAPPORT_V2.md (audit, conformité, licences, coûts), docs/REPRISE.md (VS Code + ChatGPT)
- Tests : 63 pytest OK
- En attente utilisateur : GEMINI_API_KEY, DATABASE_URL (Neon) pour tests réels ; Google OAuth à configurer sur Streamlit Cloud
- Tests réels OK (12/2026) : Neon Postgres (driver psycopg 3 requis par SQLAlchemy 2.1), Gemini gemini-3.5-flash-lite (2.5-flash fermé aux nouveaux comptes), quotas réels, isolation 2 comptes, admin refusé. tests/test_real_services.py (REAL_TESTS=1)
- Reste : Google OAuth sur Streamlit Cloud (redirect_uri définitive), Stripe test, SMTP
