def test_login_usuario_invalido_retorna_401(client):
    r = client.post("/auth/login", json={"username": "usuario_errado", "password": "senha_errada"})
    assert r.status_code == 401


def test_login_campos_obrigatorios(client):
    r = client.post("/auth/login", json={})
    assert r.status_code == 422


def test_me_sem_token_retorna_401(client_sem_auth):
    r = client_sem_auth.get("/auth/me")
    assert r.status_code == 401


def test_me_com_auth_retorna_username(client):
    r = client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["username"] == "admin"


def _como(usuario):
    from app.dependencies import verificar_autenticacao
    from app.main import app

    app.dependency_overrides[verificar_autenticacao] = lambda: {"sub": usuario}


def test_cadastro_sem_login_retorna_401(client_sem_auth):
    r = client_sem_auth.post(
        "/auth/cadastro", json={"username": "intruso", "password": "senha123"}
    )
    assert r.status_code == 401


def test_cadastro_por_usuario_comum_retorna_403(client):
    _como("leitor")
    try:
        r = client.post("/auth/cadastro", json={"username": "outro", "password": "senha123"})
    finally:
        _como("admin")
    assert r.status_code == 403


def test_admin_cadastra_e_a_conta_entra(client):
    r = client.post("/auth/cadastro", json={"username": " nova.conta ", "password": "senha123"})
    assert r.status_code == 201
    r = client.post("/auth/login", json={"username": "nova.conta", "password": "senha123"})
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_me_informa_se_e_admin(client):
    assert client.get("/auth/me").json()["admin"] is True
    _como("leitor")
    try:
        assert client.get("/auth/me").json()["admin"] is False
    finally:
        _como("admin")
