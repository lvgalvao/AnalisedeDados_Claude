"""Página drill-down: Pricing & Margem.

Versão aprofundada da seção homônima. Mantém o resumo executivo (via
`sections.pricing.render`) e adiciona filtros por categoria/marca/concorrente,
foco em gap positivo/negativo, séries temporais e exportação.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.data.connection import load_all
from dashboard.sections.pricing import charts, kpis
from dashboard.sections.pricing import render as render_pricing
from dashboard.utils import layout, theme

st.set_page_config(
    page_title="Pricing & Margem · Drill-down",
    page_icon=":moneybag:",
    layout="wide",
)


@st.cache_data(ttl=600, show_spinner="Carregando dados do Supabase…")
def _load_cached() -> dict:
    return load_all()


def _resumo_executivo(data: dict[str, pd.DataFrame]) -> None:
    """Reaproveita o resumo da seção e segue para o drill-down."""
    render_pricing(data)


def _aplica_filtros(
    summary: pd.DataFrame,
    receita: pd.DataFrame,
    *,
    categorias: list[str],
    marcas: list[str],
) -> pd.DataFrame:
    base = summary.merge(receita, on="id_produto", how="left")
    base["receita_periodo"] = base["receita_periodo"].fillna(0.0)
    base["qtd_vendida"] = base["qtd_vendida"].fillna(0).astype(int)
    if categorias:
        base = base[base["categoria"].isin(categorias)]
    if marcas:
        base = base[base["marca"].isin(marcas)]
    return base


def _drilldown(data: dict[str, pd.DataFrame]) -> None:
    vendas = data["vendas"]
    produtos = data["produtos"]
    competidores = data["competidores"]

    summary = kpis.build_competitor_summary(produtos, competidores)
    receita = kpis.receita_por_produto(vendas)

    layout.section_header(
        "Drill-down de Pricing",
        subtitle="Filtre por categoria, marca e concorrente para investigar o gap",
    )

    if summary.empty:
        st.info("Sem cobertura competitiva para drill-down.")
        return

    categorias_disp = sorted(summary["categoria"].dropna().unique().tolist())
    marcas_disp = sorted(summary["marca"].dropna().unique().tolist())
    concorrentes_disp = sorted(
        competidores["nome_concorrente"].dropna().unique().tolist()
    )

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        f_categorias = st.multiselect("Categorias", categorias_disp)
    with col_f2:
        f_marcas = st.multiselect("Marcas", marcas_disp)
    with col_f3:
        f_concorrentes = st.multiselect(
            "Concorrentes (afeta gráfico por concorrente)",
            concorrentes_disp,
        )

    filtrado = _aplica_filtros(
        summary, receita, categorias=f_categorias, marcas=f_marcas
    )

    n_skus = len(filtrado)
    cobertos = filtrado.dropna(subset=["gap_pct"])
    gap_medio_pct = float(cobertos["gap_pct"].mean()) if not cobertos.empty else 0.0
    receita_total = float(filtrado["receita_periodo"].sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        layout.kpi_card("SKUs no filtro", theme.fmt_int(n_skus))
    with c2:
        layout.kpi_card(
            "Gap médio (%)",
            f"{gap_medio_pct:+.1f}%",
            delta_color="negative" if gap_medio_pct > 5
            else "positive" if gap_medio_pct < -5
            else "neutral",
        )
    with c3:
        layout.kpi_card(
            "Receita do recorte",
            theme.fmt_brl(receita_total),
            help_text="Soma de receita no período para os SKUs do filtro",
        )
    with c4:
        muito_caros = int(cobertos["gap_pct"].gt(20).sum())
        layout.kpi_card(
            "SKUs >20% acima",
            theme.fmt_int(muito_caros),
            delta_color="negative" if muito_caros > 0 else "neutral",
            help_text="Produtos com risco direto de perder venda",
        )

    if not cobertos.empty:
        col_a, col_b = st.columns(2)
        with col_a:
            st.plotly_chart(
                charts.barras_top_gap(
                    kpis.top_gap_negativo(filtrado, receita, n=10),
                    sentido="negativo",
                ),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            st.caption(
                "Produtos onde o concorrente cobra mais que nós — oportunidade "
                "imediata de reprecificação para capturar margem."
            )
        with col_b:
            st.plotly_chart(
                charts.barras_top_gap(
                    kpis.top_gap_positivo(filtrado, receita, n=10),
                    sentido="positivo",
                ),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            st.caption(
                "Produtos onde estamos acima do mercado — risco de perder venda; "
                "valide se a proposta de valor justifica o prêmio."
            )

    comp_filtrado = (
        competidores[competidores["nome_concorrente"].isin(f_concorrentes)]
        if f_concorrentes
        else competidores
    )
    prod_filtrado = (
        produtos[produtos["categoria"].isin(f_categorias)]
        if f_categorias
        else produtos
    )
    if f_marcas:
        prod_filtrado = prod_filtrado[prod_filtrado["marca"].isin(f_marcas)]
    comp_filtrado = comp_filtrado[comp_filtrado["id_produto"].isin(prod_filtrado["id_produto"])]
    gap_competidor = kpis.gap_por_concorrente(prod_filtrado, comp_filtrado)

    st.plotly_chart(
        charts.bar_gap_por_concorrente(gap_competidor),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.caption(
        "Aplique filtros acima para isolar o gap em um recorte específico de "
        "categoria/marca contra um subconjunto de concorrentes."
    )

    serie = kpis.serie_preco_unitario(
        vendas[vendas["id_produto"].isin(filtrado["id_produto"])]
        if not filtrado.empty
        else vendas
    )
    st.plotly_chart(
        charts.linha_preco_unitario(serie),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.caption(
        "Preço unitário médio ponderado por quantidade — mostra o desconto efetivo "
        "praticado em vendas (independente do preço de tabela em `produtos`)."
    )

    st.markdown(
        f"<div style='font-size:14px;font-weight:600;color:{theme.PRIMARY};"
        "margin:24px 0 4px 0;'>Tabela completa do recorte</div>",
        unsafe_allow_html=True,
    )
    tabela = filtrado[
        [
            "nome_produto", "categoria", "marca", "preco_atual",
            "concorrente_min", "concorrente_mediana", "concorrente_max",
            "n_concorrentes", "gap_abs", "gap_pct",
            "receita_periodo", "qtd_vendida",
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
            "n_concorrentes": "Nº concorrentes",
            "gap_abs": "Gap R$",
            "gap_pct": "Gap %",
            "receita_periodo": "Receita no período",
            "qtd_vendida": "Qtd vendida",
        }
    ).sort_values("Gap %", ascending=False)

    st.dataframe(
        tabela,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Nosso preço": st.column_config.NumberColumn(format="R$ %.2f"),
            "Concorrente min": st.column_config.NumberColumn(format="R$ %.2f"),
            "Mediana concorrentes": st.column_config.NumberColumn(format="R$ %.2f"),
            "Concorrente max": st.column_config.NumberColumn(format="R$ %.2f"),
            "Gap R$": st.column_config.NumberColumn(format="R$ %+.2f"),
            "Gap %": st.column_config.NumberColumn(format="%+.1f%%"),
            "Receita no período": st.column_config.NumberColumn(format="R$ %.2f"),
            "Qtd vendida": st.column_config.NumberColumn(format="%d"),
            "Nº concorrentes": st.column_config.NumberColumn(format="%d"),
        },
    )

    csv = tabela.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Baixar recorte (CSV)",
        data=csv,
        file_name="pricing_drilldown.csv",
        mime="text/csv",
    )


def main() -> None:
    data = _load_cached()
    _resumo_executivo(data)
    _drilldown(data)


if __name__ == "__main__":
    main()
