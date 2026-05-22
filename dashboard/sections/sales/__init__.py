"""Seção Vendas & Receita.

Interface pública: `render(data)` — consumida por `app.py` e pela página
`dashboard/pages/1_vendas_receita.py`.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.sections.sales import charts, kpis
from dashboard.utils import layout, theme

PERIODO_LABEL = "13/12/2025 a 11/01/2026"


def _tone_for_growth(growth_pct: float | None) -> str:
    if growth_pct is None:
        return "neutral"
    if growth_pct >= 5:
        return "positive"
    if growth_pct <= -5:
        return "negative"
    return "warning" if abs(growth_pct) >= 1 else "neutral"


def _delta_color(value: float | None) -> str:
    if value is None:
        return "neutral"
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "neutral"


def render(data: dict[str, pd.DataFrame]) -> None:
    """Renderiza a seção Vendas & Receita no Streamlit.

    `data` é o dict devolvido por `dashboard.data.connection.load_all()`,
    contendo as chaves `vendas`, `produtos`, `clientes`, `competidores`.
    """
    vendas = data["vendas"]
    produtos = data["produtos"]

    layout.section_header(
        title="Vendas & Receita",
        subtitle="Saúde do faturamento, ritmo semanal e onde a receita está sendo gerada",
        period=PERIODO_LABEL,
    )

    receita_total = kpis.receita_total(vendas)
    ticket = kpis.ticket_medio(vendas)
    itens = kpis.itens_vendidos(vendas)
    wow = kpis.crescimento_wow(vendas)
    mix = kpis.mix_por_canal(vendas)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        layout.kpi_card(
            label="Receita total",
            value=theme.fmt_brl(receita_total),
            help_text="Soma de preço × quantidade no período",
        )
    with col2:
        layout.kpi_card(
            label="Ticket médio",
            value=theme.fmt_brl(ticket),
            help_text="Receita ÷ nº de pedidos",
        )
    with col3:
        layout.kpi_card(
            label="Itens vendidos",
            value=theme.fmt_int(itens),
            help_text="Soma de unidades no período",
        )
    with col4:
        wow_pct = wow["crescimento_pct"]
        delta_str = (
            f"{theme.fmt_pct(wow_pct, casas=1)} vs. semana anterior"
            if wow_pct is not None
            else "Sem semana de comparação"
        )
        layout.kpi_card(
            label="Crescimento WoW",
            value=theme.fmt_brl(wow["receita_ultima"]) if wow["receita_ultima"] is not None else "—",
            delta=delta_str,
            delta_color=_delta_color(wow_pct),
            help_text="Receita da última semana cheia vs. anterior",
        )

    ecom_pct = mix.get("ecommerce_pct")
    loja_pct = mix.get("loja_fisica_pct")
    canal_dominante = mix.get("canal_dominante")
    narrativa = (
        f"No período de {PERIODO_LABEL}, a operação registrou "
        f"<b>{theme.fmt_brl(receita_total)}</b> em receita com ticket médio de "
        f"<b>{theme.fmt_brl(ticket)}</b>. "
    )
    if wow["crescimento_pct"] is not None:
        sentido = "alta" if wow["crescimento_pct"] >= 0 else "queda"
        narrativa += (
            f"A última semana fechada teve <b>{sentido} de "
            f"{theme.fmt_pct(abs(wow['crescimento_pct']), casas=1)}</b> "
            f"sobre a anterior. "
        )
    if ecom_pct is not None and loja_pct is not None:
        narrativa += (
            f"O mix permanece dividido em "
            f"<b>{theme.fmt_pct(ecom_pct)} ecommerce</b> e "
            f"<b>{theme.fmt_pct(loja_pct)} loja física</b>"
        )
        if canal_dominante:
            nome = "ecommerce" if canal_dominante == "ecommerce" else "loja física"
            narrativa += f", com <b>{nome}</b> liderando."
        else:
            narrativa += "."
    layout.narrative_block(narrativa, tone=_tone_for_growth(wow["crescimento_pct"]))

    serie_diaria = kpis.serie_receita_diaria(vendas)
    fig_serie = charts.serie_temporal_receita(serie_diaria)
    pico = kpis.pico_diario(serie_diaria)
    if pico is not None:
        st.caption(
            f"Pico de receita diária em {pico['data'].strftime('%d/%m/%Y')} "
            f"({theme.fmt_brl(pico['receita'])}). "
            f"Média móvel 7d encerra em {theme.fmt_brl(pico['mm7d_final'])}."
        )
    st.plotly_chart(fig_serie, use_container_width=True)

    receita_semanal = kpis.receita_por_canal_semanal(vendas)
    fig_canal = charts.receita_canal_semanal(receita_semanal)
    if not receita_semanal.empty:
        ultima_semana = receita_semanal["semana"].max()
        top_canal = (
            receita_semanal[receita_semanal["semana"] == ultima_semana]
            .sort_values("receita", ascending=False)
            .head(1)
        )
        if not top_canal.empty:
            nome_canal = top_canal.iloc[0]["canal_venda"]
            valor = top_canal.iloc[0]["receita"]
            st.caption(
                f"Última semana ({ultima_semana.strftime('%d/%m')}): "
                f"{nome_canal.replace('_', ' ')} liderou com {theme.fmt_brl(valor)}."
            )
    st.plotly_chart(fig_canal, use_container_width=True)

    heatmap = kpis.heatmap_hora_dia(vendas)
    fig_heat = charts.heatmap_dia_hora(heatmap)
    janela = kpis.janela_pico(heatmap)
    if janela is not None:
        st.caption(
            f"Janela de pico: {janela['dia_semana']} às {janela['hora']:02d}h "
            f"concentra {theme.fmt_brl(janela['receita'])} no período."
        )
    st.plotly_chart(fig_heat, use_container_width=True)

    top_prod = kpis.top_produtos(vendas, produtos, n=10)
    if not top_prod.empty:
        share_top5 = top_prod.head(5)["receita"].sum() / receita_total * 100 if receita_total else 0
        st.caption(
            f"Top 5 produtos respondem por {theme.fmt_pct(share_top5)} da receita total — "
            "concentração saudável quando abaixo de 40%."
        )
    st.dataframe(
        top_prod,
        hide_index=True,
        use_container_width=True,
        column_config={
            "id_produto": st.column_config.TextColumn("ID"),
            "nome_produto": st.column_config.TextColumn("Produto"),
            "categoria": st.column_config.TextColumn("Categoria"),
            "receita": st.column_config.NumberColumn(
                "Receita", format="R$ %.2f"
            ),
            "quantidade": st.column_config.NumberColumn(
                "Qtde", format="%d"
            ),
            "ticket_medio": st.column_config.NumberColumn(
                "Ticket médio", format="R$ %.2f"
            ),
            "pedidos": st.column_config.NumberColumn(
                "Pedidos", format="%d"
            ),
        },
    )

    layout.divider()


__all__ = ["render"]
