"""Camada de cache compartilhada para o carregamento dos dados.

Por que existe: `load_all()` puxa ~4000 linhas do Supabase. No Streamlit cada
rerun (filtro, clique, nova página) reexecutaria a função. Centralizamos o
cache aqui para que `app.py` e as páginas em `dashboard/pages/*` compartilhem
o mesmo resultado memoizado — sem cada agente reimplementar o decorator.

TTL: 300s (5 min). Botão "Atualizar dados" na sidebar invalida via `clear()`.

Também é o ponto onde o relatório de coerções (`LAST_COERCION_REPORT`,
preenchido por `connection.load_all`) vira um `st.warning` visível, sem
acoplar Streamlit à camada de conexão.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.data import connection
from dashboard.data.connection import load_all

CACHE_TTL_SECONDS = 300


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Carregando dados do Supabase…")
def _load_with_report() -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, int]]]:
    """Carrega os dados e devolve junto o snapshot do relatório de coerções.

    O snapshot é capturado dentro do cache; assim, mesmo em cache hit, o
    relatório usado pela UI é estável e não depende do estado global mutável.
    """
    data = load_all()
    report = {t: dict(cols) for t, cols in connection.LAST_COERCION_REPORT.items()}
    return data, report


def get_data() -> dict[str, pd.DataFrame]:
    """Retorna o dict de DataFrames, memoizado por 5 minutos. Alerta sobre coerções."""
    data, report = _load_with_report()
    _emit_coercion_warning(report)
    return data


def _emit_coercion_warning(report: dict[str, dict[str, int]]) -> None:
    if not report:
        return
    # Evita repetir o aviso a cada rerun dentro da mesma sessão.
    key = ("coercion_warning_shown", tuple(sorted(
        (tbl, tuple(sorted(cols.items()))) for tbl, cols in report.items()
    )))
    if st.session_state.get(key):
        return
    lines = []
    for tbl, cols in sorted(report.items()):
        detalhes = ", ".join(f"{c}: {n}" for c, n in sorted(cols.items()))
        lines.append(f"- **{tbl}** — {detalhes}")
    st.warning(
        "Algumas linhas tinham valores inválidos e foram convertidas para NaN/NaT:\n\n"
        + "\n".join(lines),
        icon="warning",
    )
    st.session_state[key] = True


def clear_cache() -> None:
    """Invalida o cache — usado pelo botão 'Atualizar dados' na sidebar."""
    _load_with_report.clear()
    # Limpa flags de aviso para que o usuário veja o alerta novamente se reaparecer.
    for k in [k for k in st.session_state.keys() if isinstance(k, tuple) and k and k[0] == "coercion_warning_shown"]:
        del st.session_state[k]


def refresh_button(label: str = "Atualizar dados") -> bool:
    """Renderiza o botão padrão de refresh. Retorna True quando clicado."""
    if st.button(label, help=f"Limpa o cache (TTL {CACHE_TTL_SECONDS}s) e recarrega do Supabase."):
        clear_cache()
        st.rerun()
        return True
    return False
