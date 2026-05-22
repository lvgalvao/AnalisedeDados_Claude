"""Testes da seção Vendas & Receita.

Cobre `dashboard.sections.sales.kpis` (funções puras). Não importa
`dashboard.sections.sales.__init__` nem `charts` para evitar dependência
de Streamlit/Plotly no ambiente de teste — a camada de render é validada
manualmente em ambiente com requirements completos.

Valida:
  - KPIs principais (receita_total, ticket_medio, itens_vendidos)
  - crescimento_wow: caso normal, semana única, base zero, dataset vazio
  - mix_por_canal: dominância, empate, receita zero
  - top_produtos: ordenação, ticket_medio, join com produtos
  - serie_receita_diaria: preenchimento de dias sem venda, MM7d
  - pico_diario: identificação do máximo
  - receita_por_canal_semanal: agrupamento por semana ISO
  - heatmap_hora_dia: grid completo 7×24
  - janela_pico: célula de maior receita
"""
from __future__ import annotations

import pandas as pd
import pytest

from dashboard.sections.sales import kpis


# ---------------------------------------------------------------------------
# Builders de DataFrames sintéticos
# ---------------------------------------------------------------------------

def _mk_vendas(rows: list[dict]) -> pd.DataFrame:
    """Helper: cria df de vendas garantindo tipos coerentes com connection.load_all()."""
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["data_venda"] = pd.to_datetime(df["data_venda"])
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"])
    df["quantidade"] = pd.to_numeric(df["quantidade"]).astype(int)
    df["receita"] = df["preco_unitario"] * df["quantidade"]
    return df


