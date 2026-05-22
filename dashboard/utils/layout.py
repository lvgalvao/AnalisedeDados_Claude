"""Componentes de layout reusáveis do dashboard.

Toda seção (sales, pricing, customers) consome estas funções para manter
consistência visual. Mudanças aqui exigem aviso ao time — a API é estável.
"""
from __future__ import annotations

from typing import Literal

import streamlit as st

from dashboard.utils import theme

DeltaColor = Literal["positive", "negative", "neutral"]
Tone = Literal["neutral", "positive", "warning", "negative"]


_TONE_COLOR = {
    "neutral": theme.MUTED,
    "positive": theme.ACCENT,
    "warning": theme.WARN,
    "negative": theme.DANGER,
}

_DELTA_COLOR = {
    "positive": theme.ACCENT,
    "negative": theme.DANGER,
    "neutral": theme.MUTED,
}


def section_header(
    title: str,
    subtitle: str | None = None,
    period: str | None = None,
) -> None:
    """Renderiza o header padrão de uma seção (Vendas, Pricing, Customers)."""
    period_html = (
        f'<div style="font-size:12px;color:{theme.MUTED};margin-top:4px;">'
        f"Período: {period}</div>"
        if period
        else ""
    )
    subtitle_html = (
        f'<div style="font-size:14px;color:{theme.MUTED};margin-top:2px;">{subtitle}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        f"""
        <div style="margin: 24px 0 8px 0;">
          <div style="font-size:24px;font-weight:700;color:{theme.PRIMARY};
                      font-family:Inter,'Segoe UI',sans-serif;line-height:1.2;">
            {title}
          </div>
          {subtitle_html}
          {period_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(
    label: str,
    value: str,
    delta: str | None = None,
    delta_color: DeltaColor = "neutral",
    help_text: str | None = None,
) -> None:
    """Card de KPI. `value` deve vir já formatado (use theme.fmt_brl/fmt_int/fmt_pct)."""
    color = _DELTA_COLOR.get(delta_color, theme.MUTED)
    delta_html = (
        f'<div style="font-size:13px;font-weight:600;color:{color};margin-top:6px;">{delta}</div>'
        if delta
        else ""
    )
    help_html = (
        f'<div style="font-size:11px;color:{theme.MUTED};margin-top:8px;">{help_text}</div>'
        if help_text
        else ""
    )
    st.markdown(
        f"""
        <div style="background:#FFFFFF;border:1px solid #E5E7EB;border-radius:10px;
                    padding:16px 20px;height:100%;
                    font-family:Inter,'Segoe UI',sans-serif;">
          <div style="font-size:12px;font-weight:500;color:{theme.MUTED};
                      text-transform:uppercase;letter-spacing:0.04em;">{label}</div>
          <div style="font-size:28px;font-weight:700;color:{theme.PRIMARY};
                      margin-top:6px;line-height:1.1;">{value}</div>
          {delta_html}
          {help_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def narrative_block(text: str, tone: Tone = "neutral") -> None:
    """Bloco de leitura executiva (1–3 frases) com borda lateral colorida pelo tom."""
    color = _TONE_COLOR.get(tone, theme.MUTED)
    st.markdown(
        f"""
        <div style="background:#F9FAFB;border-left:4px solid {color};
                    border-radius:6px;padding:12px 16px;margin:16px 0;
                    font-family:Inter,'Segoe UI',sans-serif;
                    font-size:14px;line-height:1.5;color:{theme.PRIMARY};">
          {text}
        </div>
        """,
        unsafe_allow_html=True,
    )


def divider() -> None:
    """Divisor entre seções — 48px de respiro acima e abaixo."""
    st.markdown(
        f"""
        <div style="margin:48px 0;border-top:1px solid #E5E7EB;"></div>
        """,
        unsafe_allow_html=True,
    )
