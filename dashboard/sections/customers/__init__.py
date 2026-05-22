"""Seção Clientes & Comportamento — interface pública.

Conforme design_system.md §8, esta seção expõe apenas `render(data)`. A lógica
de KPIs vive em `kpis.py` e os gráficos em `charts.py`.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.sections.customers import charts, kpis
from dashboard.utils import layout, theme


def _format_period(vendas: pd.DataFrame) -> str:
    if vendas.empty:
        return "—"
    inicio = vendas["data_venda"].min().strftime("%d/%m/%Y")
    fim = vendas["data_venda"].max().strftime("%d/%m/%Y")
    return f"{inicio} a {fim}"


def _drilldown_table(per_cust: pd.DataFrame, top_n: int = 20) -> None:
    df = per_cust.head(top_n).copy()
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
    df["ultima_compra"] = df["ultima_compra"].dt.strftime("%d/%m/%Y")
    df["recencia_dias"] = df["recencia_dias"].round(1)

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True,
        column_config={
            "nome_cliente": st.column_config.TextColumn("Cliente", width="medium"),
            "estado": st.column_config.TextColumn("UF", width="small"),
            "pedidos": st.column_config.NumberColumn("Pedidos", format="%d"),
            "receita": st.column_config.NumberColumn(
                "Receita total", format="R$ %.2f"
            ),
            "ticket_medio": st.column_config.NumberColumn(
                "Ticket médio", format="R$ %.2f"
            ),
            "ultima_compra": st.column_config.TextColumn("Última compra"),
            "recencia_dias": st.column_config.NumberColumn(
                "Recência (dias)", format="%.1f"
            ),
        },
    )


def render(data: dict[str, pd.DataFrame]) -> None:
    """Renderiza a seção completa no Streamlit. `data` vem de `load_all()`."""
    vendas = data["vendas"]

    layout.section_header(
        title="Clientes & Comportamento",
        subtitle="Quem compra, com que frequência, o que compram e onde estão",
        period=_format_period(vendas),
    )

    k = kpis.compute(data)

    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        layout.kpi_card(
            "Clientes ativos",
            theme.fmt_int(k.clientes_ativos),
            help_text=f"Distinct id_cliente em vendas ({theme.fmt_int(k.pedidos_total)} pedidos).",
        )
    with c2:
        layout.kpi_card(
            "Ticket médio",
            theme.fmt_brl(k.ticket_medio_cliente),
            help_text="Receita total ÷ pedidos no período.",
        )
    with c3:
        layout.kpi_card(
            "Frequência média",
            f"{k.frequencia_media:.1f} pedidos",
            help_text=f"Pedidos ÷ {theme.fmt_int(k.clientes_ativos)} clientes.",
        )
    with c4:
        tone_top: layout.DeltaColor = (
            "negative" if k.receita_top_decil_pct >= 30 else "neutral"
        )
        layout.kpi_card(
            "Top 10% — share de receita",
            theme.fmt_pct(k.receita_top_decil_pct),
            delta=f"Categoria líder: {k.categoria_top_nome} ({theme.fmt_pct(k.categoria_top_share)})",
            delta_color=tone_top,
            help_text=f"Recência média: {k.recencia_media_dias:.1f} dias (ref. {k.data_referencia.strftime('%d/%m/%Y')}).",
        )

    tone = "warning" if k.receita_top_decil_pct >= 30 else "neutral"
    layout.narrative_block(
        (
            f"A base de <strong>{theme.fmt_int(k.clientes_ativos)} clientes</strong> "
            f"gerou <strong>{theme.fmt_brl(k.receita_total)}</strong> em "
            f"{theme.fmt_int(k.pedidos_total)} pedidos no período. "
            f"O <strong>top 10%</strong> concentra <strong>{theme.fmt_pct(k.receita_top_decil_pct)}</strong> "
            f"da receita — categoria líder é <strong>{k.categoria_top_nome}</strong> "
            f"({theme.fmt_pct(k.categoria_top_share)} do total). Recência média de "
            f"<strong>{k.recencia_media_dias:.1f} dias</strong> indica base engajada na janela."
        ),
        tone=tone,
    )

    # --- Linha 1: geografia + distribuição ---
    by_state = kpis.customers_by_state(data)
    per_cust = kpis.per_customer(data)

    g1, g2 = st.columns(2, gap="large")
    with g1:
        st.plotly_chart(charts.revenue_by_state(by_state), use_container_width=True)
        top_uf = by_state.iloc[0] if not by_state.empty else None
        if top_uf is not None:
            share_uf = top_uf["receita"] / k.receita_total * 100 if k.receita_total else 0
            st.caption(
                f"Insight: <strong>{top_uf['estado']}</strong> lidera com "
                f"{theme.fmt_brl(top_uf['receita'])} ({theme.fmt_pct(share_uf)} do total) "
                f"em {int(top_uf['clientes'])} cliente(s) — concentração geográfica relevante.",
                unsafe_allow_html=True,
            )

    with g2:
        st.plotly_chart(charts.orders_per_customer_hist(per_cust), use_container_width=True)
        if not per_cust.empty:
            max_pedidos = int(per_cust["pedidos"].max())
            mediana = per_cust["pedidos"].median()
            st.caption(
                f"Insight: mediana de <strong>{mediana:.0f} pedidos/cliente</strong>; "
                f"o cliente mais ativo fez <strong>{max_pedidos}</strong>. "
                "Barras verdes destacam os <em>high-value</em> (top 10% por receita).",
                unsafe_allow_html=True,
            )

    # --- Linha 2: heatmap categoria × estado ---
    matrix = kpis.category_state_matrix(data)
    st.plotly_chart(charts.category_state_heatmap(matrix), use_container_width=True)
    if not matrix.empty:
        cat_estado = matrix.stack().idxmax()
        cat_estado_val = matrix.stack().max()
        st.caption(
            f"Insight: maior afinidade regional — clientes de <strong>{cat_estado[0]}</strong> "
            f"concentram <strong>{cat_estado_val:.1f}%</strong> da sua receita em "
            f"<strong>{cat_estado[1]}</strong>. Use para sortimento local e campanhas dirigidas.",
            unsafe_allow_html=True,
        )

    # --- Linha 3: Lorenz ---
    st.plotly_chart(charts.lorenz_curve(per_cust), use_container_width=True)
    st.caption(
        f"Insight: top 10% dos clientes concentra <strong>{theme.fmt_pct(k.receita_top_decil_pct)}</strong> "
        "da receita. Curva afastada da diagonal = base concentrada (risco de churn nos heavy buyers).",
        unsafe_allow_html=True,
    )

    # --- Tabela drill-down ---
    st.markdown(
        f"<div style=\"font-size:14px;font-weight:600;color:{theme.PRIMARY};"
        "margin:24px 0 8px 0;\">Top 20 clientes por receita</div>",
        unsafe_allow_html=True,
    )
    _drilldown_table(per_cust, top_n=20)

    layout.divider()
