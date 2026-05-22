"""Paleta e helpers visuais do dashboard."""
from __future__ import annotations

PRIMARY = "#1F2937"
ACCENT = "#10B981"
DANGER = "#EF4444"
WARN = "#F59E0B"
INFO = "#3B82F6"
MUTED = "#6B7280"

CHANNEL_COLORS = {
    "ecommerce": INFO,
    "loja_fisica": ACCENT,
}

CATEGORY_PALETTE = [
    "#10B981", "#3B82F6", "#F59E0B", "#EF4444", "#8B5CF6",
    "#EC4899", "#14B8A6", "#F97316", "#6366F1", "#84CC16", "#06B6D4",
]


def fmt_brl(value: float) -> str:
    """Formata número como moeda BRL."""
    if value is None:
        return "—"
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int(value: float) -> str:
    if value is None:
        return "—"
    return f"{int(value):,}".replace(",", ".")


def fmt_pct(value: float, casas: int = 1) -> str:
    if value is None:
        return "—"
    return f"{value:.{casas}f}%"
