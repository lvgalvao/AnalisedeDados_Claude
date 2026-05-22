# Design System — Dashboard Ecommerce

Documento normativo para o time `ecommerce-dashboard`. Tudo que está aqui é **comum** às três seções (Vendas & Receita, Pricing & Margem, Clientes & Comportamento) e ao app integrado.

> Dataset: 50 clientes, 215 produtos, 3.000 vendas (13/12/2025 a 11/01/2026), 728 linhas de preços de concorrentes (snapshot único em 11/01/2026 cobrindo 100% dos produtos com 4 concorrentes: Amazon, Magalu, Mercado Livre, Shopee). 11 categorias, 20 marcas, 22 estados, 2 canais (ecommerce, loja_fisica).

---

## 1. Mapeamento de domínios por tabela

A coluna **Dono** indica qual seção é a "voz primária" daquele campo. Cruzamentos entre seções são permitidos — mas a seção dona define o vocabulário e as métricas-base.

### `vendas` (3.000 linhas — fato central)

| Coluna | Tipo | Dono primário | Uso secundário |
|---|---|---|---|
| `id_venda` | text (PK) | — | chave |
| `data_venda` | timestamp | Sales | Customers (recência), Pricing (período) |
| `id_cliente` | text (FK) | Customers | Sales (mix por cliente) |
| `id_produto` | text (FK) | Sales, Pricing | Customers (cesta) |
| `canal_venda` | text (ecommerce/loja_fisica) | Sales | Customers (preferência) |
| `quantidade` | int | Sales | Pricing (elasticidade aproximada) |
| `preco_unitario` | numeric | Pricing | Sales (ticket) |
| `receita` (derivado: `preco_unitario * quantidade`) | numeric | Sales | Pricing (margem absoluta) |

### `produtos` (215 linhas — dimensão)

| Coluna | Tipo | Dono primário | Uso secundário |
|---|---|---|---|
| `id_produto` | text (PK) | — | chave |
| `nome_produto` | text | Sales/Pricing | — |
| `categoria` | text | Sales (mix), Pricing (benchmark) | Customers (afinidade) |
| `marca` | text | Pricing (posicionamento) | Sales (mix) |
| `preco_atual` | numeric | Pricing | Sales (preço de tabela) |
| `data_criacao` | timestamp | Pricing (idade do SKU) | — |

### `clientes` (50 linhas — dimensão)

| Coluna | Tipo | Dono primário | Uso secundário |
|---|---|---|---|
| `id_cliente` | text (PK) | — | chave |
| `nome_cliente` | text | Customers | — |
| `estado` | text | Customers (geografia) | Sales (regional) |
| `pais` | text | Customers | — |
| `data_cadastro` | timestamp | Customers (idade da base) | — |

### `preco_competidores` (728 linhas — snapshot 11/01/2026)

| Coluna | Tipo | Dono primário | Uso secundário |
|---|---|---|---|
| `id` | int (PK) | — | chave |
| `id_produto` | text (FK) | Pricing | — |
| `nome_concorrente` | text (4 valores) | Pricing | — |
| `preco_concorrente` | numeric | Pricing | — |
| `data_coleta` | timestamp | Pricing | — |

**Métricas derivadas comuns** (calcule no carregamento ou em utilitário compartilhado se reusado por 2+ seções):
- `receita = preco_unitario * quantidade` — já existe em `connection.py`.
- `delta_vs_concorrente = preco_atual - preco_concorrente` (Pricing).
- `posicao_competitiva` = ranking do `preco_atual` contra a mediana dos 4 concorrentes por SKU (Pricing).
- `ticket_medio` = receita / nº de vendas distintas (Sales/Customers).
- `frequencia_cliente` = nº de vendas distintas por `id_cliente` no período (Customers).

---

## 2. Paleta de cores

Base já implementada em `dashboard/utils/theme.py` — **não trocar valores existentes**. Extensões abaixo são aditivas.

### Cores semânticas (já existentes)

| Nome | Hex | Uso |
|---|---|---|
| `PRIMARY` | `#1F2937` | Texto principal, headers, eixos |
| `ACCENT` | `#10B981` | Métricas positivas, loja física, destaques de sucesso |
| `DANGER` | `#EF4444` | Quedas, margem negativa, alertas |
| `WARN` | `#F59E0B` | Atenção, preços acima do mercado |
| `INFO` | `#3B82F6` | Ecommerce, neutralidade informacional |
| `MUTED` | `#6B7280` | Texto secundário, grids leves, baselines |

### Mapeamentos fixos

