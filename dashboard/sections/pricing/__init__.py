"""Seção Pricing & Margem — interface pública é só `render(data)`.

Conta a história de posicionamento competitivo:
  1. Onde estamos baratos demais (margem na mesa, gap negativo).
  2. Onde estamos caros (risco de perder venda, gap positivo).
  3. Como o preço próprio se movimentou ao longo do período.

A tabela `preco_competidores` é um SNAPSHOT único (11/01/2026, 4 concorrentes,
100% dos 215 SKUs). Não tratamos como série temporal — a evolução vem de
`vendas.preco_unitario`.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.sections.pricing import charts, kpis
from dashboard.utils import layout, theme


def _periodo_label(vendas: pd.DataFrame) -> str:
    if vendas.empty:
        return "—"
    inicio = vendas["data_venda"].min().strftime("%d/%m/%Y")
    fim = vendas["data_venda"].max().strftime("%d/%m/%Y")
    return f"{inicio} → {fim} (snapshot competidores: 11/01/2026)"


def _narrativa(
    summary: pd.DataFrame,
    gap: dict[str, float],
    pct_acima: float,
    pct_abaixo: float,
    gap_competidor: pd.DataFrame,
) -> tuple[str, str]:
    if summary.empty:
        return ("Sem cobertura competitiva para calcular o posicionamento.", "neutral")

    muito_caros = summary["gap_pct"].gt(20).sum()
    muito_baratos = summary["gap_pct"].lt(-20).sum()

    if not gap_competidor.empty:
        mais_caro = gap_competidor.sort_values("gap_pct_medio", ascending=False).iloc[0]
        mais_barato = gap_competidor.sort_values("gap_pct_medio").iloc[0]
        contexto_conc = (
            f" Contra <strong>{mais_caro['nome_concorrente']}</strong> estamos em média "
            f"{mais_caro['gap_pct_medio']:+.1f}% (mais caros); contra "
            f"<strong>{mais_barato['nome_concorrente']}</strong>, "
            f"{mais_barato['gap_pct_medio']:+.1f}%."
        )
    else:
        contexto_conc = ""

    texto = (
        f"<strong>{pct_acima:.0f}%</strong> dos SKUs estão acima da mediana de concorrentes "
        f"e <strong>{pct_abaixo:.0f}%</strong> abaixo. O gap médio é "
        f"<strong>{theme.fmt_brl(gap['abs'])}</strong> "
        f"(<strong>{gap['pct']:+.1f}%</strong>). "
        f"<strong>{int(muito_caros)}</strong> produtos estão >20% acima da mediana — "
        f"risco direto de perder venda — e <strong>{int(muito_baratos)}</strong> "
        f"estão >20% abaixo — margem na mesa para reprecificar." + contexto_conc
    )

    if gap["pct"] > 10 or muito_caros >= 10:
        tone = "negative"
    elif gap["pct"] < -10 or muito_baratos >= 10:
        tone = "warning"
    elif abs(gap["pct"]) <= 2:
        tone = "positive"
    else:
        tone = "neutral"
    return texto, tone


def _format_drilldown(summary: pd.DataFrame, receita: pd.DataFrame) -> pd.DataFrame:
    base = summary.merge(receita, on="id_produto", how="left")
    base["receita_periodo"] = base["receita_periodo"].fillna(0.0)
    base["qtd_vendida"] = base["qtd_vendida"].fillna(0).astype(int)
    base = base.sort_values("receita_periodo", ascending=False).head(20)
    return base[
        [
            "nome_produto",
            "categoria",
            "marca",
            "preco_atual",
            "concorrente_min",
            "concorrente_mediana",
            "concorrente_max",
            "gap_pct",
            "receita_periodo",
            "qtd_vendida",
        ]
    ].rename(
        columns={
            "nome_produto": "Produto",
            "categoria": "Categoria",
            "marca": "Marca",
            "preco_atual": "Nosso preço",
            "concorrente_min": "Concorrente min",
            "concorrente_mediana": "Mediana concorrentes",
            "concorrente_max": "Concorrente max",
            "gap_pct": "Gap %",
            "receita_periodo": "Receita no período",
            "qtd_vendida": "Qtd vendida",
        }
    )


def render(data: dict[str, pd.DataFrame]) -> None:
    """Renderiza a seção completa no Streamlit. `data` é o dict de `load_all()`."""
    vendas = data.get("vendas", pd.DataFrame())
    produtos = data.get("produtos", pd.DataFrame())
    competidores = data.get("competidores", pd.DataFrame())

    summary = kpis.build_competitor_summary(produtos, competidores)
    receita = kpis.receita_por_produto(vendas)
    gap_competidor = kpis.gap_por_concorrente(produtos, competidores)
    gap_medio = kpis.kpi_gap_medio(summary)
    pct_acima = kpis.kpi_pct_acima_mediana(summary)
    pct_abaixo = kpis.kpi_pct_abaixo_mediana(summary)
    var_preco = kpis.kpi_variacao_preco_unitario(vendas)

    layout.section_header(
        "Pricing & Margem",
        subtitle="Posicionamento competitivo, gaps e movimento do preço próprio",
        period=_periodo_label(vendas),
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        layout.kpi_card(
            "Preço médio próprio",
            theme.fmt_brl(kpis.kpi_preco_medio_proprio(produtos)),
            delta=f"vs concorrentes: {theme.fmt_brl(kpis.kpi_preco_medio_concorrentes(competidores))}",
            delta_color="neutral",
            help_text="Média simples sobre produtos.preco_atual",
        )
    with c2:
        delta_color = "negative" if pct_acima > 50 else "positive" if pct_acima < 30 else "neutral"
        layout.kpi_card(
            "SKUs acima da mediana",
            theme.fmt_pct(pct_acima),
            delta=f"{theme.fmt_pct(pct_abaixo)} abaixo da mediana",
            delta_color=delta_color,
            help_text="% de SKUs com preço próprio > mediana dos 4 concorrentes",
        )
    with c3:
        gap_color = (
            "negative" if gap_medio["pct"] > 5
            else "positive" if gap_medio["pct"] < -5
            else "neutral"
        )
        layout.kpi_card(
            "Gap médio vs mediana",
            theme.fmt_brl(gap_medio["abs"]),
            delta=f"{gap_medio['pct']:+.1f}%",
            delta_color=gap_color,
            help_text="Diferença média entre nosso preço e a mediana dos concorrentes",
        )
    with c4:
        var_color = (
            "positive" if var_preco["variacao_pct"] > 0
            else "negative" if var_preco["variacao_pct"] < -2
            else "neutral"
        )
        layout.kpi_card(
            "Variação preço unitário",
            f"{var_preco['variacao_pct']:+.1f}%",
            delta=f"{theme.fmt_brl(var_preco['inicio'])} → {theme.fmt_brl(var_preco['fim'])}",
            delta_color=var_color,
            help_text="Comparativo 1ª vs 2ª metade do período (ponderado por quantidade)",
        )

    texto, tone = _narrativa(summary, gap_medio, pct_acima, pct_abaixo, gap_competidor)
    layout.narrative_block(texto, tone=tone)

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(
            charts.scatter_proprio_vs_concorrentes(summary, receita),
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.caption(
            "Pontos acima da linha de 45° indicam SKUs onde o concorrente cobra mais "
            "(oportunidade de margem). Tamanho do ponto = receita gerada no período."
        )
    with col_b:
        st.plotly_chart(
            charts.bar_gap_por_concorrente(gap_competidor),
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.caption(
            "Gap positivo = estamos acima do concorrente; negativo = estamos abaixo. "
            "Cores fixas por marketplace (Amazon, Magalu, Mercado Livre, Shopee)."
        )

    st.plotly_chart(
        charts.box_gap_por_categoria(summary),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.caption(
        "Distribuição do gap % por categoria — categorias com mediana acima de 0 "
        "concentram exposição competitiva."
    )

    drill = _format_drilldown(summary, receita)
    st.markdown(
        f"<div style='font-size:14px;font-weight:600;color:{theme.PRIMARY};"
        "margin:16px 0 4px 0;'>Top 20 SKUs por receita — drill-down de pricing</div>",
        unsafe_allow_html=True,
    )
    st.dataframe(
        drill,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Nosso preço": st.column_config.NumberColumn(format="R$ %.2f"),
            "Concorrente min": st.column_config.NumberColumn(format="R$ %.2f"),
            "Mediana concorrentes": st.column_config.NumberColumn(format="R$ %.2f"),
            "Concorrente max": st.column_config.NumberColumn(format="R$ %.2f"),
            "Gap %": st.column_config.NumberColumn(format="%+.1f%%"),
            "Receita no período": st.column_config.NumberColumn(format="R$ %.2f"),
            "Qtd vendida": st.column_config.NumberColumn(format="%d"),
        },
    )

    layout.divider()
