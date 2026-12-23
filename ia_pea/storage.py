import pandas as pd
from sqlalchemy import delete, func, insert, select

from ia_pea import db
from ia_pea.storage_cols import ALERT_COLUMNS, TX_COLUMNS


class Store:
    """Accès aux données d'UN portefeuille d'UN utilisateur. Toute requête est filtrée par propriétaire."""

    def __init__(self, engine, user_id, portfolio_id):
        self.engine, self.user_id, self.portfolio_id = engine, int(user_id), int(portfolio_id)
        with engine.connect() as c:
            owner = c.execute(select(db.portfolios.c.user_id).where(db.portfolios.c.id == self.portfolio_id)).scalar()
        if owner != self.user_id:
            raise PermissionError("Portefeuille inaccessible.")

    def _df(self, query, columns):
        with self.engine.connect() as c:
            rows = c.execute(query).mappings().all()
        return pd.DataFrame([dict(r) for r in rows], columns=columns)

    def transactions(self):
        t = db.transactions
        q = select(t.c.id, *[t.c[c] for c in TX_COLUMNS]).where(t.c.portfolio_id == self.portfolio_id).order_by(t.c.date, t.c.id)
        return self._df(q, ["id", *TX_COLUMNS])

    def add_transaction(self, tx):
        with self.engine.begin() as c:
            c.execute(insert(db.transactions).values(portfolio_id=self.portfolio_id, **{k: tx[k] for k in TX_COLUMNS}))

    def delete_transaction(self, tx_id):
        t = db.transactions
        with self.engine.begin() as c:
            c.execute(delete(t).where(t.c.id == int(tx_id), t.c.portfolio_id == self.portfolio_id))

    def replace_transactions(self, df):
        t = db.transactions
        rows = [{"portfolio_id": self.portfolio_id, **{k: r[k] for k in TX_COLUMNS}} for r in df[TX_COLUMNS].to_dict("records")]
        with self.engine.begin() as c:
            c.execute(delete(t).where(t.c.portfolio_id == self.portfolio_id))
            if rows:
                c.execute(insert(t), rows)

    def alerts(self):
        a = db.alertes
        return self._df(select(a.c.id, *[a.c[c] for c in ALERT_COLUMNS]).where(a.c.user_id == self.user_id).order_by(a.c.id),
                        ["id", *ALERT_COLUMNS])

    def alert_count(self):
        with self.engine.connect() as c:
            return c.execute(select(func.count()).select_from(db.alertes).where(db.alertes.c.user_id == self.user_id)).scalar()

    def add_alert(self, alert):
        with self.engine.begin() as c:
            c.execute(insert(db.alertes).values(user_id=self.user_id, **{k: alert[k] for k in ALERT_COLUMNS}))

    def delete_alert(self, alert_id):
        a = db.alertes
        with self.engine.begin() as c:
            c.execute(delete(a).where(a.c.id == int(alert_id), a.c.user_id == self.user_id))


def list_portfolios(engine, user_id):
    p = db.portfolios
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(p.c.id, p.c.name).where(p.c.user_id == int(user_id)).order_by(p.c.id)).mappings()]


def create_portfolio(engine, user_id, name, now):
    with engine.begin() as c:
        return c.execute(insert(db.portfolios).values(user_id=int(user_id), name=name[:80], created_at=now)).inserted_primary_key[0]


def delete_portfolio(engine, user_id, portfolio_id):
    p, t = db.portfolios, db.transactions
    with engine.begin() as c:
        owned = c.execute(select(p.c.id).where(p.c.id == int(portfolio_id), p.c.user_id == int(user_id))).scalar()
        if owned is None:
            raise PermissionError("Portefeuille inaccessible.")
        c.execute(delete(t).where(t.c.portfolio_id == owned))
        c.execute(delete(p).where(p.c.id == owned))
