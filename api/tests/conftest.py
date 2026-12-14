"""Os testes rodam contra um Postgres real, em um banco exclusivo (prisma_teste).

Usam as mesmas variáveis do .env (PRISMA_DB_DONO_URL, PRISMA_DB_RW_URL e PRISMA_DB_CONSULTA_URL),
trocando apenas o nome do banco. O banco de desenvolvimento nunca é tocado.
"""
import os

from psycopg.conninfo import conninfo_to_dict, make_conninfo

from prisma_api.config import Config, config

SUFIXO = "_teste"


def _url_de_teste(url: str) -> str:
    """Mesma conexão, mas no banco de testes: prisma -> prisma_teste."""
    banco = conninfo_to_dict(url).get("dbname") or ""
    return url if banco.endswith(SUFIXO) else make_conninfo(url, dbname=banco + SUFIXO)


# Os testes NUNCA usam o banco de desenvolvimento. As três conexões do .env são
# redirecionadas para o banco com sufixo _teste antes de a aplicação ser carregada.
_original = Config()
for _variavel, _url in (("PRISMA_DB_DONO_URL", _original.db_dono_url), ("PRISMA_DB_RW_URL", _original.db_rw_url),
                        ("PRISMA_DB_CONSULTA_URL", _original.db_consulta_url)):
    os.environ[_variavel] = _url_de_teste(_url)
os.environ["PRISMA_COOKIE_SEGURO"] = "false"
config.cache_clear()

import psycopg
import pytest
from fastapi.testclient import TestClient

from prisma_api.banco import fechar_pools
from prisma_api.main import app
from prisma_api.migrar import migrar
from prisma_api.seguranca import gerar_hash

SENHA = "senha-de-teste-1"


def _limpar() -> None:
    with psycopg.connect(config().db_dono_url, autocommit=True) as con:
        # Trava de segurança: só apaga dados em um banco cujo nome termina em _teste.
        banco = con.execute("SELECT current_database()").fetchone()[0]
        if not banco.endswith(SUFIXO):
            pytest.exit(f"Os testes só rodam em um banco terminado em {SUFIXO}; a conexão aponta para '{banco}'.", returncode=2)
        con.execute("TRUNCATE app.usuario, app.grupo, app.sessao, app.auditoria RESTART IDENTITY CASCADE")
        con.execute("DROP VIEW IF EXISTS fonte.v_teste")
        con.execute("DROP TABLE IF EXISTS dados.t_teste")


@pytest.fixture(scope="session", autouse=True)
def banco_migrado():
    try:
        migrar()
    except psycopg.OperationalError as erro:
        pytest.exit("Não foi possível conectar ao banco de testes. Crie-o com infra/banco/01_banco_teste.sql "
                    f"(veja o README).\n{erro}", returncode=2)
    yield
    fechar_pools()


@pytest.fixture(autouse=True)
def banco_limpo(banco_migrado):
    _limpar()
    yield
    # Limpa também ao final, para não sobrar usuário de teste com senha conhecida.
    _limpar()


@pytest.fixture
def dono():
    with psycopg.connect(config().db_dono_url, autocommit=True) as con:
        yield con


def criar_usuario(email: str, perfil: str = "usuario", *, trocar: bool = False, ativo: bool = True, nome: str = "Pessoa Teste") -> int:
    with psycopg.connect(config().db_dono_url, autocommit=True) as con:
        return con.execute(
            "INSERT INTO app.usuario (nome, email, senha_hash, perfil, deve_trocar_senha, ativo) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (nome, email, gerar_hash(SENHA), perfil, trocar, ativo),
        ).fetchone()[0]


def entrar(email: str, senha: str = SENHA) -> TestClient:
    cliente = TestClient(app)
    resposta = cliente.post("/api/sessao", json={"email": email, "senha": senha})
    assert resposta.status_code == 200, resposta.text
    return cliente


@pytest.fixture
def anonimo() -> TestClient:
    return TestClient(app)


@pytest.fixture
def admin() -> TestClient:
    criar_usuario("admin@empresa.com.br", "admin", nome="Admin Teste")
    return entrar("admin@empresa.com.br")
