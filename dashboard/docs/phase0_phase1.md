# Fase 0 e Fase 1 — Verificação inicial e bases técnicas

Documento que registra as decisões e descobertas das duas primeiras fases do projeto `ecommerce-dashboard`. Serve como referência rápida para qualquer pessoa que precise entender o ponto de partida do dashboard.

---

## Fase 0 — Inventário e integridade do banco

Conexão direta ao projeto Supabase `lpqyrcdxphaixqphxgbf` (região `aws-1-us-east-1`).

### Tabelas no schema `public`

| Tabela                | Linhas | PK              | RLS habilitada |
|-----------------------|-------:|-----------------|:---------------:|
| `clientes`            |     50 | `id_cliente`    | sim            |
| `produtos`            |    215 | `id_produto`    | sim            |
| `vendas`              |  3.000 | `id_venda`      | sim            |
| `preco_competidores`  |    728 | `id`            | sim            |

### Esquema resumido

**`clientes`** — cadastro de clientes
- `id_cliente` (text, PK)
- `nome_cliente` (text)
- `estado`, `pais` (text, nullable)
- `data_cadastro` (timestamp)

**`produtos`** — catálogo
- `id_produto` (text, PK)
- `nome_produto`, `categoria`, `marca` (text)
- `preco_atual` (numeric)
- `data_criacao` (timestamp)

**`vendas`** — fato transacional
- `id_venda` (text, PK)
- `data_venda` (timestamp)
- `id_cliente` (FK → `clientes.id_cliente`)
- `id_produto` (FK → `produtos.id_produto`)
- `canal_venda` (text — valores observados: `ecommerce`, `loja_fisica`)
- `quantidade` (integer)
- `preco_unitario` (numeric)
- Receita derivada: `preco_unitario * quantidade` (calculada no carregamento — ver `dashboard/data/connection.py`).

**`preco_competidores`** — preços coletados de concorrentes
- `id` (integer, PK, sequência)
- `id_produto` (FK → `produtos.id_produto`)
- `nome_concorrente` (text)
- `preco_concorrente` (numeric)
- `data_coleta` (timestamp)

### Integridade referencial

Todas as FKs estão declaradas e ativas:
- `vendas.id_cliente` → `clientes.id_cliente`
- `vendas.id_produto` → `produtos.id_produto`
- `preco_competidores.id_produto` → `produtos.id_produto`

Não foram encontradas linhas órfãs nas verificações iniciais (toda venda referencia cliente e produto válidos; todo preço de competidor referencia produto válido).

### Advisors / segurança

- **RLS habilitada nas 4 tabelas** (`rls_enabled: true`).
- Chave usada pelo dashboard: `SUPABASE_PUBLISHABLE_KEY` — respeita RLS.
- A `SERVICE_ROLE_KEY` **não é carregada** pela camada de conexão (`dashboard/data/connection.py` força uso da publishable).
- Acompanhe achados contínuos do QA em `qa_findings.md`.

---

## Fase 1 — Bases técnicas do dashboard

### Stack

- **Streamlit** ≥ 1.36 (UI/orquestração de páginas)
- **pandas** ≥ 2.2 (transformação)
- **plotly** ≥ 5.22 (visualização)
- **supabase-py** ≥ 2.5 (acesso REST via PostgREST)
- **psycopg2-binary** ≥ 2.9 (acesso SQL direto quando necessário)
- **python-dotenv** ≥ 1.0 (carga de `.env`)
- **pytest** ≥ 8.2 (testes)

### Estrutura de pastas

```
dashboard/
├── app.py                 # entrada do Streamlit (a integrar — Fase 3)
├── data/
│   └── connection.py      # camada única de conexão + carregadores
├── pages/                 # páginas do Streamlit (uma por domínio)
├── sections/              # lógica de cada domínio
│   ├── sales/             # Vendas & Receita (sales-expert)
│   ├── pricing/           # Pricing & Margem (pricing-expert)
│   └── customers/         # Clientes & Comportamento (customers-expert)
├── utils/
│   └── theme.py           # paleta, formatadores BRL/int/%
└── docs/                  # documentação (este diretório)
```

### Camada de dados — `dashboard/data/connection.py`

- `get_client()` — singleton (`lru_cache`) do client Supabase usando publishable key.
- `load_table(table)` — paginação de 1000 em 1000 (limite default do PostgREST).
- `load_all()` — carrega as 4 tabelas e devolve `dict[str, pd.DataFrame]` com tipos já normalizados:
  - `vendas.data_venda` → datetime; `preco_unitario` → numeric; `quantidade` → int; coluna derivada `receita`.
  - `produtos.preco_atual` → numeric; `data_criacao` → datetime.
  - `clientes.data_cadastro` → datetime.
  - `competidores.preco_concorrente` → numeric; `data_coleta` → datetime.

### Tema visual — `dashboard/utils/theme.py`

Paleta principal: `PRIMARY=#1F2937`, `ACCENT=#10B981`, `DANGER=#EF4444`, `WARN=#F59E0B`, `INFO=#3B82F6`, `MUTED=#6B7280`.
Cores por canal: `ecommerce` → `INFO`; `loja_fisica` → `ACCENT`.
Formatadores: `fmt_brl`, `fmt_int`, `fmt_pct` (locale pt-BR).

> O sistema de design completo (componentes, tipografia, espaçamentos) é mantido pelo líder em [`design_system.md`](design_system.md).

### Convenções acordadas

- Cada domínio fica em `dashboard/sections/<dominio>/` com `kpis.py` (cálculos puros + docstrings com fórmula) e `view.py` (renderização Streamlit).
- KPIs são **funções puras** que recebem DataFrames e retornam números/DataFrames — facilita testes em `tests/`.
- Nenhuma página acessa o Supabase diretamente: sempre via `dashboard/data/connection.py`.
- `.env` na raiz, nunca commitado (já no `.gitignore`).

---

## Próximos passos

- **Fase 2 (em curso):** seções por domínio — Vendas (#2), Pricing (#3), Clientes (#4).
- **Fase 3:** integração final em `dashboard/app.py` (#7).
- **QA contínuo:** auditoria de segurança e arquitetura (#5).
