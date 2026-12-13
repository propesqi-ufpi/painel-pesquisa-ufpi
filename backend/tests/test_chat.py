import asyncio
import json

import pytest

from app import models
from app.chatbot import interruptor
from app.chatbot.busca import Resultado
from app.chatbot.fluxo import conferir_citacoes, reescrever
from app.chatbot.gerador import Geracao
from app.chatbot.responder import ENCAMINHAMENTO
from app.main import app
from app.routers import chat
from tests.conftest import TestingSessionLocal

TRECHO = Resultado("Edital PIBITI", "edital", None, "https://exemplo/e.pdf", 3, None,
                   "As inscrições vão até 04/05.", 0.9, 0.1)


class Falso:
    def __init__(self, *pedacos, erro=False):
        self.pedacos, self.erro, self.mensagens = pedacos, erro, []

    async def transmitir(self, instrucoes, mensagem):
        self.mensagens.append(mensagem)
        for p in self.pedacos:
            yield p
        if self.erro:
            raise RuntimeError("senha do banco: 123")
        yield Geracao("", 10, 5)


@pytest.fixture
def assistente(client):
    with TestingSessionLocal() as db:
        db.query(models.ChatUso).delete()
        interruptor.alterar(db, "teste", ligado=True, teto_diario=0)
        db.commit()
    consultas = []
    cenario = {"gerador": Falso("Até ", "04/05 [1]", " [9]."), "achados": [TRECHO]}

    def buscador(consulta):
        consultas.append(consulta)
        return cenario["achados"]

    app.dependency_overrides[chat.get_fabrica] = lambda: TestingSessionLocal
    app.dependency_overrides[chat.get_gerador] = lambda: cenario["gerador"]
    app.dependency_overrides[chat.get_buscador] = lambda: lambda c: buscador(c)
    cenario["consultas"] = consultas
    yield cenario
    for dep in (chat.get_fabrica, chat.get_gerador, chat.get_buscador):
        del app.dependency_overrides[dep]


def nova(client):
    return client.post("/chat/sessoes").json()["id"]


def perguntar(client, sessao, texto):
    r = client.post(f"/chat/sessoes/{sessao}/mensagens", json={"texto": texto})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["x-accel-buffering"] == "no"
    linhas = [l[6:] for l in r.text.split("\n") if l.startswith("data: ")]
    assert linhas[-1] == "[DONE]"
    return [json.loads(l) for l in linhas[:-1]]


def test_resposta_em_eventos_e_no_historico(client, assistente):
    sessao = nova(client)
    eventos = perguntar(client, sessao, "Até quando vai a inscrição do PIBITI?")
    assert [e["type"] for e in eventos] == [
        "stage", "sources", "stage", "token", "token", "token", "message"]
    assert [e["content"] for e in eventos if e["type"] == "stage"] == ["buscando", "gerando"]
    assert eventos[1]["content"][0]["documento"] == "Edital PIBITI"
    final = eventos[-1]["content"]
    assert final["texto"] == "Até 04/05 [1]."  # a citação [9] não existe
    assert final["fontes"] == [{"n": 1, "documento": "Edital PIBITI", "pagina": 3,
                                "url": "https://exemplo/e.pdf", "citada": True}]
    conversa = client.get(f"/chat/sessoes/{sessao}").json()
    assert conversa["titulo"] == "Até quando vai a inscrição do PIBITI?"
    assert [m["papel"] for m in conversa["mensagens"]] == ["usuario", "assistente"]


def test_continuacao_usa_a_pergunta_anterior(client, assistente):
    sessao = nova(client)
    perguntar(client, sessao, "Até quando vai a inscrição do PIBITI?")
    perguntar(client, sessao, "E no PIBIC?")
    consulta = assistente["consultas"][-1]
    assert "inscrição" in consulta and "PIBIC" in consulta and "PIBITI" not in consulta
    assert "CONVERSA ANTERIOR" in assistente["gerador"].mensagens[-1]


def test_sem_trecho_nao_chama_o_modelo(client, assistente):
    assistente["achados"] = []
    eventos = perguntar(client, nova(client), "Qual a capital da França?")
    assert [e["type"] for e in eventos] == ["stage", "message"]
    assert eventos[-1]["content"]["texto"] == ENCAMINHAMENTO
    assert not assistente["gerador"].mensagens


def test_nao_encontrado_nao_vaza_no_fluxo(client, assistente):
    assistente["gerador"] = Falso("NAO_", "ENCONTR", "ADO")
    eventos = perguntar(client, nova(client), "Qual o valor da bolsa?")
    assert "token" not in [e["type"] for e in eventos]
    assert eventos[-1]["content"]["encaminhada"] and not eventos[-1]["content"]["fontes"]


