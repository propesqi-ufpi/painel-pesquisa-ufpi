from app.chatbot.busca import Resultado, programas_fora, termos_da
from app.chatbot.gerador import Geracao
from app.chatbot.ingestao import dividir
from app.chatbot.responder import ENCAMINHAMENTO, responder


class GeradorFalso:
    def __init__(self, texto="Sim [1]."):
        self.texto, self.chamadas = texto, 0

    def gerar(self, instrucoes, mensagem):
        self.chamadas += 1
        return Geracao(self.texto)


def trecho(cobertura):
    return Resultado("Edital X", "edital", None, "http://x", 1, None, "texto", cobertura, 0.1)


def test_sem_trecho_relevante_encaminha_sem_chamar_o_modelo():
    gerador = GeradorFalso()
    resposta = responder("cardápio?", [trecho(0.1)], gerador)
    assert resposta.encaminhada and resposta.texto == ENCAMINHAMENTO
    assert gerador.chamadas == 0


def test_modelo_que_nao_acha_a_resposta_tambem_encaminha():
    resposta = responder("valor?", [trecho(1.0)], GeradorFalso("NAO_ENCONTRADO"))
    assert resposta.encaminhada and resposta.texto == ENCAMINHAMENTO


def test_com_trecho_relevante_responde():
    resposta = responder("pode?", [trecho(1.0), trecho(0.1)], GeradorFalso())
    assert not resposta.encaminhada
    assert len(resposta.fontes) == 1


def test_programa_citado_exclui_os_outros_editais():
    assert programas_fora("inscrições do PIBITI") == ["pibic-em", "pibic"]
    assert programas_fora("bolsa do PIBIC-EM") == ["pibiti", "pibic"]
    assert programas_fora("acumular bolsa") == []


def test_palavras_de_conversa_saem_dos_termos():
    assert termos_da("Até quando iam as inscrições do PIBITI 2026/2027?").split() == ["as", "inscrições", "do", "?", "cronograma"]


def test_dividir_mantem_pagina_e_secao_e_sobrepoe():
    pagina = "3. DOS REQUISITOS\n" + "\n".join(f"item {i} " + "x" * 90 for i in range(20))
    trechos = dividir([pagina, "continua aqui"])
    assert [t.pagina for t in trechos][-1] == 2
    assert all(t.secao == "3. DOS REQUISITOS" for t in trechos)
    assert all(len(t.texto) <= 900 for t in trechos)
    assert trechos[0].texto.splitlines()[-1] == trechos[1].texto.splitlines()[0]


def test_pergunta_de_prazo_reserva_lugar_para_aditivos():
    from app.chatbot.busca import Resultado, com_aditivos, termos_da

    def r(tipo, data, cobertura, nota):
        return Resultado(f"{tipo} {data}", tipo, data, "u", 1, None, "t", cobertura, nota)

    edital = [r("edital", "2026-03-01", 1.0, 0.9 - i / 10) for i in range(4)]
    antigo, novo = r("aditivo", "2026-04-01", 1.0, 0.1), r("aditivo", "2026-04-27", 1.0, 0.1)
    fraco = r("aditivo", "2026-05-20", 0.5, 0.5)
    assert com_aditivos([*edital, antigo, novo, fraco], k=4, vagas=2) == [novo, antigo, edital[0], edital[1]]
    assert termos_da("Qual o prazo do edital?").endswith("cronograma")
