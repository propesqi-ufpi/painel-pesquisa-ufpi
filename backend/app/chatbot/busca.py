"""Busca full-text nos trechos (PostgreSQL, sem embeddings)."""
import re
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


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


def programas_fora(pergunta: str) -> list[str]:
    """Programas cujos editais não interessam, quando a pergunta nomeia algum."""
    citados = {p for p, padrao in _PROGRAMAS.items() if re.search(padrao, pergunta, re.I)}
    return [p for p in _PROGRAMAS if p not in citados] if citados else []


# Palavras de conversa, siglas de programa (já usadas no filtro) e anos não
# aparecem no texto das normas e derrubariam a cobertura.
_RUIDO = re.compile(
    r"\b(quando|até|ate|iam|vai|vão|qual|quais|quanto|quanta|quem|como|onde|posso|"
    r"pode|podem|faço|faco|fazer|preciso|devo|sobre|hoje|ainda|"
    r"pibic[\s-]*em|pibic([\s-]*af)?|pibiti|icv|itv|20\d\d([/-]20\d\d)?)\b",
    re.I,
)


def termos_da(pergunta: str) -> str:
    limpa = _RUIDO.sub(" ", pergunta)
    return limpa if re.search(r"\w{2}", limpa) else pergunta


# Cada termo da pergunta pesa pelo IDF: "PIBITI" ou "afastamento" valem mais
# que "bolsa", que está em quase todo trecho. Termo ausente do corpus pesa o
# máximo e derruba a cobertura, o que ajuda a recusar perguntas fora do escopo.
_SQL = text("""
SELECT * FROM (
WITH termos AS (
    SELECT unnest(tsvector_to_array(to_tsvector('pt_sem_acento', :pergunta))) AS termo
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
LIMIT :k
""")


def buscar(db: Session, pergunta: str, k: int = 6) -> list[Resultado]:
    linhas = db.execute(
        _SQL, {"pergunta": termos_da(pergunta), "k": k, "fora": programas_fora(pergunta)}
    ).mappings()
    return [Resultado(**linha) for linha in linhas]
