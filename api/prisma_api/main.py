from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError

from .banco import conexao, fechar_pools
from .erros import ErroApi, tratar_erro_api, tratar_validacao
from .rotas import grupos, sessao, usuarios


@asynccontextmanager
async def ciclo(_: FastAPI):
    yield
    fechar_pools()


def criar_app() -> FastAPI:
    app = FastAPI(title="Prisma", lifespan=ciclo, docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.add_exception_handler(ErroApi, tratar_erro_api)
    app.add_exception_handler(RequestValidationError, tratar_validacao)

    api = APIRouter(prefix="/api")

    @api.get("/saude")
    def saude() -> dict:
        with conexao() as con:
            con.execute("SELECT 1")
        return {"situacao": "ok"}

    api.include_router(sessao.rota)
    api.include_router(usuarios.rota)
    api.include_router(grupos.rota)
    app.include_router(api)
    return app


app = criar_app()
