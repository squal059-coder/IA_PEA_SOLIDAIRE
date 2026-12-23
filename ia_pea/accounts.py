import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, insert, select, update

from ia_pea import db
from ia_pea.config import get_setting

ROLES = ("user", "admin")
STATUSES = ("actif", "suspendu")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today():
    return datetime.now(timezone.utc).date().isoformat()


def admin_emails():
    raw = get_setting("ADMIN_EMAILS", "") or ""
    return {e.strip().lower() for e in str(raw).split(",") if e.strip()}


def get_user(engine, user_id):
    with engine.connect() as c:
        r = c.execute(select(db.users).where(db.users.c.id == int(user_id))).mappings().first()
    return dict(r) if r else None


def upsert_user(engine, email, name, default_plan="gratuit", force_admin=False):
    """Crée ou met à jour l'utilisateur. Le rôle admin vient uniquement de ADMIN_EMAILS (ou du mode local)."""
    email = email.strip().lower()
    u = db.users
    with engine.begin() as c:
        row = c.execute(select(u).where(u.c.email == email)).mappings().first()
        is_admin = force_admin or email in admin_emails()
        if row is None:
            c.execute(insert(u).values(email=email, name=name or "", role="admin" if is_admin else "user",
                                       plan=default_plan, status="actif", created_at=now_iso(), last_login=now_iso()))
        else:
            values = {"last_login": now_iso(), "name": name or row["name"]}
            if is_admin and row["role"] != "admin":
                values["role"] = "admin"
            c.execute(update(u).where(u.c.id == row["id"]).values(**values))
        return dict(c.execute(select(u).where(u.c.email == email)).mappings().first())


def get_plan(engine, name):
    with engine.connect() as c:
        r = c.execute(select(db.plans).where(db.plans.c.name == name)).mappings().first()
        if r is None:
            r = c.execute(select(db.plans).where(db.plans.c.name == "gratuit")).mappings().first()
    return dict(r)


def list_plans(engine):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(db.plans).order_by(db.plans.c.ai_daily)).mappings()]


def update_plan(engine, name, **values):
    allowed = {"label", "ai_daily", "max_portfolios", "max_alerts", "pdf_full", "ai_deep", "perf_advanced", "price_eur_month"}
    with engine.begin() as c:
        c.execute(update(db.plans).where(db.plans.c.name == name).values(**{k: v for k, v in values.items() if k in allowed}))


def get_settings(engine):
    with engine.connect() as c:
        return {r.key: r.value for r in c.execute(select(db.settings))}


def set_setting(engine, key, value):
    with engine.begin() as c:
        c.execute(update(db.settings).where(db.settings.c.key == key).values(value=str(value)))


# ---------- Quotas IA ----------

def _count(c, *conds):
    return c.execute(select(func.count()).select_from(db.ai_usage).where(*conds)).scalar() or 0


def ai_usage_today(engine, user_id):
    with engine.connect() as c:
        return _count(c, db.ai_usage.c.user_id == user_id, db.ai_usage.c.day == today())


def ai_allowed(engine, user_id, daily_limit):
    """Vérifie quota utilisateur, plafond global et délai minimal entre deux requêtes."""
    s = get_settings(engine)
    a = db.ai_usage
    with engine.connect() as c:
        if user_id is not None and _count(c, a.c.user_id == user_id, a.c.day == today()) >= daily_limit:
            return False, f"Quota atteint : {daily_limit} questions IA par jour avec votre formule."
        if _count(c, a.c.day == today()) >= int(s["ai_global_daily_cap"]):
            return False, "Plafond global de consommation IA atteint pour aujourd'hui. Réessayez demain."
        if user_id is not None:
            last = c.execute(select(func.max(a.c.created_at)).where(a.c.user_id == user_id)).scalar()
            min_gap = timedelta(seconds=int(s["ai_min_interval_s"]))
            if last and datetime.fromisoformat(last) + min_gap > datetime.now(timezone.utc):
                return False, "Merci de patienter quelques secondes entre deux questions."
    return True, ""


def record_ai(engine, user_id, provider, kind, chars_in, chars_out):
    with engine.begin() as c:
        c.execute(insert(db.ai_usage).values(user_id=user_id, day=today(), created_at=now_iso(), provider=provider,
                                             kind=kind, chars_in=int(chars_in), chars_out=int(chars_out)))


# ---------- Administration (aucune donnée financière) ----------

def admin_users(engine, since_days=30):
    u, a, p = db.users, db.ai_usage, db.portfolios
    since = (datetime.now(timezone.utc).date() - timedelta(days=since_days)).isoformat()
    usage = select(a.c.user_id, func.count().label("ia_30j")).where(a.c.day >= since).group_by(a.c.user_id).subquery()
    nb_pf = select(p.c.user_id, func.count().label("portefeuilles")).group_by(p.c.user_id).subquery()
    q = (select(u.c.id, u.c.email, u.c.name, u.c.role, u.c.plan, u.c.status, u.c.created_at, u.c.last_login,
                func.coalesce(usage.c.ia_30j, 0).label("ia_30j"), func.coalesce(nb_pf.c.portefeuilles, 0).label("portefeuilles"))
         .select_from(u.outerjoin(usage, usage.c.user_id == u.c.id).outerjoin(nb_pf, nb_pf.c.user_id == u.c.id))
         .order_by(u.c.id))
    with engine.connect() as c:
        return [dict(r) for r in c.execute(q).mappings()]


