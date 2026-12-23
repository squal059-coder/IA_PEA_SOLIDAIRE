"""Vérifie les alertes de cours et envoie un e-mail aux utilisateurs ayant donné leur consentement.

Exécution planifiée gratuite : GitHub Actions (.github/workflows/alertes.yml) ou tâche planifiée locale.
Variables : DATABASE_URL, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, APP_URL.
"""
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import insert, select  # noqa: E402

from ia_pea import accounts, data, db, portfolio  # noqa: E402
from ia_pea.config import DISCLAIMER  # noqa: E402


def pending(engine):
    u, a, c, n = db.users, db.alertes, db.consents, db.alert_notifications
    q = (select(a.c.id, a.c.user_id, a.c.ticker, a.c.sens, a.c.seuil, u.c.email)
         .select_from(a.join(u, u.c.id == a.c.user_id).join(c, c.c.user_id == u.c.id))
         .where(c.c.email_alerts.is_(True), u.c.status == "actif"))
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(q).mappings()]
        done = {r.alert_id for r in conn.execute(select(n.c.alert_id).where(n.c.day == accounts.today()))}
    return [r for r in rows if r["id"] not in done]


def message(alert, quote):
    m = EmailMessage()
    m["Subject"] = f"IA PEA Solidaire — alerte {alert['ticker']}"
    m["From"] = os.environ["SMTP_FROM"]
    m["To"] = alert["email"]
    sens = "au-dessus" if alert["sens"] == ">=" else "en dessous"
    m.set_content(
        f"Bonjour,\n\nLe cours de {alert['ticker']} ({quote['price']:.2f} {quote['currency'] or ''}, clôture du {quote['market_date']}) "
        f"est passé {sens} de votre seuil de {alert['seuil']:.2f}.\nSource : Yahoo Finance (cours différés).\n\n"
        f"Ceci est une information automatique, pas un conseil en investissement. Aucun ordre n'a été passé.\n{DISCLAIMER}\n\n"
        f"Pour ne plus recevoir ces e-mails : {os.environ.get('APP_URL', 'l application')} > Mon compte > Alertes par e-mail.\n"
    )
    return m


def run(engine, send):
    sent = 0
    for alert in pending(engine):
        q = data.get_quote(alert["ticker"])
        if q["error"] or not portfolio.alert_triggered(alert["sens"], alert["seuil"], q["price"]):
            continue
        send(message(alert, q))
        with engine.begin() as c:
            c.execute(insert(db.alert_notifications).values(user_id=alert["user_id"], alert_id=alert["id"], day=accounts.today()))
        sent += 1
    return sent


def smtp_sender():
    server = smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=30)
    server.starttls()
    server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
    return server


if __name__ == "__main__":
    smtp = smtp_sender()
    try:
        print(f"E-mails envoyés : {run(db.make_engine(db.database_url()), smtp.send_message)}")
    finally:
        smtp.quit()
