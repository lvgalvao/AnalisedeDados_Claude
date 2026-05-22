"""Página dedicada — Clientes & Comportamento.

Drill-down expandido sobre a seção homônima exibida no `app.py`. Reaproveita
`render(data)` para garantir paridade visual e adiciona filtros + tabela
completa dos 50 clientes (segundo design_system.md §8).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.data.connection import load_all
from dashboard.sections.customers import kpis
from dashboard.sections.customers import render as render_customers
from dashboard.utils import layout, theme

st.set_page_config(
    page_title="Clientes & Comportamento",
    page_icon=":busts_in_silhouette:",
    layout="wide",
)


@st.cache_data(ttl=600, show_spinner="Carregando dados do Supabase…")
def _load() -> dict[str, pd.DataFrame]:
    return load_all()


def _filter_data(data: dict[str, pd.DataFrame], ufs: list[str]) -> dict[str, pd.DataFrame]:
    """Aplica filtro de UF cruzando `clientes.estado`."""
    if not ufs:
        return data
    clientes = data["clientes"]
    ids = set(clientes.loc[clientes["estado"].isin(ufs), "id_cliente"])
    vendas = data["vendas"]
    return {
        "vendas": vendas[vendas["id_cliente"].isin(ids)].copy(),
        "produtos": data["produtos"],
        "clientes": clientes[clientes["estado"].isin(ufs)].copy(),
        "competidores": data["competidores"],
    }


def _full_customer_table(per_cust: pd.DataFrame) -> None:
    df = per_cust.copy()
    df["ultima_compra"] = df["ultima_compra"].dt.strftime("%d/%m/%Y")
    df["recencia_dias"] = df["recencia_dias"].round(1)
    df = df[
        [
            "nome_cliente",
            "estado",
            "pedidos",
            "receita",
            "ticket_medio",
            "ultima_compra",
            "recencia_dias",
        ]
    ]
    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True,
        column_config={
            "nome_cliente": st.column_config.TextColumn("Cliente", width="medium"),
            "estado": st.column_config.TextColumn("UF", width="small"),
            "pedidos": st.column_config.NumberColumn("Pedidos", format="%d"),
            "receita": st.column_config.NumberColumn("Receita total", format="R$ %.2f"),
            "ticket_medio": st.column_config.NumberColumn("Ticket médio", format="R$ %.2f"),
            "ultima_compra": st.column_config.TextColumn("Última compra"),
            "recencia_dias": st.column_config.NumberColumn("Recência (dias)", format="%.1f"),
        },
    )


def main() -> None:
    data = _load()

    with st.sidebar:
        st.markdown("### Filtros — Clientes")
        ufs_disponiveis = sorted(data["clientes"]["estado"].dropna().unique().tolist())
        ufs_selecionadas = st.multiselect(
            "Estados (UF)",
            options=ufs_disponiveis,
            default=[],
            help="Vazio = todos os estados.",
        )
        st.caption(
            f"Base completa: {len(data['clientes'])} clientes em "
            f"{len(ufs_disponiveis)} estados."
        )

    filtered = _filter_data(data, ufs_selecionadas)

    if filtered["vendas"].empty:
        layout.section_header(
            "Clientes & Comportamento",
            subtitle="Drill-down completo",
        )
        layout.narrative_block(
            "Nenhuma venda encontrada para o filtro atual.",
            tone="warning",
        )
        return

    render_customers(filtered)

    # Drill-down: tabela completa de todos os clientes (50 no máximo)
    layout.section_header(
        "Lista completa de clientes",
        subtitle="Receita, frequência e recência por cliente — útil para CRM e campanhas",
    )
    per_cust_full = kpis.per_customer(filtered)
    layout.narrative_block(
        (
            f"Mostrando <strong>{len(per_cust_full)}</strong> cliente(s) "
            "após filtro. Ordenado por receita decrescente — use a busca da "
            "tabela (clique no cabeçalho) para ordenar por recência ou ticket."
        ),
        tone="neutral",
    )
    _full_customer_table(per_cust_full)


if __name__ == "__main__":
    main()
