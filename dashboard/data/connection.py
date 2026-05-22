"""Camada de conexão única com o Supabase.

Usa a chave publishable (respeita RLS) — service role NUNCA é carregada aqui.
Todas as funções recebem o client por injeção para facilitar testes.

Coerções de tipo usam `errors='coerce'` para evitar que UM valor inválido
derrube o boot inteiro. As linhas que viraram NaN/NaT são contadas e
expostas em `dashboard.data.connection.LAST_COERCION_REPORT`, lido pela
camada de cache para emitir `st.warning` na UI sem acoplar Streamlit aqui.
"""
from __future__ import annotations

import logging
import os
import time
from functools import lru_cache
from typing import Callable, Optional

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

CoercionReport = dict[str, dict[str, int]]
LAST_COERCION_REPORT: CoercionReport = {}

# Guard rails de paginação / retry. Dataset atual cabe em <=4 páginas de 1000;
# 100 é margem de 25x para crescimento orgânico sem permitir loop infinito.
DEFAULT_MAX_PAGES = 100
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_BASE_SECONDS = 0.5


class FetchPageLimitExceeded(RuntimeError):
    """Disparado quando `_fetch_all` excede `max_pages` sem terminar."""


class FetchFailedAfterRetries(RuntimeError):
    """Disparado quando `.execute()` falha em todas as tentativas com backoff."""


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Variável de ambiente {name} não definida. "
            "Verifique o arquivo .env na raiz do projeto."
        )
    return value


@lru_cache(maxsize=1)
def get_client():
    """Retorna o client Supabase (singleton). Usa apenas chave publishable."""
    from supabase import create_client

    url = _require_env("SUPABASE_URL")
    key = _require_env("SUPABASE_PUBLISHABLE_KEY")
    return create_client(url, key)


def _execute_with_retry(
    query,
    *,
    table: str,
    offset: int,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_base: float = DEFAULT_BACKOFF_BASE_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
):
    """Executa `.execute()` com backoff exponencial.

    Tenta `max_retries` vezes (1ª imediata, depois `backoff_base * 2**(n-1)`s).
    Levanta `FetchFailedAfterRetries` se todas falharem.
    """
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            return query.execute()
        except Exception as exc:  # supabase-py não expõe hierarquia estável
            last_exc = exc
            if attempt == max_retries:
                break
            delay = backoff_base * (2 ** (attempt - 1))
            logger.warning(
                "Falha ao buscar %s offset=%d (tentativa %d/%d): %s — retry em %.1fs",
                table, offset, attempt, max_retries, exc, delay,
            )
            sleep(delay)
    raise FetchFailedAfterRetries(
        f"Falha ao carregar '{table}' (offset={offset}) após {max_retries} tentativas: {last_exc}"
    ) from last_exc


def _fetch_all(
    client,
    table: str,
    page_size: int = 1000,
    max_pages: int = DEFAULT_MAX_PAGES,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_base: float = DEFAULT_BACKOFF_BASE_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Pagina a tabela em blocos de `page_size` — PostgREST limita 1000/req por padrão.

    Guard rails:
    - `max_pages`: cap absoluto contra loop infinito (bug do PostgREST devolver sempre
      `page_size` linhas). Excedido → `FetchPageLimitExceeded`.
    - `max_retries` + `backoff_base`: retry exponencial em falhas transitórias de
      rede/timeout. Esgotado → `FetchFailedAfterRetries`.
    """
    rows: list[dict] = []
    offset = 0
    for _ in range(max_pages):
        query = client.table(table).select("*").range(offset, offset + page_size - 1)
        resp = _execute_with_retry(
            query,
            table=table,
            offset=offset,
            max_retries=max_retries,
            backoff_base=backoff_base,
            sleep=sleep,
        )
        batch = resp.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            return rows
        offset += page_size
    raise FetchPageLimitExceeded(
        f"Carga de '{table}' excedeu o limite de {max_pages} páginas "
        f"(page_size={page_size}, {len(rows)} linhas até aqui). "
        "Verifique se o PostgREST não está retornando sempre páginas cheias por bug."
    )


def load_table(table: str, client=None) -> pd.DataFrame:
    """Carrega uma tabela completa em DataFrame."""
    client = client or get_client()
    rows = _fetch_all(client, table)
    return pd.DataFrame(rows)


def _coerce_numeric(df: pd.DataFrame, column: str, report: dict[str, int]) -> None:
    before = df[column].notna().sum()
    df[column] = pd.to_numeric(df[column], errors="coerce")
    invalid = int(before - df[column].notna().sum())
    if invalid:
        report[column] = report.get(column, 0) + invalid
        logger.warning("Coerção numérica em %s gerou %d NaN", column, invalid)


def _coerce_datetime(df: pd.DataFrame, column: str, report: dict[str, int]) -> None:
    before = df[column].notna().sum()
    df[column] = pd.to_datetime(df[column], errors="coerce")
    invalid = int(before - df[column].notna().sum())
    if invalid:
        report[column] = report.get(column, 0) + invalid
        logger.warning("Coerção temporal em %s gerou %d NaT", column, invalid)


def load_all(client=None) -> dict[str, pd.DataFrame]:
    """Carrega as 4 tabelas do projeto e devolve um dict de DataFrames já tipados.

    Coerções usam `errors='coerce'` — valores inválidos viram NaN/NaT em vez
    de quebrar o boot. O relatório fica em `LAST_COERCION_REPORT` (por tabela,
    coluna -> nº de linhas invalidadas).
    """
    client = client or get_client()
    vendas = load_table("vendas", client)
    produtos = load_table("produtos", client)
    clientes = load_table("clientes", client)
    competidores = load_table("preco_competidores", client)

    report: CoercionReport = {"vendas": {}, "produtos": {}, "clientes": {}, "competidores": {}}

    if not vendas.empty:
        _coerce_datetime(vendas, "data_venda", report["vendas"])
        _coerce_numeric(vendas, "preco_unitario", report["vendas"])
        _coerce_numeric(vendas, "quantidade", report["vendas"])
        # `quantidade` em Int64 (nullable) — preserva linhas com NaN sem virar float
        vendas["quantidade"] = vendas["quantidade"].astype("Int64")
        vendas["receita"] = vendas["preco_unitario"] * vendas["quantidade"]

    if not produtos.empty:
        _coerce_numeric(produtos, "preco_atual", report["produtos"])
        _coerce_datetime(produtos, "data_criacao", report["produtos"])

    if not clientes.empty:
        _coerce_datetime(clientes, "data_cadastro", report["clientes"])

    if not competidores.empty:
        _coerce_numeric(competidores, "preco_concorrente", report["competidores"])
        _coerce_datetime(competidores, "data_coleta", report["competidores"])

    # mantém apenas tabelas com alguma invalidação — facilita o consumo pela UI
    LAST_COERCION_REPORT.clear()
    LAST_COERCION_REPORT.update({t: cols for t, cols in report.items() if cols})

    return {
        "vendas": vendas,
        "produtos": produtos,
        "clientes": clientes,
        "competidores": competidores,
    }
