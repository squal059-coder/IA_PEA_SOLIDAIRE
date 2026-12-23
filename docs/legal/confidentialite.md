## Politique de confidentialité (projet — RGPD)

**Responsable du traitement** : [NOM / RAISON SOCIALE], [ADRESSE], [CONTACT_EMAIL].

### Données traitées et finalités
| Données | Finalité | Base légale | Durée |
|---|---|---|---|
| E-mail, nom (compte Google) | Création et sécurisation du compte | Exécution du contrat | Durée du compte |
| Opérations de portefeuille, alertes | Fourniture du service de suivi | Exécution du contrat | Durée du compte |
| Volumes d'utilisation de l'IA (nombre, taille) | Quotas, prévention des abus, maîtrise des coûts | Intérêt légitime | 12 mois [À VALIDER] |
| Consentement aux e-mails d'alerte | Envoi des alertes | Consentement | Jusqu'au retrait |
| Données d'abonnement (formule, statut) | Facturation | Contrat / obligation légale | Durée légale [À VALIDER] |

Aucune donnée n'est vendue. Les administrateurs n'accèdent pas aux données financières des utilisateurs.

### Destinataires et sous-traitants
- Google (authentification ; API Gemini — pour les utilisateurs de l'EEE, les conditions des services payants s'appliquent :
  les requêtes ne servent pas à améliorer les produits Google)
- Neon (hébergement de la base de données, UE)
- Streamlit / Snowflake (hébergement de l'application, États-Unis — transfert encadré par le Data Privacy Framework [À VÉRIFIER])
- Groq (IA alternative, États-Unis) — [À VÉRIFIER : clauses contractuelles types]
- Stripe (paiements, lorsqu'ils seront activés)
- Fournisseur d'e-mails (alertes, lorsque activées)

Les informations transmises à l'IA sont limitées aux données de portefeuille nécessaires, **sans e-mail ni nom**.

### Vos droits
Accès, rectification, effacement, portabilité, limitation, opposition, retrait du consentement : depuis « Mon compte »
(export JSON, suppression définitive) ou par e-mail à [CONTACT_EMAIL]. Réclamation possible auprès de la CNIL (www.cnil.fr).

### Sécurité
Connexion Google (OpenID Connect), connexions chiffrées (HTTPS/TLS), isolation des données par utilisateur, clés secrètes
stockées hors du code, journalisation minimale.

### Cookies
Un cookie technique de session, strictement nécessaire à la connexion, est déposé. Aucun cookie publicitaire ni de mesure
d'audience. [À VÉRIFIER si un outil de statistiques est ajouté]