def test_erro_interno_nao_vaza(client, assistente):
    assistente["gerador"] = Falso("Começo", erro=True)
    sessao = nova(client)
    eventos = perguntar(client, sessao, "Qual o valor da bolsa?")
    assert eventos[-1] == {"type": "error", "content": chat.FALHA}
    assert "senha" not in json.dumps(eventos)
    assert [m["papel"] for m in client.get(f"/chat/sessoes/{sessao}").json()["mensagens"]] == ["usuario"]


def test_nova_tentativa_nao_duplica_a_pergunta(client, assistente):
    sessao = nova(client)
    assistente["gerador"] = Falso("Começo", erro=True)
    perguntar(client, sessao, "Qual o valor da bolsa?")
    assistente["gerador"] = Falso("R$ 700 [1].")
    perguntar(client, sessao, "Qual o valor da bolsa?")
    mensagens = client.get(f"/chat/sessoes/{sessao}").json()["mensagens"]
    assert [m["papel"] for m in mensagens] == ["usuario", "assistente"]


def test_renomear(client, assistente):
    sessao = nova(client)
    r = client.patch(f"/chat/sessoes/{sessao}", json={"titulo": "  Bolsas  "})
    assert r.json() == {"id": sessao, "titulo": "Bolsas"}
    perguntar(client, sessao, "Qual o valor da bolsa?")
    assert client.get(f"/chat/sessoes/{sessao}").json()["titulo"] == "Bolsas"
    for ruim in ("   ", "", "x" * 81):
        assert client.patch(f"/chat/sessoes/{sessao}", json={"titulo": ruim}).status_code == 422
    assert client.patch("/chat/sessoes/nao-existe", json={"titulo": "a"}).status_code == 404


def test_avaliar_e_apagar(client, assistente):
    sessao = nova(client)
    mensagem = perguntar(client, sessao, "Qual o prazo?")[-1]["content"]["id"]
    rota = f"/chat/sessoes/{sessao}/mensagens/{mensagem}/avaliacao"
    assert client.put(rota, json={"nota": -1}).status_code == 204
    assert client.get(f"/chat/sessoes/{sessao}").json()["mensagens"][-1]["avaliacao"] == -1
    assert client.put(rota.replace(sessao, nova(client)), json={"nota": 1}).status_code == 404
    assert client.delete(f"/chat/sessoes/{sessao}").status_code == 204
    assert client.get(f"/chat/sessoes/{sessao}").status_code == 404


def test_teto_atingido_nao_chama_o_modelo(client, assistente):
    sessao = nova(client)
    with TestingSessionLocal() as db:
        interruptor.alterar(db, "teste", teto_diario=1)
        db.commit()
    perguntar(client, sessao, "Qual o prazo?")
    r = client.post(f"/chat/sessoes/{sessao}/mensagens", json={"texto": "E o valor?"})
    assert r.status_code == 503 and r.json()["detail"] == interruptor.MENSAGEM_PADRAO
    assert len(assistente["gerador"].mensagens) == 1
    assert len(client.get(f"/chat/sessoes/{sessao}").json()["mensagens"]) == 2


def test_fechar_a_pagina_cancela_a_geracao(monkeypatch):
    estado = {"cancelada": False}

    class Demorado:
        async def astream(self, *args, **kwargs):
            try:
                yield {"type": "custom", "ns": (), "data": ("token", "a")}
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                estado["cancelada"] = True
                raise

    async def cenario():
        fluxo = chat._transmitir(Demorado(), {}, TestingSessionLocal, "x")
        await fluxo.__anext__()
        assert (await fluxo.__anext__()) == ": vivo\n\n"
        await fluxo.aclose()
        await asyncio.sleep(0.05)

    monkeypatch.setattr(chat, "INTERVALO_VIVO", 0.01)
    asyncio.run(cenario())
    assert estado["cancelada"] and chat._ocupadas == 0


def test_avisa_quando_vai_esperar_na_fila():
    async def cenario():
        avisos = []
        async with chat._vaga(lambda: avisos.append("primeira")):
            async def outra():
                async with chat._vaga(lambda: avisos.append("segunda")):
                    pass

            tarefa = asyncio.create_task(outra())
            await asyncio.sleep(0.05)
            assert not tarefa.done() and avisos == ["segunda"]
        await tarefa

    asyncio.run(cenario())
    assert chat._ocupadas == 0


def test_reescrever_e_citacoes():
    assert reescrever("Qual o prazo?", []) == "Qual o prazo?"
    historico = [{"consulta": "afastamento de orientador"}]
    nova_pergunta = "Quais documentos preciso anexar para cadastrar um projeto de pesquisa?"
    assert reescrever(nova_pergunta, historico) == nova_pergunta
    completa = "Até quando vai a inscrição do PIBITI 2026?"
    assert reescrever(completa, historico) == completa
    assert reescrever("Qual o valor?", historico) == "afastamento de orientador Qual o valor?"
    texto, fontes = conferir_citacoes("Sem citação [7].", [TRECHO])
    assert texto == "Sem citação." and fontes[0]["citada"] is False
