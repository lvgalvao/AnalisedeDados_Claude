"""Gráficos da seção Clientes & Comportamento.

Padrão visual: Plotly Express, template `simple_white`, paleta `theme.*` —
ver design_system.md §2, §5.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.utils import theme

_FONT = dict(family="Inter, Segoe UI, sans-serif", size=12, color=theme.PRIMARY)
_LAYOUT = dict(
    font=_FONT,
    plot_bgcolor="#FFFFFF",
    paper_bgcolor="#FFFFFF",
    margin=dict(l=10, r=10, t=56, b=10),
    title=dict(
        font=dict(family="Inter, Segoe UI, sans-serif", size=16, color=theme.PRIMARY),
        x=0.0,
        xanchor="left",
    ),
)


def revenue_by_state(by_state: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Barras horizontais: receita por estado (top N)."""
    df = by_state.head(top_n).sort_values("receita", ascending=True)
    fig = px.bar(
        df,
        x="receita",
        y="estado",
        orientation="h",
        title=f"Receita por estado — top {min(top_n, len(by_state))}",
        labels={"receita": "Receita", "estado": "UF"},
        color_discrete_sequence=[theme.INFO],
        hover_data={"clientes": True, "pedidos": True, "receita": ":,.2f"},
        template="simple_white",
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Receita: R$ %{x:,.2f}<br>"
            "Clientes: %{customdata[0]}<br>"
            "Pedidos: %{customdata[1]}<extra></extra>"
        )
    )
    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f", gridcolor="#E5E7EB")
    fig.update_yaxes(showgrid=False)
    fig.update_layout(**_LAYOUT, showlegend=False, height=420)
    return fig


def orders_per_customer_hist(per_cust: pd.DataFrame) -> go.Figure:
    """Histograma de pedidos por cliente, com banda destacando outliers high-value.

    Outlier = cliente cuja receita está acima do P90 — destacado em ACCENT
    sobre o histograma cinza claro.
    """
    df = per_cust.copy()
    if df.empty:
        return go.Figure()
    p90 = df["receita"].quantile(0.90)
    df["faixa"] = np.where(df["receita"] >= p90, "Top 10% por receita", "Demais")

    fig = px.histogram(
        df,
        x="pedidos",
        color="faixa",
        nbins=min(20, max(5, int(df["pedidos"].max()))),
        title="Distribuição de pedidos por cliente",
        labels={"pedidos": "Pedidos no período", "faixa": ""},
        color_discrete_map={
            "Top 10% por receita": theme.ACCENT,
            "Demais": theme.MUTED,
        },
        category_orders={"faixa": ["Demais", "Top 10% por receita"]},
        template="simple_white",
        barmode="stack",
    )
    fig.update_traces(marker_line_width=0)
    fig.update_xaxes(gridcolor="#E5E7EB", title_font=dict(size=12))
    fig.update_yaxes(title="Clientes", gridcolor="#E5E7EB")
    fig.update_layout(
        **_LAYOUT,
        bargap=0.08,
        height=380,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            title_text="",
        ),
    )
    return fig


def category_state_heatmap(matrix: pd.DataFrame) -> go.Figure:
    """Heatmap categoria × estado (% da receita do estado por categoria)."""
    if matrix.empty:
        return go.Figure()
    ordered_states = matrix.sum(axis=1).sort_values(ascending=False).index
    ordered_cats = sorted(matrix.columns)
    m = matrix.loc[ordered_states, ordered_cats]

    fig = px.imshow(
        m.values,
        x=list(m.columns),
        y=list(m.index),
        color_continuous_scale=[
            [0.0, "#F9FAFB"],
            [0.25, "#BFDBFE"],
            [0.6, theme.INFO],
            [1.0, theme.PRIMARY],
        ],
        aspect="auto",
        labels=dict(x="Categoria", y="Estado", color="% da receita"),
        title="Mix de categoria por estado (% da receita do estado)",
    )
    fig.update_traces(
        hovertemplate=(
            "Estado: <b>%{y}</b><br>"
            "Categoria: %{x}<br>"
            "Participação: %{z:.1f}%<extra></extra>"
        )
    )
    fig.update_xaxes(side="bottom", tickangle=-30)
    fig.update_layout(
        **_LAYOUT,
        height=520,
        coloraxis_colorbar=dict(ticksuffix="%", thickness=12, len=0.8),
    )
    return fig


def lorenz_curve(per_cust: pd.DataFrame) -> go.Figure:
    """Curva de Lorenz simplificada — % receita acumulada por % de clientes.

    Eixo X: clientes ordenados por receita (decrescente), cumulativo em %.
    Eixo Y: receita acumulada em %.
    A diagonal cinza é a referência de distribuição perfeitamente uniforme.
    """
    if per_cust.empty:
        return go.Figure()
    receita = per_cust["receita"].sort_values(ascending=False).to_numpy()
    n = len(receita)
    total = receita.sum() or 1.0
    x = np.concatenate([[0.0], (np.arange(1, n + 1) / n) * 100])
    y = np.concatenate([[0.0], np.cumsum(receita) / total * 100])

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[0, 100],
            y=[0, 100],
            mode="lines",
            name="Distribuição uniforme",
            line=dict(color=theme.MUTED, dash="dash", width=1.5),
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="Receita acumulada",
            line=dict(color=theme.ACCENT, width=3),
            fill="tozeroy",
            fillcolor="rgba(16,185,129,0.10)",
            hovertemplate=(
                "Top %{x:.0f}% dos clientes<br>"
                "concentra %{y:.1f}% da receita<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(
        title="% de clientes (ordenados por receita)",
        ticksuffix="%",
        gridcolor="#E5E7EB",
        range=[0, 100],
    )
    fig.update_yaxes(
        title="% de receita acumulada",
        ticksuffix="%",
        gridcolor="#E5E7EB",
        range=[0, 100],
    )
    fig.update_layout(
        **{**_LAYOUT, "title": {**_LAYOUT["title"], "text": "Concentração de receita (curva de Lorenz)"}},
        height=380,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )
    return fig
