from conftest import criar_usuario, entrar


def codigo(resposta) -> str:
    return resposta.json()["erro"]["codigo"]


def test_usuario_comum_nao_acessa_a_administracao():
    criar_usuario("ana@empresa.com.br")
    cliente = entrar("ana@empresa.com.br")
    assert cliente.get("/api/usuarios").status_code == 403
    assert cliente.get("/api/grupos").status_code == 403
    assert cliente.post("/api/grupos", json={"nome": "Qualquer"}).status_code == 403


def test_admin_cria_usuario_que_entra_e_troca_a_senha(admin):
    """Critério de aceite do marco 1."""
    grupo = admin.post("/api/grupos", json={"nome": "Crédito"}).json()
    criado = admin.post("/api/usuarios", json={
        "nome": "Bruno Costa", "email": "Bruno.Costa@empresa.com.br",
        "atributos": {"pa": ["001", "003"], "area": "Crédito"}, "grupos": [grupo["id"]],
    })
    assert criado.status_code == 201, criado.text
    novo = criado.json()
    assert novo["email"] == "bruno.costa@empresa.com.br"
    assert novo["atributos"] == {"pa": ["001", "003"], "area": "Crédito"}
    assert novo["grupos"] == [{"id": grupo["id"], "nome": "Crédito"}]
    assert len(novo["senha_provisoria"]) >= 8

    bruno = entrar("bruno.costa@empresa.com.br", novo["senha_provisoria"])
    assert bruno.get("/api/eu").json()["deve_trocar_senha"] is True
    assert bruno.post("/api/eu/senha", json={"senha_atual": novo["senha_provisoria"], "nova_senha": "minha-senha-nova"}).status_code == 204
    eu = bruno.get("/api/eu").json()
    assert eu["deve_trocar_senha"] is False and eu["acesso_total"] is False
    # A senha provisória não aparece na listagem.
    assert all("senha_provisoria" not in u and "senha_hash" not in u for u in admin.get("/api/usuarios").json())


def test_email_repetido_e_dados_invalidos(admin):
    dados = {"nome": "Ana Lima", "email": "ana@empresa.com.br"}
    assert admin.post("/api/usuarios", json=dados).status_code == 201
    repetido = admin.post("/api/usuarios", json={**dados, "email": "ANA@empresa.com.br"})
    assert repetido.status_code == 409 and codigo(repetido) == "email_repetido"
    invalido = admin.post("/api/usuarios", json={"nome": "A", "email": "nao-e-email"})
    assert invalido.status_code == 422 and codigo(invalido) == "validacao"
    assert admin.post("/api/usuarios", json={**dados, "email": "x@empresa.com.br", "grupos": [999]}).status_code == 422


def test_sempre_resta_um_administrador_ativo(admin):
    eu = admin.get("/api/eu").json()
    proprio = admin.patch(f"/api/usuarios/{eu['id']}", json={"perfil": "usuario"})
    assert proprio.status_code == 422 and codigo(proprio) == "proprio_acesso"
    assert codigo(admin.patch(f"/api/usuarios/{eu['id']}", json={"ativo": False})) == "proprio_acesso"

    outro = criar_usuario("outro@empresa.com.br", "admin")
    segundo = entrar("outro@empresa.com.br")
    assert segundo.patch(f"/api/usuarios/{eu['id']}", json={"perfil": "usuario"}).status_code == 200
    unico = segundo.patch(f"/api/usuarios/{outro}", json={"ativo": False})
    assert unico.status_code == 422


def test_desativar_usuario_encerra_as_sessoes_dele(admin):
    uid = criar_usuario("ana@empresa.com.br")
    ana = entrar("ana@empresa.com.br")
    assert admin.patch(f"/api/usuarios/{uid}", json={"ativo": False}).json()["ativo"] is False
    assert ana.get("/api/eu").status_code == 401


def test_redefinir_senha_gera_provisoria_e_derruba_sessoes(admin):
    uid = criar_usuario("ana@empresa.com.br")
    ana = entrar("ana@empresa.com.br")
    nova = admin.post(f"/api/usuarios/{uid}/senha-provisoria").json()["senha_provisoria"]
    assert ana.get("/api/eu").status_code == 401
    assert entrar("ana@empresa.com.br", nova).get("/api/eu").json()["deve_trocar_senha"] is True


def test_grupo_com_acesso_total_aparece_no_perfil_e_na_auditoria(admin, dono):
    uid = criar_usuario("carla@empresa.com.br")
    grupo = admin.post("/api/grupos", json={"nome": "Diretoria"}).json()
    assert grupo["acesso_total"] is False
    assert admin.put(f"/api/grupos/{grupo['id']}/membros", json={"usuarios": [uid]}).json()["membros"] == [uid]
    carla = entrar("carla@empresa.com.br")
    assert carla.get("/api/eu").json()["acesso_total"] is False

    assert admin.patch(f"/api/grupos/{grupo['id']}", json={"acesso_total": True}).json()["acesso_total"] is True
    assert carla.get("/api/eu").json()["acesso_total"] is True
    detalhe = dono.execute("SELECT detalhe FROM app.auditoria WHERE acao = 'grupo_alterado'").fetchone()[0]
    assert detalhe == {"acesso_total_antes": False, "acesso_total_depois": True}

    assert codigo(admin.post("/api/grupos", json={"nome": "diretoria"})) == "grupo_repetido"
    assert admin.delete(f"/api/grupos/{grupo['id']}").status_code == 204
    assert carla.get("/api/eu").json()["grupos"] == []


def test_administrador_tem_acesso_total(admin):
    assert admin.get("/api/eu").json()["acesso_total"] is True