def admin_update_user(engine, user_id, **values):
    allowed = {k: v for k, v in values.items() if k in ("role", "plan", "status")}
    if allowed.get("role", "user") not in ROLES or allowed.get("status", "actif") not in STATUSES:
        raise ValueError("Valeur invalide.")
    with engine.begin() as c:
        c.execute(update(db.users).where(db.users.c.id == int(user_id)).values(**allowed))


def ai_daily_stats(engine, days=30):
    a = db.ai_usage
    since = (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()
    q = (select(a.c.day, a.c.provider, func.count().label("requetes"), func.sum(a.c.chars_in + a.c.chars_out).label("caracteres"))
         .where(a.c.day >= since).group_by(a.c.day, a.c.provider).order_by(a.c.day))
    with engine.connect() as c:
        return [dict(r) for r in c.execute(q).mappings()]


def anonymous_stats(engine):
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    with engine.connect() as c:
        n = lambda t, *w: c.execute(select(func.count()).select_from(t).where(*w)).scalar() or 0  # noqa: E731
        return {
            "Utilisateurs": n(db.users),
            "Actifs (7 jours)": n(db.users, db.users.c.last_login >= since),
            "Comptes premium": n(db.users, db.users.c.plan == "premium"),
            "Comptes suspendus": n(db.users, db.users.c.status == "suspendu"),
            "Portefeuilles": n(db.portfolios),
            "Opérations enregistrées": n(db.transactions),
            "Alertes actives": n(db.alertes),
        }


# ---------- RGPD : export et suppression ----------

def export_user_data(engine, user_id):
    from ia_pea.storage import Store, list_portfolios

    user = get_user(engine, user_id)
    out = {"profil": {k: user[k] for k in ("email", "name", "role", "plan", "status", "created_at", "last_login")},
           "portefeuilles": [], "alertes": [], "consommation_ia": ai_usage_today(engine, user_id)}
    for p in list_portfolios(engine, user_id):
        store = Store(engine, user_id, p["id"])
        out["portefeuilles"].append({"nom": p["name"], "operations": store.transactions().drop(columns=["id"]).to_dict("records")})
        out["alertes"] = store.alerts().drop(columns=["id"]).to_dict("records")
    return json.dumps(out, ensure_ascii=False, indent=2, default=str)


def delete_user(engine, user_id):
    """Supprime le compte et toutes ses données personnelles. La consommation IA est conservée de façon anonyme."""
    uid = int(user_id)
    with engine.begin() as c:
        pids = [r.id for r in c.execute(select(db.portfolios.c.id).where(db.portfolios.c.user_id == uid))]
        if pids:
            c.execute(delete(db.transactions).where(db.transactions.c.portfolio_id.in_(pids)))
        c.execute(delete(db.portfolios).where(db.portfolios.c.user_id == uid))
        c.execute(delete(db.alertes).where(db.alertes.c.user_id == uid))
        c.execute(delete(db.alert_notifications).where(db.alert_notifications.c.user_id == uid))
        c.execute(delete(db.consents).where(db.consents.c.user_id == uid))
        c.execute(delete(db.subscriptions).where(db.subscriptions.c.user_id == uid))
        c.execute(update(db.ai_usage).where(db.ai_usage.c.user_id == uid).values(user_id=None))
        c.execute(delete(db.users).where(db.users.c.id == uid))


# ---------- Consentements ----------

def get_consent(engine, user_id):
    with engine.connect() as c:
        r = c.execute(select(db.consents.c.email_alerts).where(db.consents.c.user_id == int(user_id))).scalar()
    return bool(r)


def set_consent(engine, user_id, email_alerts):
    t = db.consents
    with engine.begin() as c:
        c.execute(delete(t).where(t.c.user_id == int(user_id)))
        c.execute(insert(t).values(user_id=int(user_id), email_alerts=bool(email_alerts), updated_at=now_iso()))


# ---------- Abonnements ----------

def active_subscription(engine, user_id):
    s = db.subscriptions
    with engine.connect() as c:
        r = c.execute(select(s).where(s.c.user_id == int(user_id), s.c.status.in_(("actif", "résiliation demandée")))
                      .order_by(s.c.id.desc())).mappings().first()
    return dict(r) if r else None


def activate_subscription(engine, user_id, plan, provider_ref):
    s = db.subscriptions
    with engine.begin() as c:
        if provider_ref and c.execute(select(s.c.id).where(s.c.provider_ref == provider_ref)).first():
            return
        c.execute(insert(s).values(user_id=int(user_id), plan=plan, provider_ref=provider_ref, status="actif", started_at=now_iso()))
        c.execute(update(db.users).where(db.users.c.id == int(user_id)).values(plan=plan))


def request_cancel(engine, user_id):
    s = db.subscriptions
    with engine.begin() as c:
        c.execute(update(s).where(s.c.user_id == int(user_id), s.c.status == "actif")
                  .values(status="résiliation demandée", canceled_at=now_iso()))


def end_subscription(engine, user_id):
    s = db.subscriptions
    with engine.begin() as c:
        c.execute(update(s).where(s.c.user_id == int(user_id), s.c.status.in_(("actif", "résiliation demandée")))
                  .values(status="terminé", canceled_at=now_iso()))
        c.execute(update(db.users).where(db.users.c.id == int(user_id)).values(plan="gratuit"))


def list_subscriptions(engine):
    s, u = db.subscriptions, db.users
    q = select(s.c.id, u.c.email, s.c.plan, s.c.status, s.c.started_at, s.c.canceled_at, s.c.user_id).select_from(
        s.join(u, u.c.id == s.c.user_id)).order_by(s.c.id.desc())
    with engine.connect() as c:
        return [dict(r) for r in c.execute(q).mappings()]
