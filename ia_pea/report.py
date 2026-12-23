from fpdf import FPDF

from ia_pea.config import DISCLAIMER
from ia_pea.data import SOURCE

REPLACEMENTS = {"€": "EUR", "—": "-", "–": "-", "’": "'", "«": '"', "»": '"', "\u202f": " ", "\xa0": " "}


def _t(value):
    text = str(value)
    for a, b in REPLACEMENTS.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def _eur(v):
    return "-" if v is None else f"{v:,.2f} EUR".replace(",", " ")


def _pct(v):
    return "-" if v is None else f"{v:+.2f} %"


class Report(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(255, 153, 0)
        self.cell(0, 9, "IA PEA Solidaire - Rapport de portefeuille", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 7)
        self.cell(0, 5, _t(f"Page {self.page_no()} - Source des cours : {SOURCE}"), align="C")

    def section(self, title):
        self.ln(4)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 7, _t(title), new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8)

    def grid(self, headers, rows, widths):
        self.set_font("Helvetica", "B", 8)
        self.set_fill_color(235, 235, 235)
        for h, w in zip(headers, widths):
            self.cell(w, 6, _t(h), border=1, fill=True)
        self.ln()
        self.set_font("Helvetica", "", 8)
        for row in rows:
            for v, w in zip(row, widths):
                self.cell(w, 6, _t(v)[: int(w / 1.6)], border=1)
            self.ln()


def portfolio_pdf(valued, tot, tx, mode_label, generated_at, fetched_at, full=True, diversif=None):
    pdf = Report(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, _t(f"Généré le {generated_at:%d/%m/%Y à %H:%M} (heure de Paris) - {mode_label}"), new_x="LMARGIN", new_y="NEXT")
    if fetched_at:
        pdf.cell(0, 5, _t(f"Cours récupérés le {fetched_at:%d/%m/%Y à %H:%M} - {SOURCE}"), new_x="LMARGIN", new_y="NEXT")

    pdf.section("Synthèse")
    for label, value in [("Valeur actuelle", _eur(tot["valeur"])), ("Montant investi (positions ouvertes)", _eur(tot["investi"])),
                         ("Plus/moins-value latente", f"{_eur(tot['pv'])} ({_pct(tot['pv_pct'])})"),
                         ("Plus/moins-values réalisées", _eur(tot["realise"])), ("Dividendes perçus", _eur(tot["dividendes"]))]:
        pdf.cell(80, 5, _t(label))
        pdf.cell(0, 5, _t(value), new_x="LMARGIN", new_y="NEXT")

    pdf.section("Positions")
    rows = [[r["ticker"], f"{r['quantite']:g}", _eur(r["pru"]), _eur(r["cours"]), r["date_cours"], _eur(r["valeur"]),
             _eur(r["pv"]), _pct(r["pv_pct"])] for r in valued.to_dict("records")] if not valued.empty else []
    pdf.grid(["Symbole", "Qté", "PRU", "Cours", "Date cours", "Valeur", "+/- value", "%"], rows, [22, 12, 26, 26, 22, 28, 30, 18])

    if diversif:
        pdf.section("Diversification")
        for zone, poids in diversif["zones"].items():
            pdf.cell(0, 5, _t(f"{zone} : {poids:.1f} %"), new_x="LMARGIN", new_y="NEXT")
        for c in diversif["constats"] or ["Aucune concentration excessive détectée selon les seuils indicatifs."]:
            pdf.multi_cell(0, 4, _t(f"- {c}"))

    if not full:
        pdf.ln(4)
        pdf.cell(0, 5, _t("Rapport simplifié (formule Gratuit). Le rapport complet inclut l'historique des transactions."), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(6)
        pdf.set_font("Helvetica", "I", 7)
        pdf.multi_cell(0, 4, _t(DISCLAIMER))
        return bytes(pdf.output())

    pdf.section("Historique des transactions")
    rows = [[r["date"], r["type"], r["ticker"], f"{r['quantite']:g}", _eur(r["prix"]), _eur(r["frais"]), _eur(r["montant"])]
            for r in tx.to_dict("records")]
    pdf.grid(["Date", "Type", "Symbole", "Qté", "Prix unitaire", "Frais", "Montant"], rows, [24, 24, 24, 16, 30, 24, 30])

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 7)
    pdf.multi_cell(0, 4, _t(DISCLAIMER))
    return bytes(pdf.output())


def monthly_pdf(text, mode_label, generated_at):
    pdf = Report(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, _t(f"Bilan mensuel - {generated_at:%m/%Y}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, _t(f"Généré le {generated_at:%d/%m/%Y à %H:%M} - {mode_label}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _t(text.replace("**", "").replace("#", "")))
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 7)
    pdf.multi_cell(0, 4, _t("Texte généré par une intelligence artificielle à partir des données réelles du portefeuille "
                            f"(source des cours : {SOURCE}). Information générale, pas un conseil en investissement. {DISCLAIMER}"))
    return bytes(pdf.output())
