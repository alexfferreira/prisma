from conftest import SENHA, criar_usuario, entrar


def codigo(resposta) -> str:
    return resposta.json()["erro"]["codigo"]


def test_login_cria_sessao_e_devolve_o_usuario(anonimo):
    criar_usuario("ana@empresa.com.br")
    resposta = anonimo.post("/api/sessao", json={"email": "ANA@empresa.com.br", "senha": SENHA})
    assert resposta.status_code == 200
    assert resposta.json()["email"] == "ana@empresa.com.br"
    assert "senha_hash" not in resposta.json()
    assert "httponly" in resposta.headers["set-cookie"].lower()
    assert anonimo.get("/api/eu").json()["nome"] == "Pessoa Teste"


def test_sem_sessao_responde_401(anonimo):
    assert anonimo.get("/api/eu").status_code == 401
    assert anonimo.get("/api/usuarios").status_code == 401


def test_senha_errada_e_email_inexistente_dao_a_mesma_resposta(anonimo):
    criar_usuario("ana@empresa.com.br")
    errada = anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": "outra-senha"})
    inexistente = anonimo.post("/api/sessao", json={"email": "ninguem@empresa.com.br", "senha": SENHA})
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json()


def test_bloqueia_por_15_minutos_apos_5_tentativas(anonimo, dono):
    criar_usuario("ana@empresa.com.br")
    for _ in range(5):
        assert anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": "errada"}).status_code == 401
    # Mesmo com a senha certa, o acesso fica bloqueado.
    bloqueada = anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": SENHA})
    assert bloqueada.status_code == 429 and codigo(bloqueada) == "login_bloqueado"
    minutos = dono.execute("SELECT extract(epoch FROM bloqueado_ate - now()) / 60 FROM app.usuario").fetchone()[0]
    assert 14 < minutos <= 15
    # Passado o prazo, entra normalmente.
    dono.execute("UPDATE app.usuario SET bloqueado_ate = now() - interval '1 second'")
    assert anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": SENHA}).status_code == 200


def test_login_certo_zera_a_contagem_de_falhas(anonimo, dono):
    criar_usuario("ana@empresa.com.br")
    for _ in range(4):
        anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": "errada"})
    assert anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": SENHA}).status_code == 200
    assert dono.execute("SELECT tentativas_falhas FROM app.usuario").fetchone()[0] == 0


def test_usuario_inativo_nao_entra(anonimo):
    criar_usuario("ana@empresa.com.br", ativo=False)
    assert anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": SENHA}).status_code == 401


def test_primeiro_acesso_exige_troca_de_senha():
    criar_usuario("novo@empresa.com.br", "admin", trocar=True)
    cliente = entrar("novo@empresa.com.br")
    assert cliente.get("/api/eu").json()["deve_trocar_senha"] is True
    barrado = cliente.get("/api/usuarios")
    assert barrado.status_code == 403 and codigo(barrado) == "trocar_senha"

    curta = cliente.post("/api/eu/senha", json={"senha_atual": SENHA, "nova_senha": "1234567"})
    assert curta.status_code == 422 and codigo(curta) == "senha_fraca"
    repetida = cliente.post("/api/eu/senha", json={"senha_atual": SENHA, "nova_senha": SENHA})
    assert codigo(repetida) == "senha_repetida"
    atual_errada = cliente.post("/api/eu/senha", json={"senha_atual": "nao-e-essa", "nova_senha": "nova-senha-8"})
    assert codigo(atual_errada) == "senha_atual_incorreta"

    assert cliente.post("/api/eu/senha", json={"senha_atual": SENHA, "nova_senha": "12345678"}).status_code == 204
    assert cliente.get("/api/usuarios").status_code == 200
    assert entrar("novo@empresa.com.br", "12345678").get("/api/eu").json()["deve_trocar_senha"] is False


def test_sair_encerra_a_sessao():
    criar_usuario("ana@empresa.com.br")
    cliente = entrar("ana@empresa.com.br")
    assert cliente.delete("/api/sessao").status_code == 204
    assert cliente.get("/api/eu").status_code == 401


def test_sessao_expirada_nao_vale(dono):
    criar_usuario("ana@empresa.com.br")
    cliente = entrar("ana@empresa.com.br")
    dono.execute("UPDATE app.sessao SET expira_em = now() - interval '1 minute'")
    assert cliente.get("/api/eu").status_code == 401


def test_login_e_falhas_ficam_na_auditoria(anonimo, dono):
    criar_usuario("ana@empresa.com.br")
    anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": "errada"})
    anonimo.post("/api/sessao", json={"email": "ana@empresa.com.br", "senha": SENHA})
    acoes = [linha[0] for linha in dono.execute("SELECT acao FROM app.auditoria ORDER BY id")]
    assert acoes == ["login_falhou", "login"]
