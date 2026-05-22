"""Entrypoint do dashboard de ecommerce.

Orquestrador minimalista: carrega os dados uma vez e chama `render(data)` de
cada seção. As seções vivem em `dashboard/sections/<dominio>/__init__.py` e
são donas das suas próprias métricas e gráficos — ver design_system.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from dashboard.data.cache import get_data, refresh_button
from dashboard.utils import layout, theme

st.set_page_config(
    page_title="Dashboard Ecommerce",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _render_title() -> None:
    st.markdown(
        f"""
        <div style="font-family:Inter,'Segoe UI',sans-serif;">
          <div style="font-size:32px;font-weight:700;color:{theme.PRIMARY};line-height:1.1;">
            Dashboard Ecommerce
          </div>
          <div style="font-size:14px;color:{theme.MUTED};margin-top:4px;">
            Visão executiva — vendas, pricing e clientes
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _placeholder(section: str, owner: str) -> None:
    """Placeholder até a Fase 3 conectar as seções implementadas pelos especialistas."""
    layout.narrative_block(
        f"Seção <strong>{section}</strong> em construção por <em>{owner}</em>. "
        f"Será integrada na Fase 3 via <code>dashboard/sections/{section.lower()}/__init__.py::render(data)</code>.",
        tone="warning",
    )


def main() -> None:
    _render_title()

    data = get_data()

    with st.sidebar:
        st.markdown("### Visão geral dos dados")
        st.metric("Vendas", f"{len(data['vendas']):,}".replace(",", "."))
        st.metric("Produtos", f"{len(data['produtos']):,}".replace(",", "."))
        st.metric("Clientes", f"{len(data['clientes']):,}".replace(",", "."))
        st.metric("Snapshots concorrentes", f"{len(data['competidores']):,}".replace(",", "."))
        refresh_button()
        st.caption("Páginas detalhadas no menu acima.")

    # --- Seção 1: Vendas & Receita (owner: sales-expert) ---
    try:
        from dashboard.sections.sales import render as render_sales

        render_sales(data)
    except ModuleNotFoundError:
        layout.section_header("Vendas & Receita", subtitle="Receita, ticket, mix por canal e categoria")
        _placeholder("Sales", "sales-expert")

    layout.divider()

    # --- Seção 2: Pricing & Margem (owner: pricing-expert) ---
    try:
        from dashboard.sections.pricing import render as render_pricing

        render_pricing(data)
    except ModuleNotFoundError:
        layout.section_header("Pricing & Margem", subtitle="Posicionamento competitivo e elasticidade")
        _placeholder("Pricing", "pricing-expert")

    layout.divider()

    # --- Seção 3: Clientes & Comportamento (owner: customers-expert) ---
    try:
        from dashboard.sections.customers import render as render_customers

        render_customers(data)
    except ModuleNotFoundError:
        layout.section_header("Clientes & Comportamento", subtitle="Recência, frequência e geografia")
        _placeholder("Customers", "customers-expert")


if __name__ == "__main__":
    main()
