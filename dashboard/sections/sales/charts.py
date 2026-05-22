"""Figuras Plotly da seção Vendas & Receita.

Convenções (ver `dashboard/docs/design_system.md` §5):
- `template="simple_white"`, fonte Inter, cores via `theme`.
- Hover em português, valores monetários formatados.
- Eixo Y monetário com prefixo R$ e separador de milhar.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.utils import theme

_FONT = dict(family="Inter, Segoe UI, sans-serif", size=12, color=theme.PRIMARY)
_BG = "#FFFFFF"


def _base_layout(fig: go.Figure, *, height: int = 380, money_y: bool = True) -> go.Figure:
    fig.update_layout(
        font=_FONT,
        plot_bgcolor=_BG,
        paper_bgcolor=_BG,
        margin=dict(l=40, r=20, t=60, b=40),
        height=height,
        title_font=dict(family="Inter, Segoe UI, sans-serif", size=15, color=theme.PRIMARY),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="left", x=0),
    )
    if money_y:
        fig.update_yaxes(tickprefix="R$ ", tickformat=",.0f", gridcolor="#E5E7EB")
    fig.update_xaxes(gridcolor="#E5E7EB")
    return fig


def serie_temporal_receita(serie: pd.DataFrame) -> go.Figure:
    """Linha diária de receita + média móvel de 7 dias."""
    if serie.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sem vendas no período", showarrow=False, font=_FONT,
            x=0.5, y=0.5, xref="paper", yref="paper",
        )
        return _base_layout(fig, money_y=False)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=serie["data"],
            y=serie["receita"],
            name="Receita diária",
            marker_color=theme.INFO,
            opacity=0.45,
            hovertemplate="%{x|%d/%m/%Y}<br>Receita: R$ %{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=serie["data"],
            y=serie["mm7d"],
            name="Média móvel 7d",
            mode="lines",
            line=dict(color=theme.PRIMARY, width=2.5),
            hovertemplate="%{x|%d/%m/%Y}<br>MM7d: R$ %{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(title="Receita diária e tendência (MM7d)")
    return _base_layout(fig)


def receita_canal_semanal(receita_semanal: pd.DataFrame) -> go.Figure:
    """Barras agrupadas: receita por canal ao longo das semanas."""
    if receita_semanal.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sem vendas no período", showarrow=False, font=_FONT,
            x=0.5, y=0.5, xref="paper", yref="paper",
        )
        return _base_layout(fig, money_y=False)

    df = receita_semanal.copy()
    df["semana_label"] = df["semana"].dt.strftime("%d/%m")
    fig = px.bar(
        df,
        x="semana_label",
        y="receita",
        color="canal_venda",
        barmode="group",
        color_discrete_map=theme.CHANNEL_COLORS,
        labels={
            "semana_label": "Semana (início)",
            "receita": "Receita",
            "canal_venda": "Canal",
        },
        title="Receita por canal — visão semanal",
    )
    fig.update_traces(
        hovertemplate="Semana %{x}<br>Canal: %{fullData.name}<br>Receita: R$ %{y:,.2f}<extra></extra>"
    )
    return _base_layout(fig)


def heatmap_dia_hora(heatmap: pd.DataFrame) -> go.Figure:
    """Heatmap dia-da-semana × hora-do-dia de receita."""
    if heatmap.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sem vendas no período", showarrow=False, font=_FONT,
            x=0.5, y=0.5, xref="paper", yref="paper",
        )
        return _base_layout(fig, money_y=False)

    pivot = heatmap.pivot(index="dia_semana", columns="hora", values="receita")
    pivot = pivot.reindex(
        ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    )

    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=[f"{h:02d}h" for h in pivot.columns],
            y=pivot.index,
            colorscale=[
                [0.0, "#F9FAFB"],
                [0.5, theme.INFO],
                [1.0, theme.PRIMARY],
            ],
            colorbar=dict(title="Receita", tickprefix="R$ ", tickformat=",.0f"),
            hovertemplate="%{y} %{x}<br>Receita: R$ %{z:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Receita por dia da semana × hora",
        xaxis_title="Hora do dia",
        yaxis_title="Dia da semana",
    )
    return _base_layout(fig, money_y=False, height=420)
