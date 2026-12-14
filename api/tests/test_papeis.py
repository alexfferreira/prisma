"""Garantias do banco: o papel de consulta só enxerga o esquema fonte."""
import psycopg
import pytest
from psycopg.errors import InsufficientPrivilege, ReadOnlySqlTransaction

from prisma_api.config import config


@pytest.fixture
def consulta():
    with psycopg.connect(config().db_consulta_url, autocommit=True) as con:
        yield con


@pytest.fixture
def rw():
    with psycopg.connect(config().db_rw_url, autocommit=True) as con:
        yield con


def test_papel_de_consulta_nao_le_o_esquema_app(consulta):
    with pytest.raises(InsufficientPrivilege):
        consulta.execute("SELECT * FROM app.usuario")
    with pytest.raises(InsufficientPrivilege):
        consulta.execute("SELECT * FROM app.sessao")


def test_papel_de_consulta_le_visoes_mas_nao_as_tabelas_de_dados(rw, consulta):
    rw.execute("CREATE TABLE dados.t_teste (pa text, valor int)")
    rw.execute("INSERT INTO dados.t_teste VALUES ('001', 10), ('003', 20)")
    rw.execute("CREATE VIEW fonte.v_teste WITH (security_barrier) AS SELECT * FROM dados.t_teste WHERE pa = current_setting('app.pa', true)")
    with pytest.raises(InsufficientPrivilege):
        consulta.execute("SELECT * FROM dados.t_teste")
    # Sem o atributo definido, a visão não devolve nada: o padrão é negar.
    assert consulta.execute("SELECT count(*) FROM fonte.v_teste").fetchone()[0] == 0
    with consulta.transaction():
        consulta.execute("SET LOCAL app.pa = '003'")
        assert consulta.execute("SELECT valor FROM fonte.v_teste").fetchall() == [(20,)]


def test_papel_de_consulta_e_somente_leitura(rw, consulta):
    rw.execute("CREATE TABLE dados.t_teste (pa text, valor int)")
    rw.execute("CREATE VIEW fonte.v_teste AS SELECT * FROM dados.t_teste")
    with pytest.raises((InsufficientPrivilege, ReadOnlySqlTransaction)):
        consulta.execute("INSERT INTO fonte.v_teste VALUES ('001', 1)")
    with pytest.raises((InsufficientPrivilege, ReadOnlySqlTransaction)):
        consulta.execute("CREATE TABLE fonte.invasora (x int)")


def test_papel_de_consulta_tem_limite_de_tempo(consulta):
    assert consulta.execute("SHOW statement_timeout").fetchone()[0] == "30s"


def test_auditoria_so_recebe_inclusoes(rw):
    rw.execute("INSERT INTO app.auditoria (acao) VALUES ('teste')")
    with pytest.raises(InsufficientPrivilege):
        rw.execute("DELETE FROM app.auditoria")
    with pytest.raises(InsufficientPrivilege):
        rw.execute("UPDATE app.auditoria SET acao = 'adulterada'")


def test_api_nao_altera_a_estrutura_do_esquema_app(rw):
    with pytest.raises(InsufficientPrivilege):
        rw.execute("CREATE TABLE app.indevida (x int)")
