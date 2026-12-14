from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PRISMA_", env_file=(".env", "../.env"), extra="ignore")

    nome: str = "Prisma"

    # Três conexões, uma por papel de banco.
    db_dono_url: str = ""      # migrações
    db_rw_url: str             # API: lê e grava o esquema app
    db_consulta_url: str = ""  # consultas de dados: somente leitura no esquema fonte

    cookie_nome: str = "prisma_sessao"
    cookie_seguro: bool = True
    sessao_horas: int = 8

    senha_tamanho_minimo: int = 8
    login_tentativas: int = 5
    login_bloqueio_minutos: int = 15


@lru_cache
def config() -> Config:
    return Config()
