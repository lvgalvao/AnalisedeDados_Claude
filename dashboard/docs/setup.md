# Setup local — `ecommerce-dashboard`

Guia passo-a-passo para rodar o dashboard na sua máquina.

## 1. Pré-requisitos

- Python 3.10+ (testado em 3.11)
- `pip` atualizado
- Acesso ao projeto Supabase `lpqyrcdxphaixqphxgbf` (chaves no painel do projeto)

## 2. Clonar o repositório

```bash
git clone <url-do-repo> AnalisedeDados_Claude
cd AnalisedeDados_Claude
```

## 3. Criar ambiente virtual

```bash
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows PowerShell
```

## 4. Instalar dependências

```bash
pip install -r requirements.txt
```

Pacotes instalados: `streamlit`, `pandas`, `plotly`, `supabase`, `python-dotenv`, `psycopg2-binary`, `pytest`.

## 5. Configurar variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto (já está no `.gitignore`):

```dotenv
# URL do projeto Supabase
SUPABASE_URL=https://lpqyrcdxphaixqphxgbf.supabase.co

# Chave publishable — respeita RLS (use esta no dashboard)
SUPABASE_PUBLISHABLE_KEY=sb_publishable_...

# Opcionais (somente se for usar acesso SQL direto via psycopg2)
DATABASE_URL=postgresql://postgres.lpqyrcdxphaixqphxgbf:<senha>@aws-1-us-east-1.pooler.supabase.com:5432/postgres
```

> **Nunca** coloque `SUPABASE_SERVICE_ROLE_KEY` em ambiente cliente — bypassa RLS.
> As chaves estão disponíveis em: `https://supabase.com/dashboard/project/lpqyrcdxphaixqphxgbf/settings/api`.

## 6. Validar a conexão (opcional)

```bash
python conectar_supabase.py
```

Saída esperada: lista dos 5 primeiros clientes, contagem de vendas e contagem de linhas de `vendas`/`produtos`.

## 7. Rodar o dashboard

```bash
streamlit run dashboard/app.py
```

Abra `http://localhost:8501` no navegador. As páginas ficam na barra lateral (Vendas, Pricing, Clientes).

## 8. Rodar os testes

```bash
pytest -q
```

Os testes ficam em `tests/` e cobrem os cálculos puros de KPIs por seção.

## Problemas comuns

| Sintoma                                                       | Causa provável                                | Como resolver                                                                 |
|---------------------------------------------------------------|-----------------------------------------------|-------------------------------------------------------------------------------|
| `RuntimeError: Variável de ambiente SUPABASE_URL não definida` | `.env` ausente ou na pasta errada            | Confirme que `.env` está na raiz do projeto (mesmo nível que `requirements.txt`). |
| `ModuleNotFoundError: streamlit`                              | Venv não ativada                              | `source .venv/bin/activate` antes de rodar.                                  |
| Tabelas vêm vazias                                            | Chave errada / RLS bloqueando                 | Confira que está usando a `SUPABASE_PUBLISHABLE_KEY` e que o usuário tem leitura. |
| Conexão `psycopg2` falha                                      | Senha ausente ou IPv6                         | Use o pooler IPv4 (`aws-1-us-east-1.pooler.supabase.com:5432`).               |
