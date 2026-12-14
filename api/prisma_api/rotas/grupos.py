import psycopg
from fastapi import APIRouter, Depends, Request
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

from .. import auditoria
from ..autenticacao import administrador, ip_do_cliente
from ..banco import dep_conexao
from ..erros import ErroApi, nao_encontrado

rota = APIRouter(prefix="/grupos")


class GrupoNovo(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    acesso_total: bool = False


class GrupoEdicao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=80)
    acesso_total: bool | None = None


class Membros(BaseModel):
    usuarios: list[int]


LISTAGEM = """
SELECT g.id, g.nome, g.acesso_total,
       coalesce(array_agg(ug.usuario_id ORDER BY ug.usuario_id) FILTER (WHERE ug.usuario_id IS NOT NULL), '{}') AS membros
  FROM app.grupo g LEFT JOIN app.usuario_grupo ug ON ug.grupo_id = g.id
"""

NOME_REPETIDO = ErroApi(409, "grupo_repetido", "Já existe um grupo com este nome.")


def buscar(con: psycopg.Connection, grupo_id: int) -> dict:
    g = con.execute(LISTAGEM + " WHERE g.id = %s GROUP BY g.id", (grupo_id,)).fetchone()
    if g is None:
        raise nao_encontrado("Grupo")
    return g


@rota.get("")
def listar(_: dict = Depends(administrador), con: psycopg.Connection = Depends(dep_conexao)) -> list[dict]:
    return con.execute(LISTAGEM + " GROUP BY g.id ORDER BY lower(g.nome)").fetchall()


@rota.post("", status_code=201)
def criar(dados: GrupoNovo, request: Request, admin: dict = Depends(administrador),
          con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    try:
        novo = con.execute("INSERT INTO app.grupo (nome, acesso_total) VALUES (%s, %s) RETURNING id",
                           (dados.nome.strip(), dados.acesso_total)).fetchone()
    except UniqueViolation:
        raise NOME_REPETIDO from None
    auditoria.registrar(con, "grupo_criado", usuario_id=admin["id"], objeto_tipo="grupo", objeto_id=novo["id"],
                        detalhe={"nome": dados.nome.strip(), "acesso_total": dados.acesso_total}, ip=ip_do_cliente(request))
    return buscar(con, novo["id"])


@rota.patch("/{grupo_id}")
def alterar(grupo_id: int, dados: GrupoEdicao, request: Request, admin: dict = Depends(administrador),
            con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    atual = buscar(con, grupo_id)
    nome = dados.nome.strip() if dados.nome is not None else atual["nome"]
    acesso_total = atual["acesso_total"] if dados.acesso_total is None else dados.acesso_total
    try:
        con.execute("UPDATE app.grupo SET nome = %s, acesso_total = %s WHERE id = %s", (nome, acesso_total, grupo_id))
    except UniqueViolation:
        raise NOME_REPETIDO from None
    # Mudar quem vê todos os dados é um evento de segurança: fica registrado com o antes e o depois.
    auditoria.registrar(con, "grupo_alterado", usuario_id=admin["id"], objeto_tipo="grupo", objeto_id=grupo_id,
                        detalhe={"acesso_total_antes": atual["acesso_total"], "acesso_total_depois": acesso_total},
                        ip=ip_do_cliente(request))
    return buscar(con, grupo_id)


@rota.put("/{grupo_id}/membros")
def definir_membros(grupo_id: int, dados: Membros, request: Request, admin: dict = Depends(administrador),
                    con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    buscar(con, grupo_id)
    ids = sorted(set(dados.usuarios))
    existentes = con.execute("SELECT id FROM app.usuario WHERE id = ANY(%s)", (ids,)).fetchall()
    if len(existentes) != len(ids):
        raise ErroApi(422, "usuario_inexistente", "Um dos usuários informados não existe.")
    con.execute("DELETE FROM app.usuario_grupo WHERE grupo_id = %s", (grupo_id,))
    for uid in ids:
        con.execute("INSERT INTO app.usuario_grupo (usuario_id, grupo_id) VALUES (%s, %s)", (uid, grupo_id))
    auditoria.registrar(con, "grupo_membros", usuario_id=admin["id"], objeto_tipo="grupo", objeto_id=grupo_id,
                        detalhe={"usuarios": ids}, ip=ip_do_cliente(request))
    return buscar(con, grupo_id)


@rota.delete("/{grupo_id}", status_code=204)
def excluir(grupo_id: int, request: Request, admin: dict = Depends(administrador),
            con: psycopg.Connection = Depends(dep_conexao)) -> None:
    atual = buscar(con, grupo_id)
    con.execute("DELETE FROM app.grupo WHERE id = %s", (grupo_id,))
    auditoria.registrar(con, "grupo_excluido", usuario_id=admin["id"], objeto_tipo="grupo", objeto_id=grupo_id,
                        detalhe={"nome": atual["nome"]}, ip=ip_do_cliente(request))
