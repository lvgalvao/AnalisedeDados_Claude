"""Página Streamlit — Vendas & Receita (drill-down da seção).

Esta página é a visualização aprofundada do domínio Sales. Reaproveita
o `render()` da seção para evitar divergência entre o resumo no `app.py`
e a página detalhada (single source of truth — design system §8).

Usa `dashboard.data.cache.get_data` (não `load_all` direto) para compartilhar
o cache TTL 300s com `app.py` e demais páginas — design system §9.
"""
from __future__ import annotations

import streamlit as st

from dashboard.data.cache import get_data
from dashboard.sections.sales import render as render_sales


def main() -> None:
    st.set_page_config(
        page_title="Vendas & Receita — Dashboard Ecommerce",
        page_icon=":chart_with_upwards_trend:",
        layout="wide",
    )
    data = get_data()
    render_sales(data)


main()
