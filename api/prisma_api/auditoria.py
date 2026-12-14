import psycopg
from psycopg.types.json import Jsonb


def registrar(con: psycopg.Connection, acao: str, *, usuario_id: int | None = None, objeto_tipo: str | None = None,
              objeto_id: object = None, detalhe: dict | None = None, ip: str | None = None) -> None:
    con.execute(
        "INSERT INTO app.auditoria (usuario_id, acao, objeto_tipo, objeto_id, detalhe, ip) VALUES (%s, %s, %s, %s, %s, %s)",
        (usuario_id, acao, objeto_tipo, None if objeto_id is None else str(objeto_id), Jsonb(detalhe or {}), ip),
    )