def _mk_produtos(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if not df.empty:
        df["preco_atual"] = pd.to_numeric(df.get("preco_atual", 0))
    return df


@pytest.fixture
def vendas_basico() -> pd.DataFrame:
    """3 vendas, 2 produtos, 2 canais, mesma semana."""
    return _mk_vendas(
        [
            {
                "id_venda": "V1",
                "data_venda": "2026-01-05T10:00:00",  # segunda
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 2,
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "V2",
                "data_venda": "2026-01-06T14:30:00",  # terça
                "id_cliente": "C2",
                "id_produto": "P2",
                "canal_venda": "loja_fisica",
                "quantidade": 1,
                "preco_unitario": 250.0,
            },
            {
                "id_venda": "V3",
                "data_venda": "2026-01-07T09:00:00",  # quarta
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 3,
                "preco_unitario": 100.0,
            },
        ]
    )


@pytest.fixture
def produtos_basico() -> pd.DataFrame:
    return _mk_produtos(
        [
            {"id_produto": "P1", "nome_produto": "Camisa", "categoria": "vestuario", "preco_atual": 100.0},
            {"id_produto": "P2", "nome_produto": "Tenis", "categoria": "calcado", "preco_atual": 250.0},
        ]
    )


@pytest.fixture
def vendas_duas_semanas() -> pd.DataFrame:
    """Vendas em duas semanas ISO (W-SUN) distintas, para testar WoW."""
    return _mk_vendas(
        [
            # Semana 1: seg 29/dez/2025 → dom 04/jan/2026 — receita 200
            {
                "id_venda": "S1V1",
                "data_venda": "2025-12-30T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 2,
                "preco_unitario": 100.0,
            },
            # Semana 2: seg 05/jan → dom 11/jan — receita 300
            {
                "id_venda": "S2V1",
                "data_venda": "2026-01-06T10:00:00",
                "id_cliente": "C2",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 3,
                "preco_unitario": 100.0,
            },
        ]
    )


@pytest.fixture
def vendas_empty() -> pd.DataFrame:
    return _mk_vendas([])


# ---------------------------------------------------------------------------
# Testes — KPIs escalares
# ---------------------------------------------------------------------------

def test_receita_total_basica(vendas_basico: pd.DataFrame) -> None:
    # 2*100 + 1*250 + 3*100 = 750
    assert kpis.receita_total(vendas_basico) == pytest.approx(750.0)


def test_receita_total_vazio(vendas_empty: pd.DataFrame) -> None:
    assert kpis.receita_total(vendas_empty) == 0.0


def test_ticket_medio_basico(vendas_basico: pd.DataFrame) -> None:
    # 750 / 3 pedidos = 250.0
    assert kpis.ticket_medio(vendas_basico) == pytest.approx(250.0)


def test_ticket_medio_vazio(vendas_empty: pd.DataFrame) -> None:
    # cobre divisão por zero / dataset vazio
    assert kpis.ticket_medio(vendas_empty) == 0.0


def test_itens_vendidos_basico(vendas_basico: pd.DataFrame) -> None:
    # 2 + 1 + 3 = 6
    assert kpis.itens_vendidos(vendas_basico) == 6
    assert isinstance(kpis.itens_vendidos(vendas_basico), int)


def test_itens_vendidos_vazio(vendas_empty: pd.DataFrame) -> None:
    assert kpis.itens_vendidos(vendas_empty) == 0


# ---------------------------------------------------------------------------
# Testes — crescimento_wow
# ---------------------------------------------------------------------------

def test_crescimento_wow_caso_normal(vendas_duas_semanas: pd.DataFrame) -> None:
    out = kpis.crescimento_wow(vendas_duas_semanas)
    assert out["receita_ultima"] == pytest.approx(300.0)
    assert out["receita_anterior"] == pytest.approx(200.0)
    # (300 - 200) / 200 * 100 = 50%
    assert out["crescimento_pct"] == pytest.approx(50.0)


def test_crescimento_wow_uma_semana_so(vendas_basico: pd.DataFrame) -> None:
    """Quando só há uma semana ISO no dataset, não há comparação."""
    out = kpis.crescimento_wow(vendas_basico)
    assert out["receita_ultima"] == pytest.approx(750.0)
    assert out["receita_anterior"] is None
    assert out["crescimento_pct"] is None


def test_crescimento_wow_vazio(vendas_empty: pd.DataFrame) -> None:
    out = kpis.crescimento_wow(vendas_empty)
    assert out == {"receita_ultima": None, "receita_anterior": None, "crescimento_pct": None}


def test_crescimento_wow_base_zero() -> None:
    """Semana anterior com receita zero não pode dividir — retorna None no pct."""
    df = _mk_vendas(
        [
            {
                "id_venda": "A",
                "data_venda": "2025-12-30T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 0,  # receita = 0
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "B",
                "data_venda": "2026-01-06T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 3,
                "preco_unitario": 100.0,
            },
        ]
    )
    out = kpis.crescimento_wow(df)
    assert out["receita_anterior"] == 0.0
    assert out["receita_ultima"] == pytest.approx(300.0)
    assert out["crescimento_pct"] is None


# ---------------------------------------------------------------------------
# Testes — mix_por_canal
# ---------------------------------------------------------------------------

def test_mix_por_canal_basico(vendas_basico: pd.DataFrame) -> None:
    out = kpis.mix_por_canal(vendas_basico)
    # ecommerce: 200 + 300 = 500 (66.67%); loja_fisica: 250 (33.33%)
    assert out["ecommerce_pct"] == pytest.approx(500 / 750 * 100)
    assert out["loja_fisica_pct"] == pytest.approx(250 / 750 * 100)
    assert out["canal_dominante"] == "ecommerce"


def test_mix_por_canal_vazio(vendas_empty: pd.DataFrame) -> None:
    out = kpis.mix_por_canal(vendas_empty)
    assert out == {"ecommerce_pct": None, "loja_fisica_pct": None, "canal_dominante": None}


def test_mix_por_canal_empate() -> None:
    df = _mk_vendas(
        [
            {
                "id_venda": "V1",
                "data_venda": "2026-01-05T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 1,
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "V2",
                "data_venda": "2026-01-05T11:00:00",
                "id_cliente": "C2",
                "id_produto": "P1",
                "canal_venda": "loja_fisica",
                "quantidade": 1,
                "preco_unitario": 100.0,
            },
        ]
    )
    out = kpis.mix_por_canal(df)
    assert out["ecommerce_pct"] == pytest.approx(50.0)
    assert out["loja_fisica_pct"] == pytest.approx(50.0)
    assert out["canal_dominante"] is None


def test_mix_por_canal_receita_zero() -> None:
    """Quando todas as vendas têm quantidade 0, receita total = 0."""
    df = _mk_vendas(
        [
            {
                "id_venda": "V1",
                "data_venda": "2026-01-05T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 0,
                "preco_unitario": 100.0,
            }
        ]
    )
    out = kpis.mix_por_canal(df)
    assert out == {"ecommerce_pct": None, "loja_fisica_pct": None, "canal_dominante": None}


# ---------------------------------------------------------------------------
# Testes — top_produtos
# ---------------------------------------------------------------------------

def test_top_produtos_basico(vendas_basico: pd.DataFrame, produtos_basico: pd.DataFrame) -> None:
    out = kpis.top_produtos(vendas_basico, produtos_basico, n=10)
    assert len(out) == 2
    # P1 lidera com 500, P2 com 250
    assert out.iloc[0]["id_produto"] == "P1"
    assert out.iloc[0]["receita"] == pytest.approx(500.0)
    assert out.iloc[0]["quantidade"] == 5
    assert out.iloc[0]["pedidos"] == 2  # V1 + V3
    assert out.iloc[0]["ticket_medio"] == pytest.approx(250.0)
    assert out.iloc[0]["nome_produto"] == "Camisa"
    assert out.iloc[0]["categoria"] == "vestuario"

    assert out.iloc[1]["id_produto"] == "P2"
    assert out.iloc[1]["receita"] == pytest.approx(250.0)


def test_top_produtos_n_limit(vendas_basico: pd.DataFrame, produtos_basico: pd.DataFrame) -> None:
    out = kpis.top_produtos(vendas_basico, produtos_basico, n=1)
    assert len(out) == 1
    assert out.iloc[0]["id_produto"] == "P1"


def test_top_produtos_vazio(produtos_basico: pd.DataFrame, vendas_empty: pd.DataFrame) -> None:
    out = kpis.top_produtos(vendas_empty, produtos_basico)
    assert out.empty
    assert list(out.columns) == [
        "id_produto", "nome_produto", "categoria",
        "receita", "quantidade", "pedidos", "ticket_medio",
    ]


def test_top_produtos_sem_join_quando_produtos_vazio(vendas_basico: pd.DataFrame) -> None:
    """Se a tabela produtos vier sem colunas, KPI não quebra; só perde nome/categoria."""
    out = kpis.top_produtos(vendas_basico, pd.DataFrame(), n=10)
    assert "id_produto" in out.columns
    assert "receita" in out.columns
    # 'nome_produto' não vem porque o merge não rodou
    assert "nome_produto" not in out.columns


# ---------------------------------------------------------------------------
# Testes — serie_receita_diaria & pico_diario
# ---------------------------------------------------------------------------

def test_serie_receita_diaria_preenche_dias_sem_venda() -> None:
    """Dias sem venda dentro do intervalo devem virar receita 0."""
    df = _mk_vendas(
        [
            {
                "id_venda": "V1",
                "data_venda": "2026-01-05T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 1,
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "V2",
                "data_venda": "2026-01-08T10:00:00",  # pula 06 e 07
                "id_cliente": "C2",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 2,
                "preco_unitario": 100.0,
            },
        ]
    )
    serie = kpis.serie_receita_diaria(df)
    # de 05/jan a 08/jan = 4 dias
    assert len(serie) == 4
    assert set(serie.columns) == {"data", "receita", "mm7d"}
    assert serie.iloc[0]["receita"] == pytest.approx(100.0)
    assert serie.iloc[1]["receita"] == pytest.approx(0.0)
    assert serie.iloc[2]["receita"] == pytest.approx(0.0)
    assert serie.iloc[3]["receita"] == pytest.approx(200.0)
    # MM7d com min_periods=1 nunca deve ser NaN
    assert serie["mm7d"].notna().all()


def test_serie_receita_diaria_vazio(vendas_empty: pd.DataFrame) -> None:
    out = kpis.serie_receita_diaria(vendas_empty)
    assert out.empty
    assert list(out.columns) == ["data", "receita", "mm7d"]


def test_pico_diario_identifica_maximo() -> None:
    df = _mk_vendas(
        [
            {
                "id_venda": "V1",
                "data_venda": "2026-01-05T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 1,
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "V2",
                "data_venda": "2026-01-06T10:00:00",
                "id_cliente": "C2",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 5,
                "preco_unitario": 100.0,
            },
        ]
    )
    serie = kpis.serie_receita_diaria(df)
    pico = kpis.pico_diario(serie)
    assert pico is not None
    assert pico["receita"] == pytest.approx(500.0)
    assert pico["data"] == pd.Timestamp("2026-01-06")


def test_pico_diario_vazio() -> None:
    assert kpis.pico_diario(pd.DataFrame(columns=["data", "receita", "mm7d"])) is None


# ---------------------------------------------------------------------------
# Testes — receita_por_canal_semanal
# ---------------------------------------------------------------------------

def test_receita_por_canal_semanal(vendas_duas_semanas: pd.DataFrame) -> None:
    out = kpis.receita_por_canal_semanal(vendas_duas_semanas)
    assert len(out) == 2  # 2 semanas × 1 canal (ecommerce)
    assert set(out.columns) == {"semana", "canal_venda", "receita"}
    receitas = out.sort_values("semana")["receita"].tolist()
    assert receitas == pytest.approx([200.0, 300.0])


def test_receita_por_canal_semanal_vazio(vendas_empty: pd.DataFrame) -> None:
    out = kpis.receita_por_canal_semanal(vendas_empty)
    assert out.empty
    assert list(out.columns) == ["semana", "canal_venda", "receita"]


# ---------------------------------------------------------------------------
# Testes — heatmap_hora_dia & janela_pico
# ---------------------------------------------------------------------------

def test_heatmap_grid_completo(vendas_basico: pd.DataFrame) -> None:
    """Heatmap deve sempre devolver 7×24 = 168 células, mesmo com poucas vendas."""
    out = kpis.heatmap_hora_dia(vendas_basico)
    assert len(out) == 168
    assert set(out.columns) == {"dia_semana", "hora", "receita"}
    # As células com venda devem refletir a receita correta
    seg_10h = out[(out["dia_semana"] == "Segunda") & (out["hora"] == 10)]
    assert seg_10h.iloc[0]["receita"] == pytest.approx(200.0)  # V1
    # Células sem venda devem ser 0
    seg_15h = out[(out["dia_semana"] == "Segunda") & (out["hora"] == 15)]
    assert seg_15h.iloc[0]["receita"] == 0.0


def test_heatmap_vazio(vendas_empty: pd.DataFrame) -> None:
    out = kpis.heatmap_hora_dia(vendas_empty)
    assert out.empty
    assert list(out.columns) == ["dia_semana", "hora", "receita"]


def test_janela_pico_identifica_max(vendas_basico: pd.DataFrame) -> None:
    heatmap = kpis.heatmap_hora_dia(vendas_basico)
    janela = kpis.janela_pico(heatmap)
    assert janela is not None
    # V3: quarta às 9h, receita 300 — é o maior valor
    assert janela["dia_semana"] == "Quarta"
    assert janela["hora"] == 9
    assert janela["receita"] == pytest.approx(300.0)


def test_janela_pico_heatmap_sem_receita() -> None:
    """Heatmap com receita total = 0 não deve retornar pico."""
    heatmap = pd.DataFrame(
        {"dia_semana": ["Segunda"], "hora": [10], "receita": [0.0]}
    )
    assert kpis.janela_pico(heatmap) is None


def test_janela_pico_vazio() -> None:
    assert kpis.janela_pico(pd.DataFrame(columns=["dia_semana", "hora", "receita"])) is None
