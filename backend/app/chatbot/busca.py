"""Busca full-text nos trechos (PostgreSQL, sem embeddings)."""
import re
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

LIMIAR = 0.45  # cobertura mínima para um trecho chegar ao modelo


@dataclass
class Resultado:
    documento: str
    tipo: str
    data: str | None
    url: str
    pagina: int
    secao: str | None
    texto: str
    cobertura: float  # fração (ponderada pela raridade) dos termos da pergunta
    nota: float


# Programa citado na pergunta -> trecho do id dos editais/aditivos dele.
_PROGRAMAS = {
    "pibic-em": r"pibic[\s-]*em\b|ensino m[eé]dio",
    "pibiti": r"\bpibiti\b|\bitv\b",
    "pibic": r"\bpibic(?![\s-]*em\b)|\bicv\b",
}


def sem_programas(texto: str) -> str:
    return re.sub(r"\b(pibic[\s-]*em|pibic([\s-]*af)?|pibiti|icv|itv)\b|ensino m[eé]dio", " ", texto, flags=re.I)


def cita_programa(texto: str) -> bool:
    return any(re.search(padrao, texto, re.I) for padrao in _PROGRAMAS.values())


def programas_fora(pergunta: str) -> list[str]:
    """Programas cujos editais não interessam, quando a pergunta nomeia algum."""
    citados = {p for p, padrao in _PROGRAMAS.items() if re.search(padrao, pergunta, re.I)}
    return [p for p in _PROGRAMAS if p not in citados] if citados else []


# Palavras de conversa, siglas de programa (já usadas no filtro) e anos não
# aparecem no texto das normas e derrubariam a cobertura.
_RUIDO = re.compile(
    r"\b(quando|até|ate|iam|vai|vão|qual|quais|quanto|quanta|quem|como|onde|posso|sai|saem|"
    r"pode|podem|faço|faco|fazer|preciso|devo|sobre|hoje|ainda|"
    r"pibic[\s-]*em|pibic([\s-]*af)?|pibiti|icv|itv|20\d\d([/-]20\d\d)?)\b",
    re.I,
)


# Perguntas de data: os prazos, e as mudanças deles nos aditivos, ficam no cronograma.
_PRAZO = re.compile(r"\b(quando|prazos?|at[eé] que dia|data)\b", re.I)


def termos_da(pergunta: str) -> str:
    limpa = _RUIDO.sub(" ", pergunta)
    if not re.search(r"\w{2}", limpa):
        limpa = pergunta
    return f"{limpa} cronograma" if _PRAZO.search(pergunta) else limpa


# Cada termo da pergunta pesa pelo IDF: "PIBITI" ou "afastamento" valem mais
# que "bolsa", que está em quase todo trecho. Termo ausente do corpus pesa o
# máximo e derruba a cobertura, o que ajuda a recusar perguntas fora do escopo.
_SQL = text("""
SELECT * FROM (
WITH termos AS (
    SELECT unnest(tsvector_to_array(to_tsvector('pt_sem_acento', chat_normalizar(:pergunta)))) AS termo
),
pesos AS (
    SELECT t.termo,
           ln(1 + (SELECT count(*) FROM doc_trechos)::float
                  / (1 + count(d.id))) AS peso
    FROM termos t
    LEFT JOIN doc_trechos d ON d.busca @@ quote_literal(t.termo)::tsquery
    GROUP BY t.termo
),
consulta AS (
    SELECT string_agg(quote_literal(termo), ' | ')::tsquery AS q,
           sum(peso) AS total
    FROM pesos
)
SELECT d.documento, doc.tipo, doc.data_publicacao::text AS data,
       coalesce(doc.url_oficial, doc.chave) AS url, d.pagina, d.secao, d.texto,
       (SELECT coalesce(sum(p.peso), 0) FROM pesos p
         WHERE d.busca @@ quote_literal(p.termo)::tsquery) / c.total AS cobertura,
       ts_rank_cd(d.busca, c.q, 1) AS nota
FROM doc_trechos d JOIN chat_documentos doc ON doc.id = d.documento_id, consulta c
WHERE d.busca @@ c.q AND doc.ativo
  AND (doc.programa IS NULL OR doc.programa <> ALL(:fora))
) r
ORDER BY cobertura + nota DESC
LIMIT 200
""")


def com_aditivos(achados: list[Resultado], k: int, vagas: int = 3) -> list[Resultado]:
    """Reserva lugar para os aditivos que mais respondem, do mais novo ao mais antigo.

    São curtos e perdem na nota para o edital, mas é neles que o prazo muda.
    """
    aditivos = sorted(
        (a for a in achados if a.tipo == "aditivo"),
        key=lambda a: (round(a.cobertura, 2), a.data or "", a.nota), reverse=True,
    )[:min(vagas, k)]
    resto = [a for a in achados if a not in aditivos]
    return aditivos + resto[:k - len(aditivos)]


def com_provisorias(achados: list[Resultado], escolhidos: list[Resultado], vagas: int = 2) -> list[Resultado]:
    """O que a coordenação registrou sobre o assunto não fica de fora por nota."""
    extras = [a for a in achados if a.tipo == "informacoes" and a.cobertura >= LIMIAR][:vagas]
    resto = [a for a in escolhidos if a not in extras]
    return extras + resto[:len(escolhidos) - len(extras)] if escolhidos else extras


def buscar(db: Session, pergunta: str, k: int = 6) -> list[Resultado]:
    achados = [Resultado(**linha) for linha in db.execute(
        _SQL, {"pergunta": termos_da(pergunta), "fora": programas_fora(pergunta)}
    ).mappings()]
    escolhidos = com_aditivos(achados, k) if _PRAZO.search(pergunta) else achados[:k]
    return com_provisorias(achados, escolhidos)
