"""KPIs e agregações da seção Vendas & Receita.

Funções puras: recebem DataFrames, devolvem números ou DataFrames agregados.
Cada função declara fórmula e fonte de dados na docstring para auditoria.
"""
from __future__ import annotations

import pandas as pd

_DIAS_PT = {
    0: "Segunda",
    1: "Terça",
    2: "Quarta",
    3: "Quinta",
    4: "Sexta",
    5: "Sábado",
    6: "Domingo",
}
_ORDEM_DIAS = [_DIAS_PT[i] for i in range(7)]


def receita_total(vendas: pd.DataFrame) -> float:
    """Receita total no período.

    Fórmula: Σ(receita) = Σ(preco_unitario × quantidade).
    Fonte: tabela `vendas` (coluna `receita` já derivada em `connection.load_all`).
    """
    if vendas.empty:
        return 0.0
    return float(vendas["receita"].sum())


def ticket_medio(vendas: pd.DataFrame) -> float:
    """Ticket médio por pedido.

    Fórmula: Σ(receita) / nº de pedidos distintos (id_venda).
    Fonte: tabela `vendas`, colunas `receita` e `id_venda`.
    """
    if vendas.empty:
        return 0.0
    pedidos = vendas["id_venda"].nunique()
    if pedidos == 0:
        return 0.0
    return float(vendas["receita"].sum() / pedidos)


def itens_vendidos(vendas: pd.DataFrame) -> int:
    """Total de unidades vendidas no período.

    Fórmula: Σ(quantidade), ignorando linhas com `quantidade` NaN.
    Fonte: tabela `vendas`, coluna `quantidade` (Int64 nullable).
    """
    if vendas.empty:
        return 0
    total = vendas["quantidade"].sum(min_count=1)
    if pd.isna(total):
        return 0
    return int(total)


def crescimento_wow(vendas: pd.DataFrame) -> dict[str, float | None]:
    """Crescimento Week-over-Week da receita.

    Fórmula: (receita_semana_atual − receita_semana_anterior) / receita_semana_anterior × 100,
    considerando a última semana ISO completamente coberta no dataset e a anterior.
    Fonte: tabela `vendas`, colunas `data_venda` e `receita`.
    Retorna `crescimento_pct=None` quando não há semana de comparação.
    """
    if vendas.empty:
        return {"receita_ultima": None, "receita_anterior": None, "crescimento_pct": None}

    df = vendas[["data_venda", "receita"]].dropna()
    if df.empty:
        return {"receita_ultima": None, "receita_anterior": None, "crescimento_pct": None}
    df = df.copy()
    df["semana"] = df["data_venda"].dt.to_period("W-SUN")
    receita_por_semana = df.groupby("semana", observed=True)["receita"].sum().sort_index()
    if len(receita_por_semana) < 2:
        ultima = float(receita_por_semana.iloc[-1]) if not receita_por_semana.empty else None
        return {"receita_ultima": ultima, "receita_anterior": None, "crescimento_pct": None}

    receita_ultima = float(receita_por_semana.iloc[-1])
    receita_anterior = float(receita_por_semana.iloc[-2])
    if receita_anterior == 0:
        return {
            "receita_ultima": receita_ultima,
            "receita_anterior": receita_anterior,
            "crescimento_pct": None,
        }
    pct = (receita_ultima - receita_anterior) / receita_anterior * 100
    return {
        "receita_ultima": receita_ultima,
        "receita_anterior": receita_anterior,
        "crescimento_pct": float(pct),
    }


def mix_por_canal(vendas: pd.DataFrame) -> dict[str, float | str | None]:
    """Mix de receita entre canais (ecommerce vs loja_fisica).

    Fórmula: receita_canal / receita_total × 100 para cada canal.
    Fonte: tabela `vendas`, colunas `canal_venda` e `receita`.
    """
    if vendas.empty:
        return {"ecommerce_pct": None, "loja_fisica_pct": None, "canal_dominante": None}

    total = vendas["receita"].sum(min_count=1)
    if pd.isna(total) or total == 0:
        return {"ecommerce_pct": None, "loja_fisica_pct": None, "canal_dominante": None}

    por_canal = vendas.groupby("canal_venda", observed=True)["receita"].sum()
    ecom = float(por_canal.get("ecommerce", 0.0)) / total * 100
    loja = float(por_canal.get("loja_fisica", 0.0)) / total * 100
    dominante = "ecommerce" if ecom > loja else ("loja_fisica" if loja > ecom else None)
    return {
        "ecommerce_pct": ecom,
        "loja_fisica_pct": loja,
        "canal_dominante": dominante,
    }


