"""Migrações em SQL puro, aplicadas em ordem pelo papel app_dono."""
from importlib import resources

import psycopg

from .config import config


def pendentes(con: psycopg.Connection) -> list[tuple[str, str]]:
    existe = con.execute("SELECT to_regclass('app.migracao') IS NOT NULL").fetchone()[0]
    aplicadas = {linha[0] for linha in con.execute("SELECT versao FROM app.migracao")} if existe else set()
    arquivos = sorted(a for a in resources.files("prisma_api.migracoes").iterdir() if a.name.endswith(".sql"))
    return [(a.name.removesuffix(".sql"), a.read_text(encoding="utf-8")) for a in arquivos
            if a.name.removesuffix(".sql") not in aplicadas]


def migrar(url: str | None = None) -> list[str]:
    url = url or config().db_dono_url
    if not url:
        raise SystemExit("Defina PRISMA_DB_DONO_URL para rodar as migrações.")
    feitas = []
    with psycopg.connect(url, autocommit=True) as con:
        for versao, sql in pendentes(con):
            # Cada migração roda inteira em uma transação: ou entra toda, ou nada muda.
            with con.transaction():
                con.execute(sql)
                con.execute("INSERT INTO app.migracao (versao) VALUES (%s)", (versao,))
            feitas.append(versao)
    return feitas
