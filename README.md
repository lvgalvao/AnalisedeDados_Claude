# ecommerce-dashboard

Dashboard analítico em **Streamlit** sobre os dados de e-commerce do projeto Supabase `lpqyrcdxphaixqphxgbf`. Cobre três domínios: **Vendas & Receita**, **Pricing & Margem** e **Clientes & Comportamento**.

## Stack

- Streamlit + pandas + Plotly
- Supabase (PostgREST via `supabase-py`)
- Python 3.10+

## Requisitos

Listados em [`requirements.txt`](requirements.txt):

- `streamlit>=1.36`
- `pandas>=2.2`
- `plotly>=5.22`
- `supabase>=2.5`
- `python-dotenv>=1.0`
- `psycopg2-binary>=2.9`
- `pytest>=8.2`

## Configuração rápida

1. Crie e ative um virtualenv:
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   ```
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Crie o arquivo `.env` na raiz com as chaves do Supabase:
   ```dotenv
   SUPABASE_URL=https://lpqyrcdxphaixqphxgbf.supabase.co
   SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
   # Opcional, somente para acesso SQL direto:
   DATABASE_URL=postgresql://postgres.<ref>:<senha>@aws-1-us-east-1.pooler.supabase.com:5432/postgres
   ```
   > **Nunca** coloque a `SUPABASE_SERVICE_ROLE_KEY` em ambiente cliente — bypassa RLS.

4. Rode o dashboard:
   ```bash
   streamlit run dashboard/app.py
   ```

Para o passo-a-passo detalhado (incluindo troubleshooting), veja [`dashboard/docs/setup.md`](dashboard/docs/setup.md).

## Estrutura

```
.
├── dashboard/
│   ├── app.py              # entrada Streamlit
│   ├── data/connection.py  # camada única de acesso ao Supabase
│   ├── pages/              # páginas do Streamlit (uma por domínio)
│   ├── sections/           # lógica por domínio (sales, pricing, customers)
│   ├── utils/theme.py      # paleta e formatadores
│   └── docs/               # documentação
├── tests/                  # testes pytest dos KPIs
├── conectar_supabase.py    # script de validação de conexão
└── requirements.txt
```

## Documentação

| Documento | Conteúdo | Dono |
|---|---|---|
| [`dashboard/docs/setup.md`](dashboard/docs/setup.md) | Instalação passo-a-passo, troubleshooting | doc-writer |
| [`dashboard/docs/phase0_phase1.md`](dashboard/docs/phase0_phase1.md) | Verificação inicial do banco (4 tabelas, integridade, advisors) e bases técnicas | doc-writer |
| [`dashboard/docs/kpis.md`](dashboard/docs/kpis.md) | Catálogo de KPIs por domínio (fórmula + fonte) — atualizado conforme cada seção entrega | doc-writer |
| [`dashboard/docs/design_system.md`](dashboard/docs/design_system.md) | Sistema de design: paleta, tipografia, componentes, layout, convenções de arquivos | líder |
| [`dashboard/docs/qa_findings.md`](dashboard/docs/qa_findings.md) | Achados contínuos de QA — segurança, arquitetura, performance | qa-architect |

### Pontos de partida recomendados

- **Primeira vez no projeto** → leia `phase0_phase1.md` e `setup.md`.
- **Vai construir uma seção** → leia `design_system.md` (paleta, layout, contrato `render(data)`).
- **Auditando segurança/arquitetura** → veja `qa_findings.md` (estado atual: 5 abertos / 3 aceitos).

## Segurança

- O dashboard usa apenas a **chave publishable** do Supabase, que respeita RLS.
- A `SERVICE_ROLE_KEY` não é carregada pela camada de conexão.
- `.env` está no `.gitignore` — nunca commite chaves.

## Testes

```bash
pytest -q
```
