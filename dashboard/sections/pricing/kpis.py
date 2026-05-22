"""KPIs da seção Pricing & Margem.

Cada função retorna um número (ou dicionário simples) — a renderização em
`kpi_card` fica em `__init__.py`. Toda função carrega na docstring a FÓRMULA
exata e a FONTE (tabelas/colunas) usada, conforme exige o contrato da Task #3.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def build_competitor_summary(
    produtos: pd.DataFrame,
    competidores: pd.DataFrame,
) -> pd.DataFrame:
    """Tabela base de comparação produto × concorrentes.

    Fórmula:
        Para cada `id_produto`, calcula min/median/max do `preco_concorrente`
        sobre as leituras de `preco_competidores` (snapshot 11/01/2026).
        Junta com `produtos.preco_atual` e deriva:
            gap_abs = preco_atual - preco_concorrente_mediana
            gap_pct = gap_abs / preco_concorrente_mediana * 100

    Fonte:
        - produtos.id_produto, produtos.preco_atual, produtos.categoria,
          produtos.marca, produtos.nome_produto
        - preco_competidores.id_produto, preco_competidores.preco_concorrente
    """
    if competidores.empty or produtos.empty:
        return pd.DataFrame(
            columns=[
                "id_produto", "nome_produto", "categoria", "marca",
                "preco_atual", "concorrente_min", "concorrente_mediana",
                "concorrente_max", "n_concorrentes", "gap_abs", "gap_pct",
            ]
        )

    agg = (
        competidores.groupby("id_produto")["preco_concorrente"]
        .agg(
            concorrente_min="min",
            concorrente_mediana="median",
            concorrente_max="max",
            n_concorrentes="count",
        )
        .reset_index()
    )

    base = produtos[
        ["id_produto", "nome_produto", "categoria", "marca", "preco_atual"]
    ].merge(agg, on="id_produto", how="inner")

    base["gap_abs"] = base["preco_atual"] - base["concorrente_mediana"]
    base["gap_pct"] = np.where(
        base["concorrente_mediana"] > 0,
        base["gap_abs"] / base["concorrente_mediana"] * 100.0,
        np.nan,
    )
    return base


def receita_por_produto(vendas: pd.DataFrame) -> pd.DataFrame:
    """Receita acumulada por produto no período coberto pelas vendas.

    Fórmula:
        receita_produto = Σ (preco_unitario * quantidade) agrupado por id_produto.

    Fonte:
        - vendas.id_produto, vendas.preco_unitario, vendas.quantidade
          (a coluna `receita` já vem materializada em `connection.load_all`).
    """
    if vendas.empty:
        return pd.DataFrame(columns=["id_produto", "receita_periodo", "qtd_vendida"])
    return (
        vendas.groupby("id_produto")
        .agg(
            receita_periodo=("receita", "sum"),
            qtd_vendida=("quantidade", "sum"),
        )
        .reset_index()
    )


def kpi_preco_medio_proprio(produtos: pd.DataFrame) -> float:
    """Preço médio próprio (R$) — média simples de `produtos.preco_atual`.

    Fórmula:
        mean(produtos.preco_atual) sobre todos os SKUs ativos no catálogo.

    Fonte:
        - produtos.preco_atual
    """
    if produtos.empty:
        return 0.0
    return float(produtos["preco_atual"].mean())


def kpi_preco_medio_concorrentes(competidores: pd.DataFrame) -> float:
    """Preço médio dos concorrentes (R$) — média simples por leitura.

    Fórmula:
        mean(preco_competidores.preco_concorrente) — equivale ao preço médio
        por leitura no snapshot 11/01/2026 (4 concorrentes × 215 SKUs).

    Fonte:
        - preco_competidores.preco_concorrente
    """
    if competidores.empty:
        return 0.0
    return float(competidores["preco_concorrente"].mean())


def kpi_pct_acima_mediana(summary: pd.DataFrame) -> float:
    """% de SKUs com preço próprio > mediana dos concorrentes.

    Fórmula:
        100 * count(gap_abs > 0) / count(SKUs com cobertura competitiva)

    Fonte:
        - tabela derivada `build_competitor_summary` (produtos × competidores)
    """
    if summary.empty:
        return 0.0
    cobertos = summary.dropna(subset=["gap_abs"])
    if cobertos.empty:
        return 0.0
    return float((cobertos["gap_abs"] > 0).mean() * 100.0)


def kpi_pct_abaixo_mediana(summary: pd.DataFrame) -> float:
    """% de SKUs com preço próprio < mediana dos concorrentes (oportunidade de margem).

    Fórmula:
        100 * count(gap_abs < 0) / count(SKUs com cobertura competitiva)

    Fonte:
        - tabela derivada `build_competitor_summary`
    """
    if summary.empty:
        return 0.0
    cobertos = summary.dropna(subset=["gap_abs"])
    if cobertos.empty:
        return 0.0
    return float((cobertos["gap_abs"] < 0).mean() * 100.0)


def kpi_gap_medio(summary: pd.DataFrame) -> dict[str, float]:
    """Gap médio do preço próprio vs mediana dos concorrentes (R$ e %).

    Fórmula:
        gap_abs_medio = mean(preco_atual - mediana_concorrente)
        gap_pct_medio = mean(gap_pct)  # média do gap percentual por SKU

    Fonte:
        - tabela derivada `build_competitor_summary`
    """
    if summary.empty:
        return {"abs": 0.0, "pct": 0.0}
    return {
        "abs": float(summary["gap_abs"].mean()),
        "pct": float(summary["gap_pct"].mean()),
    }


def kpi_variacao_preco_unitario(vendas: pd.DataFrame) -> dict[str, float]:
    """Variação do preço unitário praticado em vendas ao longo do período.

    Fórmula:
        Compara a média ponderada (por quantidade) do `preco_unitario` na
        primeira metade do período vs a segunda metade:
            preco_medio_inicio = Σ(preco*qtd) / Σ(qtd)  para data_venda <= mediana
            preco_medio_fim    = Σ(preco*qtd) / Σ(qtd)  para data_venda  > mediana
            variacao_pct       = (preco_medio_fim - preco_medio_inicio)
                                 / preco_medio_inicio * 100
        Mostra o desconto efetivo praticado (negativo) ou aumento (positivo).

    Fonte:
        - vendas.data_venda, vendas.preco_unitario, vendas.quantidade
    """
    if vendas.empty:
        return {"inicio": 0.0, "fim": 0.0, "variacao_pct": 0.0}
    dv = vendas.sort_values("data_venda")
    corte = dv["data_venda"].median()
    inicio = dv[dv["data_venda"] <= corte]
    fim = dv[dv["data_venda"] > corte]

    def _wmean(df: pd.DataFrame) -> float:
        if df.empty or df["quantidade"].sum() == 0:
            return 0.0
        return float((df["preco_unitario"] * df["quantidade"]).sum() / df["quantidade"].sum())

    p_ini = _wmean(inicio)
    p_fim = _wmean(fim)
    var = ((p_fim - p_ini) / p_ini * 100.0) if p_ini > 0 else 0.0
    return {"inicio": p_ini, "fim": p_fim, "variacao_pct": var}


def top_gap_negativo(
    summary: pd.DataFrame,
    receita: pd.DataFrame,
    n: int = 10,
) -> pd.DataFrame:
    """Top N SKUs com maior gap NEGATIVO — estamos baratos demais (margem na mesa).

    Fórmula:
        ordenar `build_competitor_summary` por gap_pct ascendente (mais negativo
        primeiro), entre SKUs com cobertura competitiva, e pegar os N primeiros.
        Enriquece com `receita_periodo` para priorizar SKUs de impacto.

    Fonte:
        - tabela derivada `build_competitor_summary`
        - tabela derivada `receita_por_produto`
    """
    if summary.empty:
        return summary
    base = summary.merge(receita, on="id_produto", how="left")
    base["receita_periodo"] = base["receita_periodo"].fillna(0.0)
    base["qtd_vendida"] = base["qtd_vendida"].fillna(0).astype(int)
    return base.sort_values("gap_pct", ascending=True).head(n)


def top_gap_positivo(
    summary: pd.DataFrame,
    receita: pd.DataFrame,
    n: int = 10,
) -> pd.DataFrame:
    """Top N SKUs com maior gap POSITIVO — estamos caros (risco de perder venda).

    Fórmula:
        ordenar `build_competitor_summary` por gap_pct descendente (mais positivo
        primeiro), entre SKUs com cobertura competitiva, e pegar os N primeiros.
        Enriquece com `receita_periodo` para dimensionar a exposição.

    Fonte:
        - tabela derivada `build_competitor_summary`
        - tabela derivada `receita_por_produto`
    """
    if summary.empty:
        return summary
    base = summary.merge(receita, on="id_produto", how="left")
    base["receita_periodo"] = base["receita_periodo"].fillna(0.0)
    base["qtd_vendida"] = base["qtd_vendida"].fillna(0).astype(int)
    return base.sort_values("gap_pct", ascending=False).head(n)


def gap_por_concorrente(
    produtos: pd.DataFrame,
    competidores: pd.DataFrame,
) -> pd.DataFrame:
    """Gap médio (R$ e %) do nosso preço vs cada concorrente.

    Fórmula:
        Para cada `nome_concorrente`, faz join com `produtos.preco_atual` e
        calcula:
            gap_abs = preco_atual - preco_concorrente
            gap_pct = gap_abs / preco_concorrente * 100
        Depois agrega por concorrente: mean(gap_abs), mean(gap_pct), n leituras.

    Fonte:
        - produtos.preco_atual
        - preco_competidores.nome_concorrente, preco_competidores.preco_concorrente
    """
    if produtos.empty or competidores.empty:
        return pd.DataFrame(
            columns=["nome_concorrente", "gap_abs_medio", "gap_pct_medio", "n"]
        )
    df = competidores.merge(
        produtos[["id_produto", "preco_atual"]], on="id_produto", how="inner"
    )
    df["gap_abs"] = df["preco_atual"] - df["preco_concorrente"]
    df["gap_pct"] = np.where(
        df["preco_concorrente"] > 0,
        df["gap_abs"] / df["preco_concorrente"] * 100.0,
        np.nan,
    )
    return (
        df.groupby("nome_concorrente")
        .agg(
            gap_abs_medio=("gap_abs", "mean"),
            gap_pct_medio=("gap_pct", "mean"),
            n=("gap_abs", "size"),
        )
        .reset_index()
        .sort_values("gap_pct_medio")
    )


def serie_preco_unitario(vendas: pd.DataFrame, freq: str = "D") -> pd.DataFrame:
    """Série temporal do preço unitário médio praticado (ponderado por quantidade).

    Fórmula:
        Por bucket `freq` da `data_venda`:
            preco_medio_dia = Σ(preco_unitario * quantidade) / Σ(quantidade)
        Default diário; pode ser agregado para semana/mês.

    Fonte:
        - vendas.data_venda, vendas.preco_unitario, vendas.quantidade
    """
    if vendas.empty:
        return pd.DataFrame(columns=["data", "preco_medio", "qtd"])
    v = vendas.copy()
    v["data"] = v["data_venda"].dt.tz_localize(None).dt.to_period(freq).dt.to_timestamp()
    grouped = v.groupby("data").apply(
        lambda g: pd.Series(
            {
                "preco_medio": (g["preco_unitario"] * g["quantidade"]).sum()
                / g["quantidade"].sum()
                if g["quantidade"].sum() > 0
                else 0.0,
                "qtd": int(g["quantidade"].sum()),
            }
        )
    )
    return grouped.reset_index()
