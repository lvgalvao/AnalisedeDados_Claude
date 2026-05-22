"""Gráficos da seção Pricing & Margem.

Cada função recebe DataFrames já preparados (vindos de `kpis.py`) e devolve
uma `plotly.graph_objects.Figure` pronta para `st.plotly_chart`. As regras
visuais seguem o design_system.md §5 (Plotly Express, simple_white, paletas
de `theme`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.utils import theme

COMPETITOR_COLORS = {
    "Amazon": "#FF9900",
    "Mercado Livre": "#FFE600",
    "Magalu": "#0086FF",
    "Shopee": "#EE4D2D",
    "Nossa loja": theme.PRIMARY,
}


def _apply_base_layout(fig: go.Figure, *, monetary_y: bool = False) -> go.Figure:
    fig.update_layout(
        template="simple_white",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=theme.PRIMARY),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        title=dict(font=dict(size=15, color=theme.PRIMARY)),
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    if monetary_y:
        fig.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
    return fig


def scatter_proprio_vs_concorrentes(summary: pd.DataFrame, receita: pd.DataFrame) -> go.Figure:
    """Scatter: nosso preço (x) vs mediana concorrente (y), tamanho = receita período.

    Linha 45° marca paridade. Pontos acima da linha = concorrente cobra mais
    (estamos baratos); pontos abaixo = estamos caros.
    """
    base = summary.merge(receita, on="id_produto", how="left")
    base["receita_periodo"] = base["receita_periodo"].fillna(0.0)
    base["posicao"] = np.where(
        base["gap_pct"].abs() <= 2,
        "Em linha (±2%)",
        np.where(base["gap_pct"] < 0, "Abaixo da mediana", "Acima da mediana"),
    )
    color_map = {
        "Abaixo da mediana": theme.ACCENT,
        "Em linha (±2%)": theme.MUTED,
        "Acima da mediana": theme.WARN,
    }

    size_ref = base["receita_periodo"].clip(lower=0).replace(0, np.nan)
    if size_ref.notna().any():
        size_col = base["receita_periodo"].clip(lower=size_ref.min())
    else:
        size_col = pd.Series([10] * len(base), index=base.index)

    fig = px.scatter(
        base,
        x="preco_atual",
        y="concorrente_mediana",
        color="posicao",
        color_discrete_map=color_map,
        size=size_col,
        size_max=28,
        hover_name="nome_produto",
        hover_data={
            "preco_atual": ":.2f",
            "concorrente_mediana": ":.2f",
            "gap_pct": ":.1f",
            "receita_periodo": ":,.0f",
            "categoria": True,
            "posicao": False,
        },
        labels={
            "preco_atual": "Nosso preço (R$)",
            "concorrente_mediana": "Mediana concorrentes (R$)",
            "gap_pct": "Gap %",
            "receita_periodo": "Receita no período",
            "categoria": "Categoria",
            "posicao": "Posição",
        },
        title="Posicionamento competitivo — nosso preço vs mediana de concorrentes",
    )

    if not base.empty:
        ref_max = float(
            max(base["preco_atual"].max(), base["concorrente_mediana"].max())
        ) * 1.05
        fig.add_shape(
            type="line",
            x0=0, y0=0, x1=ref_max, y1=ref_max,
            line=dict(color=theme.MUTED, width=1, dash="dash"),
        )
        fig.add_annotation(
            x=ref_max, y=ref_max,
            text="Paridade (45°)",
            showarrow=False,
            font=dict(size=11, color=theme.MUTED),
            xanchor="right", yanchor="bottom",
        )

    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f")
    fig.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
    return _apply_base_layout(fig)


def box_gap_por_categoria(summary: pd.DataFrame) -> go.Figure:
    """Boxplot do gap percentual (preço próprio vs mediana concorrentes) por categoria."""
    if summary.empty:
        return _apply_base_layout(go.Figure())
    base = summary.dropna(subset=["gap_pct"]).copy()
    ordem = (
        base.groupby("categoria")["gap_pct"].median().sort_values().index.tolist()
    )
    fig = px.box(
        base,
        x="categoria",
        y="gap_pct",
        category_orders={"categoria": ordem},
        color_discrete_sequence=[theme.INFO],
        points="suspectedoutliers",
        labels={"categoria": "Categoria", "gap_pct": "Gap % vs mediana concorrente"},
        title="Distribuição do gap percentual por categoria",
    )
    fig.add_hline(y=0, line_color=theme.MUTED, line_dash="dash")
    fig.update_yaxes(ticksuffix="%", zeroline=False)
    fig.update_xaxes(tickangle=-30)
    fig.update_traces(marker_color=theme.INFO, line_color=theme.INFO)
    return _apply_base_layout(fig)


def bar_gap_por_concorrente(gap_competidor: pd.DataFrame) -> go.Figure:
    """Barras: gap médio (%) do nosso preço vs cada concorrente — Amazon, Magalu, ML, Shopee."""
    if gap_competidor.empty:
        return _apply_base_layout(go.Figure())
    df = gap_competidor.copy().sort_values("gap_pct_medio")
    cores = [COMPETITOR_COLORS.get(c, theme.MUTED) for c in df["nome_concorrente"]]
    fig = go.Figure()
    fig.add_bar(
        x=df["nome_concorrente"],
        y=df["gap_pct_medio"],
        marker_color=cores,
        marker_line_color=theme.PRIMARY,
        marker_line_width=1,
        text=[f"{v:+.1f}%" for v in df["gap_pct_medio"]],
        textposition="outside",
        customdata=np.stack([df["gap_abs_medio"], df["n"]], axis=-1),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Gap médio: %{y:+.2f}%<br>"
            "Gap absoluto: R$ %{customdata[0]:+,.2f}<br>"
            "Leituras: %{customdata[1]}<extra></extra>"
        ),
    )
    fig.add_hline(y=0, line_color=theme.MUTED, line_dash="dash")
    fig.update_layout(
        title="Gap médio do nosso preço vs cada concorrente",
        yaxis_title="Gap médio (%)",
        xaxis_title=None,
        showlegend=False,
    )
    fig.update_yaxes(ticksuffix="%")
    return _apply_base_layout(fig)


def linha_preco_unitario(serie: pd.DataFrame) -> go.Figure:
    """Linha: preço unitário médio ponderado por dia ao longo do período de vendas."""
    if serie.empty:
        return _apply_base_layout(go.Figure())
    fig = px.line(
        serie,
        x="data",
        y="preco_medio",
        labels={"data": "Data", "preco_medio": "Preço unitário médio (R$)"},
        title="Preço unitário médio praticado ao longo do período",
    )
    fig.update_traces(line=dict(color=theme.INFO, width=2))
    fig.update_yaxes(tickprefix="R$ ", tickformat=",.2f")
    return _apply_base_layout(fig)


def barras_top_gap(df_top: pd.DataFrame, *, sentido: str) -> go.Figure:
    """Barras horizontais com Top N de gap (negativo ou positivo)."""
    if df_top.empty:
        return _apply_base_layout(go.Figure())
    df = df_top.copy().iloc[::-1]
    cor = theme.ACCENT if sentido == "negativo" else theme.DANGER
    titulo = (
        "Top 10 — maior gap negativo (estamos baratos: margem na mesa)"
        if sentido == "negativo"
        else "Top 10 — maior gap positivo (estamos caros: risco de perder venda)"
    )
    fig = go.Figure()
    fig.add_bar(
        x=df["gap_pct"],
        y=df["nome_produto"],
        orientation="h",
        marker_color=cor,
        text=[f"{v:+.1f}%" for v in df["gap_pct"]],
        textposition="outside",
        customdata=np.stack(
            [df["preco_atual"], df["concorrente_mediana"], df["receita_periodo"]],
            axis=-1,
        ),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Gap: %{x:+.1f}%<br>"
            "Nosso preço: R$ %{customdata[0]:,.2f}<br>"
            "Mediana concorrentes: R$ %{customdata[1]:,.2f}<br>"
            "Receita no período: R$ %{customdata[2]:,.2f}<extra></extra>"
        ),
    )
    fig.add_vline(x=0, line_color=theme.MUTED, line_dash="dash")
    fig.update_layout(
        title=titulo,
        xaxis_title="Gap % vs mediana concorrente",
        yaxis_title=None,
        showlegend=False,
        height=420,
    )
    fig.update_xaxes(ticksuffix="%")
    return _apply_base_layout(fig)