- **Canais**: `ecommerce → INFO (#3B82F6)`, `loja_fisica → ACCENT (#10B981)` (já em `CHANNEL_COLORS`).
- **Categorias**: usar `CATEGORY_PALETTE` (11 cores, suficientes para as 11 categorias) na ordem alfabética da categoria.
- **Concorrentes** (extensão — Pricing pode importar daqui):
  - `Amazon` → `#FF9900`
  - `Mercado Livre` → `#FFE600` (texto/borda em PRIMARY para contraste)
  - `Magalu` → `#0086FF`
  - `Shopee` → `#EE4D2D`
  - `Nossa loja` → `PRIMARY`
- **Variações vs concorrente**: abaixo do mercado → `ACCENT`; igual (±2%) → `MUTED`; acima → `WARN`; muito acima (>10%) → `DANGER`.

### Regras

- Sempre usar `theme.PRIMARY` em títulos de gráfico e rótulos.
- Backgrounds: branco (`#FFFFFF`) ou cinza claríssimo (`#F9FAFB`) para `plot_bgcolor`/`paper_bgcolor`.
- Bordas/grids: `#E5E7EB`. Sem grids verticais em gráficos de barra; grids horizontais leves em linhas.

---

## 3. Tipografia

Fonte do sistema (sem dependência externa, performance e legibilidade no Streamlit padrão).

```
"Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif
```

### Escalas (em px)

| Token | Tamanho | Peso | Uso |
|---|---|---|---|
| `display` | 32 | 700 | Título do dashboard (uma vez por página) |
| `h1` | 24 | 700 | Título de seção (Vendas, Pricing, Clientes) |
| `h2` | 18 | 600 | Subtítulo / agrupamento dentro da seção |
| `kpi-value` | 28 | 700 | Valor numérico do KPI |
| `kpi-label` | 12 | 500 | Label do KPI (uppercase, letter-spacing 0.04em) |
| `body` | 14 | 400 | Texto narrativo, descrições |
| `caption` | 12 | 400 | Notas de rodapé, fontes, períodos |

Em gráficos Plotly: `font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=theme.PRIMARY)`.

---

## 4. Espaçamento e grid

Escala em múltiplos de 4 px: **4 / 8 / 16 / 24 / 32 / 48**.

- Entre KPI cards: `gap: 16px`.
- Entre header de seção e KPIs: `24px`.
- Entre KPIs e primeira linha de gráficos: `24px`.
- Entre gráficos (vertical): `32px`.
- Entre seções (Vendas → Pricing → Clientes): `48px` + divisor horizontal.
- Padding interno de cards: `16px 20px`.

Streamlit é responsivo por colunas: prefira `st.columns(n)` com n entre 2 e 4. KPIs sempre em 4 colunas (em telas pequenas o Streamlit reflowa).

---

## 5. Biblioteca de gráficos

**Padrão único: Plotly Express** (alinhado ao `requirements.txt: plotly>=5.22`). Não usar Altair, Matplotlib, nem `plotly.graph_objects` direto exceto para ajustes finos (`fig.update_layout`).

### Convenções obrigatórias

1. Todo gráfico inclui:
   - `title` curto (≤60 chars)
   - `labels={}` em português, sem snake_case
   - `color_discrete_sequence` ou `color_discrete_map` apontando para `theme`
   - `template="simple_white"` como base; depois `update_layout` com `font` e `plot_bgcolor`/`paper_bgcolor`
2. **Eixo Y monetário**: usar `tickprefix="R$ "` e `tickformat=",.0f"`.
3. **Hovers**: sempre em português, valores formatados (use `theme.fmt_brl` em rótulos quando aplicável).
4. **Sem legendas redundantes**: se houver só uma série, ocultar legenda (`showlegend=False`).
5. **Ordenação**: rankings em ordem decrescente; séries temporais por data ascendente.

### Tipos preferidos por intenção

| Intenção | Gráfico | Função |
|---|---|---|
| Evolução temporal | linha | `px.line` |
| Comparação categórica | barra horizontal (top-N) | `px.bar(orientation="h")` |
| Composição | barra empilhada 100% ou treemap | `px.bar(barmode="stack")`, `px.treemap` |
| Distribuição | histograma / box | `px.histogram`, `px.box` |
| Relação | scatter | `px.scatter` |
| Posicionamento competitivo | scatter ou barra agrupada | `px.scatter`, `px.bar(barmode="group")` |

Evitar pizza, donut, 3D, dual-axis.

---

## 6. Layout padrão de seção

Toda seção (Vendas, Pricing, Customers) DEVE seguir este esqueleto, na ordem:

