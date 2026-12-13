from app import models
from app.chatbot import interruptor
from tests.conftest import TestingSessionLocal

ROTA = "/chatbot/interruptor"


def mudar(client, **corpo):
    r = client.patch(ROTA, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()


def limpar():
    with TestingSessionLocal() as db:
        db.query(models.ChatConfiguracao).delete()
        db.query(models.ChatUso).delete()
        db.commit()


def test_nasce_desligado_e_registra_quem_mudou(client):
    limpar()
    assert client.get("/chat/situacao").json() == {
        "disponivel": False, "mensagem": interruptor.MENSAGEM_PADRAO}
    assert client.post("/chat/sessoes").status_code == 503
    mudar(client, ligado=True)
    assert client.get("/chat/situacao").json() == {"disponivel": True, "mensagem": None}
    mudar(client, ligado=False, mensagem="Voltamos na segunda.")
    r = client.post("/chat/sessoes")
    assert r.status_code == 503 and r.json()["detail"] == "Voltamos na segunda."
    dados = client.get(ROTA).json()
    assert dados["ligado"] is False and dados["atualizado_por"]
    assert [v["ligado"] for v in dados["historico"]] == [False, True]
    assert mudar(client, mensagem="  ")["mensagem"] == interruptor.MENSAGEM_PADRAO


def test_teto_diario_desliga_sozinho(client):
    limpar()
    mudar(client, ligado=True, teto_diario=2)
    with TestingSessionLocal() as db:
        assert [interruptor.contar_pergunta(db) for _ in range(3)] == [True, True, False]
    assert client.post("/chat/sessoes").status_code == 503
    dados = client.get(ROTA).json()
    assert dados["perguntas_hoje"] == 2 and dados["ligado"] and not dados["disponivel"]
    assert mudar(client, teto_diario=0)["disponivel"]
    assert client.patch(ROTA, json={"teto_diario": -1}).status_code == 422
    assert client.patch(ROTA, json={"ligado": None}).status_code == 422
    limpar()


def test_so_admin(client_sem_auth):
    assert client_sem_auth.get(ROTA).status_code in (401, 403)
    assert client_sem_auth.patch(ROTA, json={"ligado": True}).status_code in (401, 403)
