from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import config

_pool_rw: ConnectionPool | None = None


def pool_rw() -> ConnectionPool:
    global _pool_rw
    if _pool_rw is None:
        _pool_rw = ConnectionPool(config().db_rw_url, min_size=1, max_size=10, kwargs={"row_factory": dict_row}, open=True)
    return _pool_rw


def fechar_pools() -> None:
    global _pool_rw
    if _pool_rw is not None:
        _pool_rw.close()
        _pool_rw = None


@contextmanager
def conexao() -> Iterator[psycopg.Connection]:
    """Conexão do papel app_rw. Confirma ao sair sem erro e desfaz em caso de exceção."""
    with pool_rw().connection() as con:
        yield con


def dep_conexao() -> Iterator[psycopg.Connection]:
    with conexao() as con:
        yield con
