from datetime import timedelta

import psycopg
from fastapi import Depends, Request

from .banco import dep_conexao
from .config import config
from .erros import ErroApi, nao_autenticado, sem_permissao
from .seguranca import hash_token

CAMPOS_USUARIO = "u.id, u.nome, u.email, u.perfil, u.ativo, u.atributos, u.deve_trocar_senha"


def ip_do_cliente(request: Request) -> str | None:
    encaminhado = request.headers.get("x-forwarded-for")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else None


def usuario_da_sessao(request: Request, con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    """Usuário logado. A sessão é renovada a cada uso e expira por inatividade."""
    token = request.cookies.get(config().cookie_nome)
    if not token:
        raise nao_autenticado()
    usuario = con.execute(
        f"""
        UPDATE app.sessao s
           SET ultimo_uso = now(), expira_em = now() + %s
          FROM app.usuario u
         WHERE s.token_hash = %s AND s.expira_em > now() AND u.id = s.usuario_id AND u.ativo
        RETURNING {CAMPOS_USUARIO}
        """,
        (timedelta(hours=config().sessao_horas), hash_token(token)),
    ).fetchone()
    if usuario is None:
        raise nao_autenticado()
    return usuario


def usuario_atual(usuario: dict = Depends(usuario_da_sessao)) -> dict:
    """Usuário logado e liberado. Quem ainda precisa trocar a senha só acessa as rotas de sessão."""
    if usuario["deve_trocar_senha"]:
        raise ErroApi(403, "trocar_senha", "Defina uma nova senha para continuar.")
    return usuario


def administrador(usuario: dict = Depends(usuario_atual)) -> dict:
    if usuario["perfil"] != "admin":
        raise sem_permissao()
    return usuario
