# Catálogo de KPIs

Esta página lista os indicadores expostos pelo dashboard, organizados por domínio. Cada KPI traz **fórmula**, **fonte de dados** e o **arquivo de origem** em `dashboard/sections/`.

> Este catálogo é atualizado incrementalmente. Conforme cada especialista entrega a sua seção, os KPIs são extraídos dos docstrings de `dashboard/sections/<dominio>/kpis.py` e adicionados aqui.

---

## Vendas & Receita

Origem: `dashboard/sections/sales/kpis.py` · Render: `dashboard/sections/sales/__init__.py` · Página: `dashboard/pages/1_vendas_receita.py`.
Período coberto pelo dataset: 13/12/2025 a 11/01/2026.

### KPIs (tira de 4 cards)

| KPI | Fórmula | Fonte | Função |
|---|---|---|---|
| **Receita total** | Σ(`receita`) = Σ(`preco_unitario` × `quantidade`) | `vendas.receita` (derivada em `connection.load_all`) | `receita_total(vendas)` |
| **Ticket médio** | Σ(`receita`) / nº de pedidos distintos (`id_venda`) | `vendas.receita`, `vendas.id_venda` | `ticket_medio(vendas)` |
| **Itens vendidos** | Σ(`quantidade`) | `vendas.quantidade` | `itens_vendidos(vendas)` |
| **Crescimento WoW** | (receita_semana_atual − receita_semana_anterior) / receita_semana_anterior × 100, usando a última semana ISO completa do dataset e a anterior; `None` quando não há semana de comparação | `vendas.data_venda`, `vendas.receita` | `crescimento_wow(vendas)` |

### Métricas auxiliares

| Métrica | Fórmula | Fonte | Função |
|---|---|---|---|
| **Mix por canal** | receita_canal / receita_total × 100 para `ecommerce` e `loja_fisica`; também devolve `canal_dominante` | `vendas.canal_venda`, `vendas.receita` | `mix_por_canal(vendas)` |
| **Top-N produtos** | Por produto: Σ(`receita`), Σ(`quantidade`), nº `id_venda` distintos, ticket médio = receita/pedidos; ordenado desc por receita | `vendas` ⋈ `produtos` em `id_produto` (traz `nome_produto`, `categoria`) | `top_produtos(vendas, produtos, n=10)` |

### Dados para visualizações

| Visual | Saída | Fonte | Função |
|---|---|---|---|
| Série diária + MM7d (Bar + Scatter) | `data`, `receita`, `mm7d` (média móvel 7d, `min_periods=1`); índice diário reindexado e dias sem venda preenchidos com `0.0` | `vendas.data_venda`, `vendas.receita` | `serie_receita_diaria(vendas)` |
| Pico diário (caption) | `{data, receita, mm7d_final}` | saída de `serie_receita_diaria` | `pico_diario(serie)` |
| Receita por canal — barras agrupadas por semana | `semana` (timestamp do início da semana ISO `W-SUN`), `canal_venda`, `receita` | `vendas.data_venda`, `vendas.canal_venda`, `vendas.receita` | `receita_por_canal_semanal(vendas)` |
| Heatmap dia × hora | long-format: `dia_semana` (pt-BR, ordenado Seg→Dom), `hora` (0–23), `receita`; combinações sem venda recebem `0.0` | `vendas.data_venda`, `vendas.receita` | `heatmap_hora_dia(vendas)` |
| Janela de pico (caption) | `{dia_semana, hora, receita}` da célula de maior receita | saída de `heatmap_hora_dia` | `janela_pico(heatmap)` |

### Notas de implementação

- Todas as funções são **puras** (DataFrame in → escalar/dict/DataFrame out) — testáveis sem Streamlit.
- Semana ISO usa `W-SUN` (semana termina no domingo) — consistente entre `crescimento_wow` e `receita_por_canal_semanal`.
- O `narrative_block` central da seção alterna tom (`positive` / `warning` / `negative`) conforme o sinal do crescimento WoW; cada gráfico tem caption interpretativo dinâmico (pico, queda, líder de canal).
- Tabela de drill-down: Top 10 (formatada com `column_config` do Streamlit; valores BRL via `theme.fmt_brl`).

---

## Pricing & Margem

_Aguardando entrega da task #3 (pricing-expert). Conteúdo será extraído de `dashboard/sections/pricing/kpis.py`._

---

## Clientes & Comportamento

_Aguardando entrega da task #4 (customers-expert). Conteúdo será extraído de `dashboard/sections/customers/kpis.py`._

---

## Convenções

- **Receita** = `preco_unitario * quantidade` (coluna derivada em `dashboard/data/connection.py`).
- **Período padrão** = todo o histórico carregado; filtros temporais devem ser aplicados na camada de view.
- **Moeda** = BRL formatada via `dashboard.utils.theme.fmt_brl`.
- **Canais de venda** observados: `ecommerce`, `loja_fisica`.
- Todo KPI deve ser uma **função pura** (DataFrame in → escalar/DataFrame out) para permitir teste unitário.
