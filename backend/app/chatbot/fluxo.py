"""Fluxo da conversa em LangGraph (CHT-20).

entender → buscar → limiar → responder | encaminhar → conferir

A busca não é decidida pelo modelo: abaixo do limiar ele nem é chamado. O
histórico vem das nossas tabelas (sem checkpointer).

Os nós avisam o andamento pelo `writer`, em pares (tipo, conteúdo): os tipos
`stage`, `sources` e `token` do contrato descrito em app/routers/chat.py.
"""
import os
import re
from contextlib import nullcontext
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import StreamWriter

from app.chatbot.busca import Resultado, cita_programa, sem_programas
from app.chatbot.gerador import Geracao, GeradorResposta
from app.chatbot.responder import ENCAMINHAMENTO, LIMIAR, SEM_RESPOSTA, instrucoes_com, montar_mensagem

# Nenhum rastreamento sai para terceiros, mesmo que o ambiente peça.
os.environ["LANGSMITH_TRACING"] = os.environ["LANGCHAIN_TRACING_V2"] = "false"

_CONTINUACAO = re.compile(
    r"^\s*(e|mas|então|entao)\b|\b(isso|disso|nisso|esse|essa|desse|dessa|nesse|nessa|dele|dela)\b", re.I
)
_CITACAO = re.compile(r"\s*\[(\d+(?:\s*,\s*\d+)*)\]")


class Estado(TypedDict, total=False):
    pergunta: str
    historico: list[dict]  # trocas anteriores: {pergunta, resposta, consulta}
    consulta: str
    uteis: list[Resultado]
    texto: str
    encaminhada: bool
    fontes: list[dict]
    geracao: Geracao


def reescrever(pergunta: str, historico: list[dict]) -> str:
    """Completa uma pergunta de continuação com a anterior, sem chamar o modelo."""
    if not historico:
        return pergunta
    curta = len(re.findall(r"\w+", pergunta)) <= 4  # "qual o valor?"
    if not (curta or _CONTINUACAO.search(pergunta)):
        return pergunta
    anterior = historico[-1]["consulta"]
    if cita_programa(pergunta):  # "e no PIBIC?" troca o programa da anterior
        anterior = sem_programas(anterior)
    return f"{anterior[-300:]} {pergunta}"


def _com_historico(estado: Estado) -> str:
    mensagem = montar_mensagem(estado["pergunta"], estado["uteis"])
    if not estado.get("historico"):
        return mensagem
    # Cortado para caber no contexto de um modelo pequeno.
    trocas = "\n".join(
        f"Pergunta: {t['pergunta'][:300]}\nResposta: {t['resposta'][:400]}" for t in estado["historico"]
    )
    return f"CONVERSA ANTERIOR (só para entender a pergunta):\n{trocas}\n\n{mensagem}"


def conferir_citacoes(texto: str, uteis: list[Resultado]) -> tuple[str, list[dict]]:
    """Remove citações a trechos inexistentes e devolve as fontes."""
    citadas: set[int] = set()

    def limpar(achado):
        validas = [n for n in map(int, achado[1].split(",")) if 1 <= n <= len(uteis)]
        citadas.update(validas)
        return f" [{', '.join(map(str, validas))}]" if validas else ""

    texto = _CITACAO.sub(limpar, texto).strip()
    # Sem nenhuma citação válida, mostra tudo o que foi consultado.
    numeros = sorted(citadas) or range(1, len(uteis) + 1)
    fontes = [
        {"n": n, "documento": uteis[n - 1].documento, "pagina": uteis[n - 1].pagina,
         "url": uteis[n - 1].url, "citada": n in citadas}
        for n in numeros
    ]
    return texto, fontes


def montar_fluxo(buscar: Callable[[str], list[Resultado]], gerador: GeradorResposta,
                 limiar: float = LIMIAR, orientacoes: str = "", vaga=None):
    """`vaga(avisar)` devolve o contexto que limita gerações; chama `avisar` se for esperar."""
    vaga = vaga or (lambda avisar: nullcontext())

    def entender(estado: Estado):
        return {"consulta": reescrever(estado["pergunta"], estado.get("historico", []))}

    def procurar(estado: Estado, writer: StreamWriter):
        writer(("stage", "buscando"))
        # Se a pergunta completada não achar nada, a anterior atrapalhou: tenta a original.
        for consulta in dict.fromkeys([estado["consulta"], estado["pergunta"]]):
            if uteis := [t for t in buscar(consulta) if t.cobertura >= limiar]:
                return {"uteis": uteis, "consulta": consulta}
        return {"uteis": []}

    async def responder(estado: Estado, writer: StreamWriter):
        texto, geracao, liberado = "", Geracao(""), False
        writer(("sources", conferir_citacoes("", estado["uteis"])[1]))
        async with vaga(lambda: writer(("stage", "fila"))):
            writer(("stage", "gerando"))
            async for pedaco in gerador.transmitir(instrucoes_com(orientacoes), _com_historico(estado)):
                if isinstance(pedaco, Geracao):
                    geracao = pedaco
                    continue
                texto += pedaco
                if liberado:
                    writer(("token", pedaco))
                else:
                    # Segura o começo enquanto ele puder ser o aviso de "não encontrado".
                    inicio = texto.lstrip()
                    if not (SEM_RESPOSTA.startswith(inicio) or inicio.startswith(SEM_RESPOSTA)):
                        liberado = True
                        writer(("token", texto))
        return {"texto": texto.strip(), "geracao": geracao}

    def encaminhar(estado: Estado):
        return {"texto": ENCAMINHAMENTO, "encaminhada": True, "fontes": []}

    def conferir(estado: Estado):
        if not estado["texto"] or SEM_RESPOSTA in estado["texto"]:
            return encaminhar(estado)
        texto, fontes = conferir_citacoes(estado["texto"], estado["uteis"])
        return {"texto": texto, "encaminhada": False, "fontes": fontes}

    grafo = StateGraph(Estado)
    for nome, no in [("entender", entender), ("buscar", procurar), ("responder", responder),
                     ("encaminhar", encaminhar), ("conferir", conferir)]:
        grafo.add_node(nome, no)
    grafo.add_edge(START, "entender")
    grafo.add_edge("entender", "buscar")
    grafo.add_conditional_edges("buscar", lambda e: "responder" if e["uteis"] else "encaminhar",
                                ["responder", "encaminhar"])
    grafo.add_edge("responder", "conferir")
    grafo.add_edge("conferir", END)
    grafo.add_edge("encaminhar", END)
    return grafo.compile()
