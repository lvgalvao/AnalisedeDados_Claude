"""KPIs da seção Clientes & Comportamento.

Cada função retorna um número ou estrutura pronta para `kpi_card`. As fórmulas
estão na docstring e referenciam a tabela-fonte conforme o design system §1.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CustomerKPIs:
    clientes_ativos: int
    ticket_medio_cliente: float
    frequencia_media: float
    receita_top_decil_pct: float
    categoria_top_nome: str
    categoria_top_share: float
    recencia_media_dias: float
    receita_total: float
    pedidos_total: int
    data_referencia: pd.Timestamp


def _by_customer(vendas: pd.DataFrame) -> pd.DataFrame:
    """Agrega vendas por cliente: pedidos, receita, última compra."""
    return (
        vendas.groupby("id_cliente", as_index=False)
        .agg(
            pedidos=("id_venda", "nunique"),
            receita=("receita", "sum"),
            ultima_compra=("data_venda", "max"),
        )
    )


def compute(data: dict[str, pd.DataFrame]) -> CustomerKPIs:
    """Calcula o conjunto de KPIs da seção a partir de `load_all()`.

    Fórmulas (fonte: design_system.md §1):
      - clientes_ativos       = nunique(vendas.id_cliente)
      - ticket_medio_cliente  = sum(receita) / sum(pedidos_distintos)
      - frequencia_media      = sum(pedidos_distintos) / nunique(clientes_ativos)
      - receita_top_decil_pct = receita acumulada dos top 10% clientes / receita total
      - categoria_top_share   = receita da categoria #1 / receita total
      - recencia_media_dias   = mean(max(data_venda_base) - max(data_venda_cliente))
    """
    vendas: pd.DataFrame = data["vendas"]
    produtos: pd.DataFrame = data["produtos"]

    if vendas.empty:
        ref = pd.Timestamp("1970-01-01")
        return CustomerKPIs(0, 0.0, 0.0, 0.0, "—", 0.0, 0.0, 0.0, 0, ref)

    data_ref = vendas["data_venda"].max()
    receita_total = float(vendas["receita"].sum())
    pedidos_total = int(vendas["id_venda"].nunique())

    por_cliente = _by_customer(vendas)
    clientes_ativos = int(por_cliente["id_cliente"].nunique())

    ticket_medio = receita_total / pedidos_total if pedidos_total else 0.0
    frequencia = pedidos_total / clientes_ativos if clientes_ativos else 0.0

    n_top = max(1, int(round(clientes_ativos * 0.10)))
    top_receita = (
        por_cliente.sort_values("receita", ascending=False)
        .head(n_top)["receita"]
        .sum()
    )
    top_decil_pct = (top_receita / receita_total * 100) if receita_total else 0.0

    recencia = (data_ref - por_cliente["ultima_compra"]).dt.total_seconds() / 86_400
    recencia_media = float(recencia.mean()) if not recencia.empty else 0.0

    mix = (
        vendas.merge(produtos[["id_produto", "categoria"]], on="id_produto", how="left")
        .groupby("categoria", as_index=False)["receita"]
        .sum()
        .sort_values("receita", ascending=False)
    )
    if not mix.empty and receita_total:
        cat_top_nome = str(mix.iloc[0]["categoria"])
        cat_top_share = float(mix.iloc[0]["receita"] / receita_total * 100)
    else:
        cat_top_nome, cat_top_share = "—", 0.0

    return CustomerKPIs(
        clientes_ativos=clientes_ativos,
        ticket_medio_cliente=float(ticket_medio),
        frequencia_media=float(frequencia),
        receita_top_decil_pct=float(top_decil_pct),
        categoria_top_nome=cat_top_nome,
        categoria_top_share=cat_top_share,
        recencia_media_dias=recencia_media,
        receita_total=receita_total,
        pedidos_total=pedidos_total,
        data_referencia=pd.Timestamp(data_ref),
    )


def customers_by_state(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Receita e clientes ativos por estado (UF). Fonte: vendas × clientes."""
    vendas = data["vendas"]
    clientes = data["clientes"]
    if vendas.empty or clientes.empty:
        return pd.DataFrame(columns=["estado", "clientes", "receita", "pedidos"])
    base = vendas.merge(
        clientes[["id_cliente", "estado"]], on="id_cliente", how="left"
    )
    return (
        base.groupby("estado", as_index=False)
        .agg(
            clientes=("id_cliente", "nunique"),
            receita=("receita", "sum"),
            pedidos=("id_venda", "nunique"),
        )
        .sort_values("receita", ascending=False)
    )


def per_customer(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """DataFrame por cliente: pedidos, receita, ticket, recência, estado, nome."""
    vendas = data["vendas"]
    clientes = data["clientes"]
    if vendas.empty:
        return pd.DataFrame(
            columns=[
                "id_cliente", "nome_cliente", "estado",
                "pedidos", "receita", "ticket_medio",
                "ultima_compra", "recencia_dias",
            ]
        )
    data_ref = vendas["data_venda"].max()
    agg = _by_customer(vendas)
    agg["ticket_medio"] = agg["receita"] / agg["pedidos"].replace({0: pd.NA})
    agg["recencia_dias"] = (data_ref - agg["ultima_compra"]).dt.total_seconds() / 86_400
    out = agg.merge(
        clientes[["id_cliente", "nome_cliente", "estado"]],
        on="id_cliente",
        how="left",
    )
    return out.sort_values("receita", ascending=False).reset_index(drop=True)


def category_state_matrix(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Matriz % de receita por (estado, categoria) — normalizado por estado.

    Cada célula = receita(categoria | estado) / receita(estado) * 100.
    """
    vendas = data["vendas"]
    produtos = data["produtos"]
    clientes = data["clientes"]
    if vendas.empty or produtos.empty or clientes.empty:
        return pd.DataFrame()
    base = (
        vendas.merge(
            produtos[["id_produto", "categoria"]], on="id_produto", how="left"
        ).merge(
            clientes[["id_cliente", "estado"]], on="id_cliente", how="left"
        )
    )
    pivot = (
        base.groupby(["estado", "categoria"], as_index=False)["receita"].sum()
        .pivot(index="estado", columns="categoria", values="receita")
        .fillna(0.0)
    )
    totais = pivot.sum(axis=1).replace({0: pd.NA})
    return pivot.div(totais, axis=0).fillna(0.0) * 100
