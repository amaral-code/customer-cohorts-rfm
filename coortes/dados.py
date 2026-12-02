"""Dados do gerador (projeto 01, v1.1.0, semente 42) em memória e num banco SQLite para as consultas de sql/."""
import sqlite3
from functools import lru_cache
from pathlib import Path

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

RAIZ = Path(__file__).resolve().parents[1]
TABELAS = {
    "accounts": ["account_id", "source_lead_id", "industry", "company_size", "created_date"],
    "subscriptions": ["subscription_id", "account_id", "product_id", "start_date", "end_date", "mrr", "status"],
    "invoices": ["invoice_id", "account_id", "invoice_date", "amount", "status"],
    "opportunities": ["opportunity_id", "account_id", "type", "created_date", "stage", "closed_date", "amount"],
    "tickets": ["ticket_id", "account_id", "opened_at", "closed_at", "category", "priority", "status", "csat"],
}


@lru_cache(maxsize=1)
def _gerado() -> dict:
    return generate(Config())


def carregar() -> dict[str, pd.DataFrame]:
    """Cópias das tabelas usadas, com as datas como data (o gerador traz o chamado com hora)."""
    d = _gerado()
    out = {n: d[n][cols].copy() for n, cols in TABELAS.items()}
    for n, df in out.items():
        for c in df.columns:
            if c.endswith(("_date", "_at")):
                df[c] = pd.to_datetime(df[c])
    return out


def banco(caminho: Path) -> Path:
    """Grava as tabelas num SQLite. Datas como texto ISO: é o que o SQLite compara e o date() entende."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.unlink(missing_ok=True)
    con = sqlite3.connect(caminho)
    try:
        for nome, df in carregar().items():
            df = df.copy()
            for c in df.columns:
                if c.endswith("_date"):
                    df[c] = df[c].dt.strftime("%Y-%m-%d")
                elif c.endswith("_at"):
                    df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
            df.to_sql(nome, con, index=False)
        con.commit()
    finally:
        con.close()
    return caminho


def consulta(caminho: Path, arquivo: str, **parametros) -> pd.DataFrame:
    sql = (RAIZ / "sql" / arquivo).read_text(encoding="utf-8")
    with sqlite3.connect(caminho) as con:
        return pd.read_sql_query(sql, con, params=parametros)
