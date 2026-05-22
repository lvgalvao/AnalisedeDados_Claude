"""Exemplos de conexao com o Supabase via Python.

Pre-requisitos:
    pip install python-dotenv supabase psycopg2-binary pandas
"""
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY")
SERVICE_ROLE = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")


def conectar_via_client():
    """Cliente Supabase (REST via PostgREST). Respeita RLS."""
    from supabase import create_client
    client = create_client(SUPABASE_URL, SUPABASE_KEY)
    resp = client.table("clientes").select("*").limit(5).execute()
    print("Clientes (primeiros 5):")
    for r in resp.data:
        print(f"  {r['id_cliente']} - {r['nome_cliente']} ({r['estado']})")
    return client


def conectar_via_psycopg():
    """Conexao Postgres direta — exige DATABASE_URL no .env.

    Use para queries SQL complexas, bulk insert, joins pesados, etc.
    """
    import psycopg2
    if not DATABASE_URL:
        print("DATABASE_URL nao definida — pegue em:")
        print("  https://supabase.com/dashboard/project/lpqyrcdxphaixqphxgbf/settings/database")
        return None
    conn = psycopg2.connect(DATABASE_URL)
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM vendas")
        print(f"Total de vendas: {cur.fetchone()[0]}")
    return conn


def carregar_em_pandas():
    """Carrega tabelas direto em DataFrames pandas."""
    import pandas as pd
    from supabase import create_client
    client = create_client(SUPABASE_URL, SUPABASE_KEY)

    vendas = pd.DataFrame(client.table("vendas").select("*").execute().data)
    produtos = pd.DataFrame(client.table("produtos").select("*").execute().data)
    print(f"vendas: {len(vendas)} linhas | produtos: {len(produtos)} linhas")
    return vendas, produtos


if __name__ == "__main__":
    print("=== Teste 1: Cliente Supabase ===")
    conectar_via_client()

    print("\n=== Teste 2: psycopg2 ===")
    conectar_via_psycopg()

    print("\n=== Teste 3: pandas ===")
    carregar_em_pandas()
