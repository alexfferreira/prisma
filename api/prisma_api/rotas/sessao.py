from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

import psycopg

from .. import auditoria
from ..autenticacao import CAMPOS_USUARIO, ip_do_cliente, usuario_da_sessao
from ..banco import conexao, dep_conexao
from ..config import config
from ..erros import ErroApi
from ..seguranca import conferir_senha, gerar_hash, hash_token, novo_token

rota = APIRouter()

CREDENCIAIS_INVALIDAS = ErroApi(401, "credenciais_invalidas", "E-mail ou senha incorretos.")


class Entrada(BaseModel):
    email: str
    senha: str


class TrocaDeSenha(BaseModel):
    senha_atual: str
    nova_senha: str


def validar_nova_senha(senha: str) -> None:
    minimo = config().senha_tamanho_minimo
    if len(senha) < minimo:
        raise ErroApi(422, "senha_fraca", f"A senha precisa ter pelo menos {minimo} caracteres.")


def perfil_completo(con: psycopg.Connection, usuario: dict) -> dict:
    grupos = con.execute(
        """SELECT g.id, g.nome, g.acesso_total FROM app.grupo g
             JOIN app.usuario_grupo ug ON ug.grupo_id = g.id WHERE ug.usuario_id = %s ORDER BY g.nome""",
        (usuario["id"],),
    ).fetchall()
    return {
        **usuario,
        "grupos": [{"id": g["id"], "nome": g["nome"]} for g in grupos],
        # Administradores e membros de grupos com acesso total não sofrem regra de linha.
        "acesso_total": usuario["perfil"] == "admin" or any(g["acesso_total"] for g in grupos),
    }


@rota.get("/config")
def configuracao_publica() -> dict:
    return {"nome": config().nome, "senha_tamanho_minimo": config().senha_tamanho_minimo}


@rota.post("/sessao")
def entrar(dados: Entrada, request: Request, response: Response) -> dict:
    cfg = config()
    ip = ip_do_cliente(request)
    erro: ErroApi | None = None
    # A contagem de tentativas precisa ser gravada mesmo quando o login falha,
    # por isso o erro só é lançado depois de a transação ser confirmada.
    with conexao() as con:
        u = con.execute(
            f"""SELECT {CAMPOS_USUARIO}, u.senha_hash, u.tentativas_falhas, u.bloqueado_ate
                  FROM app.usuario u WHERE lower(u.email) = lower(%s) FOR UPDATE""",
            (dados.email.strip(),),
        ).fetchone()
        agora = datetime.now(timezone.utc)
        if u is not None and u["bloqueado_ate"] and u["bloqueado_ate"] > agora:
            minutos = max(1, round((u["bloqueado_ate"] - agora).total_seconds() / 60))
            erro = ErroApi(429, "login_bloqueado", f"Muitas tentativas. Tente de novo em {minutos} min.")
        elif not conferir_senha(u["senha_hash"] if u else None, dados.senha) or not u["ativo"]:
            erro = CREDENCIAIS_INVALIDAS
            if u is not None and u["ativo"]:
                falhas = u["tentativas_falhas"] + 1
                bloquear = falhas >= cfg.login_tentativas
                con.execute(
                    "UPDATE app.usuario SET tentativas_falhas = %s, bloqueado_ate = %s WHERE id = %s",
                    (0 if bloquear else falhas, agora + timedelta(minutes=cfg.login_bloqueio_minutos) if bloquear else None, u["id"]),
                )
                auditoria.registrar(con, "login_bloqueado" if bloquear else "login_falhou", usuario_id=u["id"], ip=ip)
        else:
            token = novo_token()
            con.execute("UPDATE app.usuario SET tentativas_falhas = 0, bloqueado_ate = NULL WHERE id = %s", (u["id"],))
            con.execute(
                "INSERT INTO app.sessao (token_hash, usuario_id, expira_em) VALUES (%s, %s, now() + %s)",
                (hash_token(token), u["id"], timedelta(hours=cfg.sessao_horas)),
            )
            auditoria.registrar(con, "login", usuario_id=u["id"], ip=ip)
            response.set_cookie(cfg.cookie_nome, token, httponly=True, secure=cfg.cookie_seguro, samesite="lax", path="/")
            publico = {k: u[k] for k in ("id", "nome", "email", "perfil", "ativo", "atributos", "deve_trocar_senha")}
            return perfil_completo(con, publico)
    raise erro


@rota.delete("/sessao", status_code=204)
def sair(request: Request, response: Response, con: psycopg.Connection = Depends(dep_conexao)) -> None:
    token = request.cookies.get(config().cookie_nome)
    if token:
        linha = con.execute("DELETE FROM app.sessao WHERE token_hash = %s RETURNING usuario_id", (hash_token(token),)).fetchone()
        if linha:
            auditoria.registrar(con, "logout", usuario_id=linha["usuario_id"], ip=ip_do_cliente(request))
    response.delete_cookie(config().cookie_nome, path="/")


@rota.get("/eu")
def eu(usuario: dict = Depends(usuario_da_sessao), con: psycopg.Connection = Depends(dep_conexao)) -> dict:
    return perfil_completo(con, usuario)


@rota.post("/eu/senha", status_code=204)
def trocar_senha(dados: TrocaDeSenha, request: Request, usuario: dict = Depends(usuario_da_sessao),
                 con: psycopg.Connection = Depends(dep_conexao)) -> None:
    atual = con.execute("SELECT senha_hash FROM app.usuario WHERE id = %s", (usuario["id"],)).fetchone()
    if not conferir_senha(atual["senha_hash"], dados.senha_atual):
        raise ErroApi(422, "senha_atual_incorreta", "A senha atual não confere.")
    validar_nova_senha(dados.nova_senha)
    if dados.nova_senha == dados.senha_atual:
        raise ErroApi(422, "senha_repetida", "A nova senha precisa ser diferente da atual.")
    con.execute("UPDATE app.usuario SET senha_hash = %s, deve_trocar_senha = false WHERE id = %s",
                (gerar_hash(dados.nova_senha), usuario["id"]))
    # Encerra as outras sessões do usuário; a atual continua.
    token = request.cookies.get(config().cookie_nome, "")
    con.execute("DELETE FROM app.sessao WHERE usuario_id = %s AND token_hash <> %s", (usuario["id"], hash_token(token)))
    auditoria.registrar(con, "senha_trocada", usuario_id=usuario["id"], ip=ip_do_cliente(request))
