import requests

from ia_pea.config import get_setting

API = "https://api.stripe.com/v1"


class BillingError(Exception):
    pass


def _key():
    return get_setting("STRIPE_SECRET_KEY", "") or ""


def enabled():
    """Paiements actifs UNIQUEMENT en mode test : PAYMENTS_MODE="test" et clé sk_test_. Une clé live est refusée."""
    return str(get_setting("PAYMENTS_MODE", "off")).lower() == "test" and _key().startswith("sk_test_")


def _call(method, path, data=None):
    if not enabled():
        raise BillingError("Paiements désactivés.")
    try:
        r = requests.request(method, API + path, data=data, auth=(_key(), ""), timeout=20)
    except requests.RequestException:
        raise BillingError("Service de paiement injoignable.")
    if r.status_code >= 400:
        raise BillingError(f"Erreur du service de paiement (code {r.status_code}).")
    return r.json()


def create_checkout(user, plan):
    price = get_setting(f"STRIPE_PRICE_{plan.upper()}")
    base = (get_setting("APP_URL", "") or "").rstrip("/")
    if not price or not base:
        raise BillingError("Prix Stripe ou APP_URL non configurés.")
    session = _call("POST", "/checkout/sessions", {
        "mode": "subscription",
        "line_items[0][price]": price,
        "line_items[0][quantity]": 1,
        "success_url": f"{base}/?checkout={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/",
        "client_reference_id": str(user["id"]),
        "customer_email": user["email"],
        "metadata[plan]": plan,
        "locale": "fr",
    })
    return session["url"]


def verify_checkout(session_id, user):
    """Vérifie côté serveur que la session est payée ET appartient à cet utilisateur."""
    if not session_id.startswith("cs_test_"):
        raise BillingError("Session de paiement invalide.")
    s = _call("GET", f"/checkout/sessions/{session_id}")
    if s.get("client_reference_id") != str(user["id"]) or s.get("status") != "complete":
        raise BillingError("Paiement non confirmé pour ce compte.")
    return s["metadata"]["plan"], s.get("subscription")


def cancel_at_period_end(sub_ref):
    if sub_ref:
        _call("POST", f"/subscriptions/{sub_ref}", {"cancel_at_period_end": "true"})


def is_ended(sub_ref):
    return bool(sub_ref) and _call("GET", f"/subscriptions/{sub_ref}").get("status") in ("canceled", "unpaid", "incomplete_expired")
