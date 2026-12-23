# Reprendre le développement avec VS Code et ChatGPT

## 1. Récupérer le code
1. Installez **Python 3.11+**, **Git** et **VS Code** (extension « Python »).
2. Dans un terminal :
   ```bash
   git clone https://github.com/squal059-coder/IA_PEA_SOLIDAIRE.git
   cd IA_PEA_SOLIDAIRE
   git checkout v2-assistant
   python -m venv .venv
   # Windows : .venv\Scripts\activate    —    macOS/Linux : source .venv/bin/activate
   pip install -r requirements.txt pytest
   ```
3. Copiez `.streamlit/secrets.toml.example` en `.streamlit/secrets.toml` et complétez vos clés (jamais envoyé sur GitHub).
4. Lancez : `streamlit run app.py` — testez : `pytest -q tests` (63 tests).

## 2. Organisation du code
| Fichier | Rôle |
|---|---|
| `app.py` | Menu et routage des pages |
| `ia_pea/data.py` | Données de marché (Yahoo Finance, cache) |
| `ia_pea/analysis.py`, `performance.py`, `portfolio.py` | Calculs (indicateurs, TWR, PRU, diversification) |
| `ia_pea/db.py`, `storage.py`, `accounts.py` | Base de données, isolation par utilisateur, formules, quotas, RGPD |
| `ia_pea/auth.py`, `session.py` | Connexion Google et mode (compte, local, démo) |
| `ia_pea/ai.py` | Assistant IA (Gemini, Groq, Ollama) et garde-fous |
| `ia_pea/billing.py` | Stripe (mode test uniquement) |
| `ia_pea/views/*.py` | Une page = un fichier |
| `scripts/check_alerts.py` + `.github/workflows/alertes.yml` | Alertes e-mail planifiées |
| `docs/` | Rapport, pages légales, ce guide |
| `legacy/app_v1.py` | Version 1 d'origine, conservée intacte |

## 3. Travailler avec ChatGPT
Message de départ conseillé :
> « Je développe IA PEA SOLIDAIRE (Python, Streamlit). Voici le fichier `docs/RAPPORT_V2.md` et le fichier concerné.
> Règles : conserver l'architecture `ia_pea/`, filtrer toute requête par `user_id`, ne jamais inventer de données
> financières, aucun conseil personnalisé, tout en français, ajouter un test dans `tests/`. Ma demande : … »

Bonnes pratiques : une modification à la fois, `pytest -q tests` après chaque changement, commit sur une branche
(`git checkout -b ma-fonction`), jamais directement sur `main`.

## 4. Prochaines étapes recommandées
1. Configurer Google, Neon et Gemini en ligne, puis tester avec deux comptes réels.
2. Choisir un fournisseur de données sous licence commerciale et remplacer `ia_pea/data.py`.
3. Faire valider les documents de `docs/legal/` et la frontière information / conseil (AMF).
4. Activer Stripe en mode test, puis en production uniquement après validation juridique.
