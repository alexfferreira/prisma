from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ErroApi(Exception):
    """Erro com formato único: código, mensagem para o usuário e detalhe técnico."""

    def __init__(self, status: int, codigo: str, mensagem: str, detalhe: object = None):
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem
        self.detalhe = detalhe


def corpo(codigo: str, mensagem: str, detalhe: object = None) -> dict:
    return {"erro": {"codigo": codigo, "mensagem": mensagem, "detalhe": detalhe}}


async def tratar_erro_api(_: Request, exc: ErroApi) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=corpo(exc.codigo, exc.mensagem, exc.detalhe))


async def tratar_validacao(_: Request, exc: RequestValidationError) -> JSONResponse:
    detalhe = [{"campo": ".".join(str(p) for p in e["loc"][1:]), "problema": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content=corpo("validacao", "Confira os campos informados.", detalhe))


def nao_autenticado() -> ErroApi:
    return ErroApi(401, "nao_autenticado", "Sua sessão expirou. Entre novamente.")


def sem_permissao() -> ErroApi:
    return ErroApi(403, "sem_permissao", "Você não tem permissão para esta ação.")


def nao_encontrado(o_que: str = "Registro") -> ErroApi:
    return ErroApi(404, "nao_encontrado", f"{o_que} não encontrado.")