1. **Header de seção** (`section_header`): título h1 + subtítulo opcional + período.
2. **Tira de KPIs**: 4 `kpi_card` lado a lado.
3. **Bloco narrativo curto** (`narrative_block`): 1–3 frases de leitura executiva do que os números mostram.
4. **2 a 3 gráficos**: dispostos em 1 ou 2 colunas. Cada gráfico tem título próprio e nota interpretativa logo abaixo (uma linha em `caption`).
5. **Tabela de drill-down** (`st.dataframe`): top-N (10–20 linhas), com colunas formatadas (BRL/percentual). Use `column_config` do Streamlit.
6. **Divisor** (`st.divider()`) ao final, antes da próxima seção.

Limite máximo por seção: **4 gráficos + 1 tabela**. Mais que isso vira ruído; jogue na próxima página em `dashboard/pages/`.

---

## 7. Componentes reusáveis (`dashboard/utils/layout.py`)

API estável — qualquer mudança aqui exige aviso ao time:

```python
def section_header(title: str, subtitle: str | None = None, period: str | None = None) -> None
def kpi_card(label: str, value: str, delta: str | None = None, delta_color: str = "neutral", help_text: str | None = None) -> None
def narrative_block(text: str, tone: str = "neutral") -> None  # tone: neutral|positive|warning|negative
def divider() -> None  # divisor estilizado (48px de espaço acima/abaixo)
```

`kpi_card` aceita `delta_color in {"positive", "negative", "neutral"}`. `value` é string já formatada (use `theme.fmt_brl`, `fmt_int`, `fmt_pct`).

`narrative_block` renderiza um bloco com borda lateral colorida segundo `tone`.

---

## 8. Convenção de arquivos (evita conflitos de merge)

**Cada agente só edita os arquivos de sua coluna.** Cruzamentos exigem mensagem ao líder.

| Agente | Arquivos permitidos |
|---|---|
| **lider** | `dashboard/app.py`, `dashboard/utils/theme.py`, `dashboard/utils/layout.py`, `dashboard/docs/design_system.md` |
| **sales-expert** | `dashboard/sections/sales/__init__.py`, `dashboard/sections/sales/kpis.py`, `dashboard/sections/sales/charts.py`, `dashboard/pages/1_vendas_receita.py` |
| **pricing-expert** | `dashboard/sections/pricing/__init__.py`, `dashboard/sections/pricing/kpis.py`, `dashboard/sections/pricing/charts.py`, `dashboard/pages/2_pricing_margem.py` |
| **customers-expert** | `dashboard/sections/customers/__init__.py`, `dashboard/sections/customers/kpis.py`, `dashboard/sections/customers/charts.py`, `dashboard/pages/3_clientes_comportamento.py` |
| **qa-architect** | `tests/**`, apenas leitura no resto |
| **doc-writer** | `dashboard/docs/**` (exceto este arquivo, que é do líder) |

### Contrato de cada seção (interface que o `app.py` chama)

Cada pacote `dashboard/sections/<dominio>/__init__.py` DEVE expor a função:

```python
def render(data: dict[str, pd.DataFrame]) -> None:
    """Renderiza a seção completa no Streamlit. `data` é o dict de load_all()."""
```

Internamente a seção pode usar `kpis.py` e `charts.py` como quiser, mas **a interface pública é só `render(data)`**. Isso garante que o `app.py` permaneça um orquestrador minimalista.

### Páginas em `dashboard/pages/`

Cada página em `dashboard/pages/` é uma visualização **aprofundada** da seção correspondente (multi-page nativo do Streamlit). A home `app.py` mostra um resumo executivo das três seções; as páginas exploram drill-downs.

---

## 9. Performance

- **Sempre** obtenha os dados via `dashboard.data.cache.get_data()` (TTL 300s, compartilhado entre `app.py` e todas as páginas). Não chame `load_all()` direto e não envolva nada em `@st.cache_data` duplicando a memoização do `get_data`. A invalidação é feita pelo botão `refresh_button()` na sidebar.
- `connection.py` permanece puro (sem decorators de Streamlit) — facilita testes.
- Cálculos pesados específicos de uma seção: use `@st.cache_data` apenas na função que produz o DataFrame derivado, com hashes simples (datas, filtros).
- Sem joins repetidos: faça o merge `vendas × produtos × clientes` uma vez no nível do app (ou cacheado em util) e passe DataFrames já enriquecidos quando fizer sentido.

---

## 10. Acessibilidade e tom

- Linguagem executiva: direta, em português, sem jargão técnico. "Receita caiu 8% vs. semana anterior" > "Δ receita = -8% WoW".
- Cores nunca como único significante: combine cor + ícone/texto quando algo é positivo/negativo.
- Sempre exibir o período coberto (header da seção e/ou caption do gráfico).
- Valores monetários: sempre BRL via `theme.fmt_brl`. Percentuais via `theme.fmt_pct`. Inteiros via `theme.fmt_int`.
