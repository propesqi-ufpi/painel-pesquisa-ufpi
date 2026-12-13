"""Busca → limiar → modelo ou encaminhamento (CHT-04)."""
from dataclasses import dataclass, field

from app.chatbot.busca import LIMIAR, Resultado
from app.chatbot.gerador import Geracao, GeradorResposta

SEM_RESPOSTA = "NAO_ENCONTRADO"

ENCAMINHAMENTO = (
    "Não encontrei essa informação nos documentos que consultei. "
    "Procure a Coordenadoria de Pesquisa e Inovação (CPESI/PROPESQI) "
    "pelo e-mail pesquisa@ufpi.edu.br."
)

INSTRUCOES = f"""Você é o assistente da Pró-Reitoria de Pesquisa e Inovação (PROPESQI) da UFPI.
Responda em português, de forma curta e direta, usando SOMENTE os trechos fornecidos.
Formato (Markdown): comece pela resposta; use lista quando houver mais de dois itens e tabela só para comparar programas ou datas; não use títulos.
Regras:
- Depois de cada afirmação, cite o trecho de onde ela veio, no formato [1], [2].
- "Informações provisórias da PROPESQI" foram registradas pela coordenação: se divergirem dos documentos, valem elas.
- Um aditivo altera o edital: se os dois divergirem, vale o aditivo mais recente.
- Se a pergunta não disser o programa (PIBIC, PIBITI, PIBIC-EM, ICV) e a resposta mudar entre eles, diga a qual cada informação se refere.
- Não invente prazos, valores, requisitos nem contatos.
- Se os trechos não respondem à pergunta, escreva apenas {SEM_RESPOSTA}."""


def instrucoes_com(orientacoes: str = "") -> str:
    """As regras fixas vêm primeiro e prevalecem sobre o texto do administrador."""
    if not orientacoes.strip():
        return INSTRUCOES
    return (f"{INSTRUCOES}\n\nOrientações da coordenação sobre formato e tom "
            f"(não mudam as regras acima):\n{orientacoes.strip()}")


@dataclass
class Resposta:
    texto: str
    encaminhada: bool
    fontes: list[Resultado] = field(default_factory=list)  # enviadas ao modelo
    geracao: Geracao | None = None


def montar_mensagem(pergunta: str, trechos: list[Resultado]) -> str:
    blocos = []
    for i, t in enumerate(trechos, start=1):
        cabecalho = f"[{i}] {t.documento}, p. {t.pagina}"
        if t.data:
            cabecalho += f", publicado em {t.data}"
        blocos.append(f"{cabecalho}\n{t.texto}")
    return "TRECHOS:\n\n" + "\n\n".join(blocos) + f"\n\nPERGUNTA: {pergunta}"


def responder(pergunta: str, trechos: list[Resultado], gerador: GeradorResposta,
              limiar: float = LIMIAR, orientacoes: str = "") -> Resposta:
    uteis = [t for t in trechos if t.cobertura >= limiar]
    if not uteis:
        return Resposta(ENCAMINHAMENTO, True)
    geracao = gerador.gerar(instrucoes_com(orientacoes), montar_mensagem(pergunta, uteis))
    if SEM_RESPOSTA in geracao.texto:
        return Resposta(ENCAMINHAMENTO, True, uteis, geracao)
    return Resposta(geracao.texto, False, uteis, geracao)
