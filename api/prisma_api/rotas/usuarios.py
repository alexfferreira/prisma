from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, Request
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
from pydantic import BaseModel, EmailStr, Field

from .. import auditoria
from ..autenticacao import administrador, ip_do_cliente
from ..banco import dep_conexao
from ..erros import ErroApi, nao_encontrado
from ..seguranca import gerar_hash, senha_provisoria

rota = APIRouter(prefix="/usuarios")

Perfil = Literal["admin", "usuario"]


class Atributos(BaseModel):
    """Atributos usados pelas regras de acesso por linha. O PA aceita mais de um valor."""
    pa: list[str] = Field(default_factory=list)
    area: str | None = None


class UsuarioNovo(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    perfil: Perfil = "usuario"
    atributos: Atributos = Field(default_factory=Atributos)
    grupos: list[int] = Field(default_factory=list)


class UsuarioEdicao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    perfil: Perfil | None = None
    ativo: bool | None = None
    atributos: Atributos | None = None
    grupos: list[int] | None = None


LISTAGEM = """
SELECT u.id, u.nome, u.email, u.perfil, u.ativo, u.atributos, u.deve_trocar_senha, u.criado_em,
       coalesce(json_agg(json_build_object('id', g.id, 'nome', g.nome) ORDER BY g.nome) FILTER (WHERE g.id IS NOT NULL), '[]') AS grupos
  FROM app.usuario u
  LEFT JOIN app.usuario_grupo ug ON ug.usuario_id = u.id
  LEFT JOIN app.grupo g ON g.id = ug.grupo_id
"""


def buscar(con: psycopg.Connection, usuario_id: int) -> dict:
    u = con.execute(LISTAGEM + " WHERE u.id = %s GROUP BY u.id", (usuario_id,)).fetchone()
    if u is None:
        raise nao_encontrado("Usuário")
    return u


def gravar_grupos(con: psycopg.Connection, usuario_id: int, grupos: list[int]) -> None:
    ids = sorted(set(grupos))
    existentes = con.execute("SELECT id FROM app.grupo WHERE id = ANY(%s)", (ids,)).fetchall()
    if len(existentes) != len(ids):
        raise ErroApi(422, "grupo_inexistente", "Um dos grupos informados não existe.")
    con.execute("DELETE FROM app.usuario_grupo WHERE usuario_id = %s", (usuario_id,))
    for gid in ids:
        con.execute("INSERT INTO app.usuario_grupo (usuario_id, grupo_id) VALUES (%s, %s)", (usuario_id, gid))


def exigir_outro_admin(con: psycopg.Connection, usuario_id: int) -> None:
    outros = con.execute("SELECT count(*) AS n FROM app.usuario WHERE perfil = 'admin' AND ativo AND id <> %s", (usuario_id,)).fetchone()
    if outros["n"] == 0:
        raise ErroApi(422, "ultimo_admin", "É preciso manter pelo menos um administrador ativo.")


EMAIL_REPETIDO = ErroApi(409, "email_repetido", "Já existe um usuário com este e-mail.")


@rota.get("")
def listar(_: dict = Depends(administrador), con: psycopg.Connection = Depends(dep_conexao)) -> list[dict]:
    return con.execute(LISTAGEM + " GROUP BY u.id ORDER BY lower(u.nome)").fetchall()


@rota.post("", status_code=201)
def criar(dados: UsuarioNovo, request: Request, admin: dict = Depends(administrador),
          con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    senha = senha_provisoria()
    try:
        novo = con.execute(
            "INSERT INTO app.usuario (nome, email, senha_hash, perfil, atributos) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (dados.nome.strip(), dados.email.lower(), gerar_hash(senha), dados.perfil, Jsonb(dados.atributos.model_dump())),
        ).fetchone()
    except UniqueViolation:
        raise EMAIL_REPETIDO from None
    gravar_grupos(con, novo["id"], dados.grupos)
    auditoria.registrar(con, "usuario_criado", usuario_id=admin["id"], objeto_tipo="usuario", objeto_id=novo["id"],
                        detalhe={"email": dados.email.lower(), "perfil": dados.perfil}, ip=ip_do_cliente(request))
    # A senha provisória aparece uma única vez; o usuário troca no primeiro acesso.
    return {**buscar(con, novo["id"]), "senha_provisoria": senha}


@rota.patch("/{usuario_id}")
def alterar(usuario_id: int, dados: UsuarioEdicao, request: Request, admin: dict = Depends(administrador),
            con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    atual = buscar(con, usuario_id)
    mudancas = dados.model_dump(exclude_unset=True)
    perde_admin = (mudancas.get("perfil") == "usuario" and atual["perfil"] == "admin") or \
                  (mudancas.get("ativo") is False and atual["perfil"] == "admin" and atual["ativo"])
    if perde_admin:
        if usuario_id == admin["id"]:
            raise ErroApi(422, "proprio_acesso", "Você não pode remover o seu próprio acesso de administrador.")
        exigir_outro_admin(con, usuario_id)
    campos, valores = [], []
    for campo in ("nome", "email", "perfil", "ativo"):
        if campo in mudancas and mudancas[campo] is not None:
            campos.append(f"{campo} = %s")
            valores.append(mudancas[campo].lower() if campo == "email" else mudancas[campo])
    if dados.atributos is not None:
        campos.append("atributos = %s")
        valores.append(Jsonb(dados.atributos.model_dump()))
    if campos:
        try:
            con.execute(f"UPDATE app.usuario SET {', '.join(campos)} WHERE id = %s", (*valores, usuario_id))
        except UniqueViolation:
            raise EMAIL_REPETIDO from None
    if dados.grupos is not None:
        gravar_grupos(con, usuario_id, dados.grupos)
    if mudancas.get("ativo") is False:
        con.execute("DELETE FROM app.sessao WHERE usuario_id = %s", (usuario_id,))
    auditoria.registrar(con, "usuario_alterado", usuario_id=admin["id"], objeto_tipo="usuario", objeto_id=usuario_id,
                        detalhe={"campos": sorted(mudancas)}, ip=ip_do_cliente(request))
    return buscar(con, usuario_id)


@rota.post("/{usuario_id}/senha-provisoria")
def redefinir_senha(usuario_id: int, request: Request, admin: dict = Depends(administrador),
                    con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    buscar(con, usuario_id)
    senha = senha_provisoria()
    con.execute(
        """UPDATE app.usuario SET senha_hash = %s, deve_trocar_senha = true, tentativas_falhas = 0, bloqueado_ate = NULL
            WHERE id = %s""",
        (gerar_hash(senha), usuario_id),
    )
    con.execute("DELETE FROM app.sessao WHERE usuario_id = %s", (usuario_id,))
    auditoria.registrar(con, "senha_redefinida", usuario_id=admin["id"], objeto_tipo="usuario", objeto_id=usuario_id,
                        ip=ip_do_cliente(request))
    return {"senha_provisoria": senha}
