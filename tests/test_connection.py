"""Testes para dashboard/data/connection.py.

Usa um cliente Supabase mockado — não toca rede nem banco real.
Valida:
  - load_all() retorna dict com as 4 chaves esperadas
  - tipos coerciados corretamente (datetime, numeric, int)
  - coluna derivada `receita = preco_unitario * quantidade`
  - paginação: _fetch_all concatena múltiplos batches
  - tabelas vazias não quebram o pipeline
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
import pytest

from dashboard.data import connection


# ---------------------------------------------------------------------------
# Fakes do cliente Supabase (encadeamento .table().select().range().execute())
# ---------------------------------------------------------------------------

class _FakeResponse:
    def __init__(self, data: list[dict]) -> None:
        self.data = data


class _FakeQuery:
    def __init__(self, rows: list[dict]) -> None:
        self._rows = rows

    def select(self, *_args: Any, **_kwargs: Any) -> "_FakeQuery":
        return self

    def range(self, start: int, end: int) -> "_FakeQuery":
        self._slice = (start, end)
        return self

    def execute(self) -> _FakeResponse:
        start, end = getattr(self, "_slice", (0, len(self._rows) - 1))
        return _FakeResponse(self._rows[start : end + 1])


class _FakeClient:
    def __init__(self, tables: dict[str, list[dict]]) -> None:
        self._tables = tables

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self._tables.get(name, []))


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_data() -> dict[str, list[dict]]:
    return {
        "vendas": [
            {
                "id_venda": "V1",
                "data_venda": "2025-01-15T10:00:00",
                "id_cliente": "C1",
                "id_produto": "P1",
                "canal_venda": "ecommerce",
                "quantidade": 2,
                "preco_unitario": 100.0,
            },
            {
                "id_venda": "V2",
                "data_venda": "2025-02-20T14:30:00",
                "id_cliente": "C2",
                "id_produto": "P2",
                "canal_venda": "loja_fisica",
                "quantidade": 1,
                "preco_unitario": 250.5,
            },
        ],
        "produtos": [
            {
                "id_produto": "P1",
                "nome_produto": "Camisa",
                "categoria": "vestuario",
                "marca": "X",
                "preco_atual": 100.0,
                "data_criacao": "2024-12-01T00:00:00",
            },
            {
                "id_produto": "P2",
                "nome_produto": "Tenis",
                "categoria": "calcado",
                "marca": "Y",
                "preco_atual": 250.5,
                "data_criacao": "2024-11-10T00:00:00",
            },
        ],
        "clientes": [
            {
                "id_cliente": "C1",
                "nome_cliente": "Ana",
                "estado": "SP",
                "pais": "BR",
                "data_cadastro": "2024-01-10T00:00:00",
            },
            {
                "id_cliente": "C2",
                "nome_cliente": "Bruno",
                "estado": "RJ",
                "pais": "BR",
                "data_cadastro": "2024-03-15T00:00:00",
            },
        ],
        "preco_competidores": [
            {
                "id": 1,
                "id_produto": "P1",
                "nome_concorrente": "Z",
                "preco_concorrente": 95.0,
                "data_coleta": "2025-01-10T00:00:00",
            },
        ],
    }


@pytest.fixture
def fake_client(sample_data: dict[str, list[dict]]) -> _FakeClient:
    return _FakeClient(sample_data)


# ---------------------------------------------------------------------------
# Testes
# ---------------------------------------------------------------------------

def test_load_all_returns_dict_with_expected_keys(fake_client: _FakeClient) -> None:
    out = connection.load_all(client=fake_client)
    assert set(out.keys()) == {"vendas", "produtos", "clientes", "competidores"}
    for key, df in out.items():
        assert isinstance(df, pd.DataFrame), f"{key} deveria ser DataFrame"


def test_load_all_typing_vendas(fake_client: _FakeClient) -> None:
    out = connection.load_all(client=fake_client)
    vendas = out["vendas"]
    assert len(vendas) == 2
    assert pd.api.types.is_datetime64_any_dtype(vendas["data_venda"])
    assert pd.api.types.is_numeric_dtype(vendas["preco_unitario"])
    assert pd.api.types.is_integer_dtype(vendas["quantidade"])
    # receita derivada
    assert "receita" in vendas.columns
    assert vendas.loc[vendas["id_venda"] == "V1", "receita"].iloc[0] == pytest.approx(200.0)
    assert vendas.loc[vendas["id_venda"] == "V2", "receita"].iloc[0] == pytest.approx(250.5)


def test_load_all_typing_produtos(fake_client: _FakeClient) -> None:
    produtos = connection.load_all(client=fake_client)["produtos"]
    assert pd.api.types.is_numeric_dtype(produtos["preco_atual"])
    assert pd.api.types.is_datetime64_any_dtype(produtos["data_criacao"])


def test_load_all_typing_clientes(fake_client: _FakeClient) -> None:
    clientes = connection.load_all(client=fake_client)["clientes"]
    assert pd.api.types.is_datetime64_any_dtype(clientes["data_cadastro"])


def test_load_all_typing_competidores(fake_client: _FakeClient) -> None:
    comp = connection.load_all(client=fake_client)["competidores"]
    assert pd.api.types.is_numeric_dtype(comp["preco_concorrente"])
    assert pd.api.types.is_datetime64_any_dtype(comp["data_coleta"])


def test_load_all_handles_empty_tables() -> None:
    empty_client = _FakeClient({})
    out = connection.load_all(client=empty_client)
    for df in out.values():
        assert df.empty


def test_fetch_all_paginates_multiple_batches(monkeypatch: pytest.MonkeyPatch) -> None:
    # Constrói 2.500 linhas; com page_size=1000 deve paginar em 3 batches.
    big = [{"id_produto": f"P{i}", "nome_produto": f"prod{i}"} for i in range(2500)]
    client = _FakeClient({"produtos": big})
    rows = connection._fetch_all(client, "produtos", page_size=1000)
    assert len(rows) == 2500
    assert rows[0]["id_produto"] == "P0"
    assert rows[-1]["id_produto"] == "P2499"


def test_load_table_returns_dataframe(fake_client: _FakeClient) -> None:
    df = connection.load_table("clientes", client=fake_client)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert "nome_cliente" in df.columns


def test_require_env_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("__NON_EXISTENT_VAR__", raising=False)
    with pytest.raises(RuntimeError, match="__NON_EXISTENT_VAR__"):
        connection._require_env("__NON_EXISTENT_VAR__")
