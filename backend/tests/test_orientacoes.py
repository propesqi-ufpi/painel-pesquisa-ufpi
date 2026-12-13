from app.chatbot.busca import Resultado, com_provisorias
from app.chatbot.responder import INSTRUCOES, instrucoes_com
from app import models
from tests.conftest import TestingSessionLocal
from tests.test_biblioteca import ROTA as DOCS, bucket, enviar, pdf  # noqa: F401

ROTA = "/chatbot/orientacoes"


def salvar(client, **corpo):
    r = client.put(ROTA, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()


def trechos_provisorios():
    with TestingSessionLocal() as db:
        return [t.texto for t in db.query(models.DocTrecho).join(
            models.ChatDocumento, models.ChatDocumento.id == models.DocTrecho.documento_id
        ).filter(models.ChatDocumento.tipo == "informacoes")]


def test_salva_versoes_e_publica_as_informacoes(client):
    salvar(client, instrucoes="Responda em tópicos.", informacoes="O atendimento é às 8h.\n\nSala 12.")
    assert trechos_provisorios() == ["O atendimento é às 8h.", "Sala 12."]
    assert client.get(DOCS).json() == []  # não aparece como documento
    salvar(client, instrucoes="Seja breve.", informacoes="")
    assert trechos_provisorios() == []
    dados = client.get(ROTA).json()
    assert dados["instrucoes"] == "Seja breve."
    assert dados["historico"][0]["instrucoes"] == "Responda em tópicos."


def test_limite_de_tamanho(client):
    assert client.put(ROTA, json={"instrucoes": "x" * 2001}).status_code == 422


def test_so_administrador(client_sem_auth):
    assert client_sem_auth.get(ROTA).status_code == 401
    assert client_sem_auth.put(ROTA, json={}).status_code == 401


def test_regras_fixas_vem_primeiro():
    assert instrucoes_com("  ") == INSTRUCOES
    texto = instrucoes_com("Use tópicos.")
    assert texto.startswith(INSTRUCOES) and texto.endswith("Use tópicos.")


def test_informacao_provisoria_tem_lugar_reservado():
    def r(tipo, cobertura, texto):
        return Resultado("d", tipo, None, "u", 1, None, texto, cobertura, 0.1)

    edital = [r("edital", 1.0, str(i)) for i in range(3)]
    nova, fraca = r("informacoes", 0.9, "p"), r("informacoes", 0.2, "f")
    assert com_provisorias([*edital, nova, fraca], edital) == [nova, edital[0], edital[1]]


def test_documento_novo_entra_desativado_e_mostra_o_texto(client, bucket):
    doc = enviar(client, pdf("Prazo de inscricao")).json()
    assert doc["ativo"] is False
    assert "Prazo" in client.get(f"{DOCS}/{doc['id']}/texto").json()[0]["texto"]