def top_produtos(
    vendas: pd.DataFrame, produtos: pd.DataFrame, n: int = 10
) -> pd.DataFrame:
    """Top-N produtos por receita com quantidade, ticket médio e pedidos.

    Fórmula por produto:
      - receita = Σ(receita)
      - quantidade = Σ(quantidade)
      - pedidos = nº de id_venda distintos
      - ticket_medio = receita / pedidos
    Fonte: `vendas` (id_produto, receita, quantidade, id_venda) join `produtos`
    (id_produto, nome_produto, categoria).
    """
    if vendas.empty:
        return pd.DataFrame(
            columns=[
                "id_produto",
                "nome_produto",
                "categoria",
                "receita",
                "quantidade",
                "pedidos",
                "ticket_medio",
            ]
        )

    base = vendas.dropna(subset=["receita", "quantidade"])
    if base.empty:
        return pd.DataFrame(
            columns=[
                "id_produto",
                "nome_produto",
                "categoria",
                "receita",
                "quantidade",
                "pedidos",
                "ticket_medio",
            ]
        )
    agg = (
        base.groupby("id_produto", observed=True)
        .agg(
            receita=("receita", "sum"),
            quantidade=("quantidade", "sum"),
            pedidos=("id_venda", "nunique"),
        )
        .reset_index()
    )
    agg["quantidade"] = agg["quantidade"].astype("Int64")
    agg["ticket_medio"] = agg["receita"] / agg["pedidos"].where(agg["pedidos"] > 0)

    cols_prod = [c for c in ["id_produto", "nome_produto", "categoria"] if c in produtos.columns]
    if cols_prod:
        agg = agg.merge(produtos[cols_prod], on="id_produto", how="left")

    ordenado = agg.sort_values("receita", ascending=False).head(n)
    colunas = ["id_produto", "nome_produto", "categoria", "receita", "quantidade", "pedidos", "ticket_medio"]
    return ordenado[[c for c in colunas if c in ordenado.columns]].reset_index(drop=True)


def serie_receita_diaria(vendas: pd.DataFrame) -> pd.DataFrame:
    """Série diária de receita com média móvel de 7 dias.

    Fórmula: receita_diaria[d] = Σ(receita | data_venda.date == d);
             mm7d[d] = média de receita_diaria nos últimos 7 dias (centro à direita).
    Fonte: tabela `vendas`, colunas `data_venda` e `receita`.
    Retorna colunas: `data`, `receita`, `mm7d`.
    """
    if vendas.empty:
        return pd.DataFrame(columns=["data", "receita", "mm7d"])

    df = vendas.dropna(subset=["data_venda", "receita"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["data", "receita", "mm7d"])
    df["data"] = df["data_venda"].dt.normalize()
    serie = df.groupby("data", observed=True)["receita"].sum().sort_index()
    idx = pd.date_range(serie.index.min(), serie.index.max(), freq="D")
    serie = serie.reindex(idx, fill_value=0.0)
    mm7d = serie.rolling(window=7, min_periods=1).mean()

    return pd.DataFrame({"data": serie.index, "receita": serie.values, "mm7d": mm7d.values})


def pico_diario(serie: pd.DataFrame) -> dict | None:
    """Identifica o dia de maior receita e o valor final da MM7d.

    Fonte: saída de `serie_receita_diaria`.
    """
    if serie.empty:
        return None
    linha = serie.loc[serie["receita"].idxmax()]
    return {
        "data": linha["data"],
        "receita": float(linha["receita"]),
        "mm7d_final": float(serie.iloc[-1]["mm7d"]),
    }


def receita_por_canal_semanal(vendas: pd.DataFrame) -> pd.DataFrame:
    """Receita por canal agregada por semana ISO.

    Fórmula: Σ(receita) agrupado por (semana, canal_venda),
    onde semana = data_venda.to_period('W-SUN').
    Fonte: tabela `vendas`, colunas `data_venda`, `canal_venda`, `receita`.
    Retorna colunas: `semana` (timestamp do início da semana), `canal_venda`, `receita`.
    """
    if vendas.empty:
        return pd.DataFrame(columns=["semana", "canal_venda", "receita"])

    df = vendas.dropna(subset=["data_venda", "receita", "canal_venda"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["semana", "canal_venda", "receita"])
    df["semana"] = df["data_venda"].dt.to_period("W-SUN").dt.start_time
    return (
        df.groupby(["semana", "canal_venda"], observed=True)["receita"]
        .sum()
        .reset_index()
        .sort_values(["semana", "canal_venda"])
    )


def heatmap_hora_dia(vendas: pd.DataFrame) -> pd.DataFrame:
    """Matriz dia-da-semana × hora-do-dia de receita.

    Fórmula: Σ(receita) por (dia_semana, hora_dia).
    Fonte: tabela `vendas`, colunas `data_venda` e `receita`.
    Retorna long-format com colunas: `dia_semana` (pt-BR), `hora`, `receita`.
    Dias sem venda em uma combinação aparecem com receita 0.
    """
    if vendas.empty:
        return pd.DataFrame(columns=["dia_semana", "hora", "receita"])

    df = vendas.dropna(subset=["data_venda", "receita"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["dia_semana", "hora", "receita"])
    df["dia_semana"] = df["data_venda"].dt.dayofweek.map(_DIAS_PT)
    df["hora"] = df["data_venda"].dt.hour
    agregado = (
        df.groupby(["dia_semana", "hora"], observed=True)["receita"]
        .sum()
        .reset_index()
    )
    full = pd.MultiIndex.from_product(
        [_ORDEM_DIAS, range(24)], names=["dia_semana", "hora"]
    )
    agregado = (
        agregado.set_index(["dia_semana", "hora"])
        .reindex(full, fill_value=0.0)
        .reset_index()
    )
    agregado["dia_semana"] = pd.Categorical(
        agregado["dia_semana"], categories=_ORDEM_DIAS, ordered=True
    )
    return agregado.sort_values(["dia_semana", "hora"]).reset_index(drop=True)


def janela_pico(heatmap: pd.DataFrame) -> dict | None:
    """Célula (dia_semana, hora) de maior receita no heatmap.

    Fonte: saída de `heatmap_hora_dia`.
    """
    if heatmap.empty or heatmap["receita"].sum() == 0:
        return None
    linha = heatmap.loc[heatmap["receita"].idxmax()]
    return {
        "dia_semana": str(linha["dia_semana"]),
        "hora": int(linha["hora"]),
        "receita": float(linha["receita"]),
    }
