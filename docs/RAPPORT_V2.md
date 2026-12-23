# IA PEA SOLIDAIRE — Rapport technique, sécurité et conformité (v2, décembre 2026)

## 1. État des fonctionnalités

| Fonctionnalité | État | Test |
|---|---|---|
| Dashboard, recherche, ETF PEA, analyse technique et fondamentale | Terminé | Réel (cours Yahoo) |
| Portefeuille : achats, ventes, PRU, plus-values, dividendes, alertes, CSV, PDF | Terminé | Réel (cours) + automatisé |
| Performances (TWR, versements, MSCI World / CAC 40) | Terminé | Réel (cours) |
| Actualités datées et sourcées, résumé IA | Terminé | Google Actualités réel ; Yahoo indisponible au test |
| Comptes Google, rôles, suspension, export / suppression RGPD | Terminé | Automatisé (identité simulée) ; redirection Google réelle vérifiée |
| Isolation des données entre utilisateurs | Terminé | **Réel sur Neon** (2 comptes de test) + automatisé |
| Formules Gratuit / Premium / Pro, quotas IA, plafond global, anti-abus | Terminé | **Quota réel Neon + Gemini** + automatisé |
| Assistant IA Gemini / Groq / Ollama | Terminé | **Gemini réel** (gemini-3.5-flash-lite, réponses en français, données réelles) ; Groq/Ollama simulés |
| Base Neon (PostgreSQL) | Terminé | **Réel** : sauvegarde, rechargement, isolation, suppression RGPD |
| Stripe (mode test uniquement, clés live refusées) | Préparé | Simulé (API Stripe mockée) |
| Alertes e-mail avec consentement (GitHub Actions + SMTP) | Préparé | Simulé (envoi intercepté) |
| Bilan mensuel IA (PDF) | Terminé | Génération PDF testée ; texte IA simulé |
| Accueil, abonnements, FAQ, contact, pages légales | Terminé | Affichage ordinateur, tablette, smartphone |

## 2. Audit de sécurité

**Corrigé**
- Pillow 12.3 vulnérable (15 CVE) → Pillow 13.0.0 + Streamlit 1.69.0.
- Injection de formules dans les exports CSV → neutralisation (`'` devant `= + - @`).
- Liens d'actualités : seuls les liens `https://` sont cliquables, crochets neutralisés.
- Stripe : refus de toute clé `sk_live_` ; vérification serveur de la session de paiement (propriétaire + statut).
- Prompt IA renforcé : aucune recommandation personnalisée (exigence AMF), mention « générée par une IA » (AI Act art. 50).

**Contrôles en place**
- Chaque requête de données est filtrée par l'identifiant du propriétaire (portefeuille, opérations, alertes).
- Le rôle administrateur provient uniquement de `ADMIN_EMAILS` ; l'administrateur ne voit aucune donnée financière.
- Secrets uniquement dans `st.secrets` / variables d'environnement ; `.streamlit/secrets.toml`, `data/`, `*.db` ignorés par Git.
- E-mail et nom jamais transmis à l'IA.

**Points ouverts**
- CVE-2026-137940 (Pillow 13.0.0) : aucun correctif publié à ce jour — surveiller.
- Les e-mails Google non vérifiés sont refusés ; prévoir une revue de sécurité professionnelle avant la vente.
- Streamlit Cloud n'offre pas de pare-feu applicatif ni de limitation de débit réseau : en cas d'abus, passer à un hébergeur dédié.

## 3. Conformité (à faire valider par un juriste)

- **AMF / Code monétaire et financier** : une recommandation personnalisée = conseil en investissement (statut CIF ou PSI requis).
  L'application se limite à de l'information générale et pédagogique ; l'assistant a l'interdiction de recommander.
  À valider : la frontière information / conseil pour l'analyse de portefeuille personnalisée et les « profils » du simulateur.
- **AI Act (UE 2024/1689)** : obligations de transparence (art. 50) applicables depuis le 2 août 2026 → mention IA en place.
  Marquage lisible par machine des contenus générés : à étudier (délai jusqu'au 2 décembre 2026 pour les systèmes antérieurs).
- **RGPD / CNIL** : registre des traitements, contrats de sous-traitance (Neon, Google, Snowflake/Streamlit, Groq, Stripe),
  transferts hors UE, durée de conservation, analyse d'impact (AIPD) probablement recommandée (données financières + IA).
- **Gemini** : depuis le 23/03/2026, pour l'EEE, les conditions « services payants » s'appliquent même au quota gratuit
  (les requêtes ne servent pas à améliorer les produits Google).
- **Consommation** : rétractation 14 jours, résiliation en 3 clics, médiateur de la consommation, mentions légales, CGV.
- **Données de marché** : Yahoo Finance et Google Actualités = usage personnel uniquement. **Interdit pour une offre payante.**

## 4. Licences de données (commercial)

| Fournisseur | Usage commercial | Ordre de prix (à vérifier) |
|---|---|---|
| Yahoo Finance / yfinance | Non | — |
| EODHD | Oui (licence commerciale dédiée) | ~20 à 100 € / mois selon l'affichage |
| Financial Modeling Prep | Oui (offres « commercial ») | ~30 à 100 $ / mois |
| Twelve Data | Oui (offres Business) | ~80 $ / mois et plus |
| Euronext (temps réel) | Licence Euronext + frais d'affichage | Sur devis — préférer les cours différés |
| Actualités sous licence (ex. Marketaux, NewsAPI Business) | Oui | 0 à ~450 $ / mois |

## 5. Coûts mensuels estimés

| Poste | Phase test (actuelle) | Commercialisation (estimation) |
|---|---|---|
| Hébergement Streamlit Cloud | 0 € | 0 € ou 7 à 25 € (hébergeur dédié) |
| Base Neon | 0 € (offre gratuite) | 0 à 19 $ |
| Gemini / Groq | 0 € (quotas gratuits) | 0 à 30 € selon l'usage |
| E-mails (SMTP Gmail / Brevo gratuit) | 0 € | 0 à 25 € |
| Données de marché sous licence | 0 € | 20 à 100 € |
| Actualités sous licence | 0 € | 0 à 50 € |
| Stripe | 0 € | ~1,5 % + 0,25 € par paiement (cartes UE) |
| Nom de domaine | 0 € | ~1 € |
| **Total** | **0 €** | **~50 à 250 € / mois** + frais Stripe |

Coûts ponctuels à prévoir : avis juridique (CGU/CGV, AMF, RGPD) ~1 000 à 3 000 €, assurance RC professionnelle,
création de société.
