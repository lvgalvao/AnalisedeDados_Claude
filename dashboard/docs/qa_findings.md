# QA Findings — Auditoria de Segurança & Arquitetura

Última atualização: 2026-05-22 (qa-architect)

## Resumo

| Status   | Total |
| -------- | ----- |
| open     | 4     |
| fixed    | 1     |
| accepted | 3     |

## Achados

| id  | severidade | categoria    | arquivo                              | descrição                                                                                                           | recomendação                                                                                                                                          | status   |
| --- | ---------- | ------------ | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| 1   | high       | security     | `.env` (linha 27)                    | `DATABASE_URL` contém a senha do Postgres em texto plano. Embora `.env` esteja gitignored, fica exposta no FS local. | Rotacionar a senha do banco no painel Supabase; manter `.env` fora do repo (já está); para o dashboard, manter apenas `SUPABASE_PUBLISHABLE_KEY` — `DATABASE_URL` só é usada por `conectar_supabase.py` (script demo). Considerar mover credencial para secret manager em produção. | open     |
| 2   | medium     | security     | `conectar_supabase.py` (linha 38)    | Script demo usa `psycopg2.connect(DATABASE_URL)` — superfície de ataque caso vazada.                                | Documentar que o script é apenas para demonstração local. Em produção, remover ou gatear por flag `ENABLE_DEV_SCRIPTS`.                              | accepted |
| 3   | low        | security     | `.env` (linha 13)                    | `SUPABASE_ANON_KEY` (JWT legacy) coexiste com a publishable. Não é usada pelo código atual, mas confunde.           | Remover `SUPABASE_ANON_KEY` do `.env` se não houver caso de uso, mantendo só a publishable.                                                          | accepted |
| 4   | high       | architecture | `dashboard/data/connection.py:64-94` | `load_all()` carrega TODAS as tabelas (3000+ linhas vendas, 728 competidores) em memória no boot, sem cache TTL.    | Adicionar `@st.cache_data(ttl=...)` na camada de uso (página Streamlit), ou cache em disco. Considerar carregamento lazy por seção.                  | fixed (task #8) — `dashboard/data/cache.py` centraliza `get_data()` com TTL 300s; `refresh_button()` na sidebar; `design_system.md` §9 torna obrigatório; `connection.py` permanece puro para testes. Validado 2026-05-22. |
| 5   | medium     | architecture | `dashboard/data/connection.py:38-54` | `_fetch_all` faz paginação sequencial. Em tabelas grandes pode demorar; sem timeout/retry.                          | Adicionar timeout configurável e retry com backoff em falhas transitórias. Documentar limite de páginas para evitar loops infinitos em bug do PostgREST. | open     |
| 6   | medium     | architecture | `dashboard/data/connection.py:72-87` | Coerções `pd.to_numeric` sem `errors='coerce'` — qualquer valor inválido na base derruba `load_all()` inteiro.       | Usar `errors='coerce'` e logar linhas descartadas; ou validar tipos antes de coercer.                                                                | open     |
| 7   | low        | perf         | `dashboard/data/connection.py:38-54` | `select("*")` em todas as tabelas. Cliente acaba puxando colunas que talvez não use.                                | Aceitável agora (4 tabelas pequenas), mas mapear colunas usadas e restringir o `select` quando seções estiverem prontas.                              | accepted |
| 8   | medium     | security     | RLS / policies                       | Policies atuais: `SELECT` público com `qual=true` nas 4 tabelas. Não há policy para `INSERT/UPDATE/DELETE`.         | Mantém-se seguro enquanto o app for read-only. Se algum dia houver escrita, definir policies explícitas. Hoje, OK.                                   | open     |

## Notas adicionais

- Supabase advisors (security + performance): **0 lints** no momento da auditoria (2026-05-22).
- `.gitignore` cobre `.env`, `.env.local`, `.env.*.local`, `__pycache__/`, `.venv/`, `.pytest_cache/`. OK.
- `SUPABASE_SERVICE_ROLE_KEY` está vazia — correto, nunca deve ser usada pelo dashboard.
- `dashboard/data/connection.py:33-35` exige somente `SUPABASE_URL` + `SUPABASE_PUBLISHABLE_KEY` — service role nunca é carregada. OK.
- Diretórios `dashboard/pages/`, `dashboard/utils/` ainda esqueléticos; auditorias por seção virão à medida que tasks #2-#4 forem concluídas.

## Próximos passos

- Abrir tasks de correção para achados `open` de severidade high/medium e atribuir ao dono apropriado (lider/sales-expert/etc.).
- Escrever `tests/test_connection.py` (mock client).
- Escrever `tests/test_sales.py`, `tests/test_pricing.py`, `tests/test_customers.py` à medida que tasks #2/#3/#4 completarem.
