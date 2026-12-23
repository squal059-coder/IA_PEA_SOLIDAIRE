import plotly.graph_objects as go
import streamlit as st

from ia_pea.config import DISCLAIMER
from ia_pea.data import SOURCE

ACCENT = "#ff9900"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono:wght@500&display=swap');
html, body, [class*="css"], .stMarkdown, .stText { font-family: 'IBM Plex Sans', sans-serif; }
[data-testid="stMetricValue"] { font-family: 'IBM Plex Mono', monospace; }
[data-testid="stMetric"] { background:#161b26; border:1px solid #262c3a; border-radius:10px; padding:12px 16px; }
.block-container { padding-top: 2rem; }
.ia-disclaimer { margin-top:3rem; padding:12px 16px; border-left:3px solid #ff9900; background:#161b26; font-size:0.8rem; color:#a8b0c0; }
@media (max-width: 640px) { .block-container { padding-left:1rem; padding-right:1rem; } h1 { font-size:1.6rem; } }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def disclaimer():
    st.markdown(f'<div class="ia-disclaimer" data-testid="disclaimer">⚠️ {DISCLAIMER}</div>', unsafe_allow_html=True)


def source_caption(fetched_at, market_date=None):
    date_txt = f" · Dernière clôture : {market_date}" if market_date else ""
    st.caption(f"Source : {SOURCE}{date_txt} · Données récupérées le {fetched_at:%d/%m/%Y à %H:%M} (heure de Paris)")


def dark_layout(fig, height=420):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", y=1.08),
    )
    return fig


def line_chart(df, title=None, height=360):
    fig = go.Figure(go.Scatter(x=df.index, y=df["Close"], line=dict(color=ACCENT, width=2), name="Clôture"))
    fig.update_layout(title=title)
    return dark_layout(fig, height)
