"""
Relatório de qualidade de uma carga (DAD-05).

Roda logo depois da importação, sobre o que ficou gravado, e não altera nada.
Junta o que os importadores contaram (linhas lidas, gravadas, descartadas e o
motivo) com o que só dá para ver no banco:

  vazios         quantas linhas têm cada coluna vazia ("--", "nan" e afins contam)
  celulas        erro de fórmula do Excel (#N/D, #REF!...) ou "nan" gravado como texto
  duplicatas     títulos iguais sem acento, pontuação e caixa
  ambiguos       campos de pessoas em que um " e " foi lido como separador (DAD-04)
  variantes      grafias diferentes do mesmo valor ("CT" e " ct "), que os gráficos somam
  variacao       total de linhas comparado com a carga anterior

Os vazios são informação; os demais itens contam como aviso. A carga nunca é
bloqueada: quem importou decide se corrige a planilha e importa de novo.
"""
import re
import unicodedata
from collections import defaultdict

from sqlalchemy.orm import Session

from app import models
from app.pessoas import casos_ambiguos

# Queda de linhas, em relação à carga anterior, a partir da qual há aviso.
LIMITE_QUEDA = 0.10
# Quantos exemplos (ids, grafias) cada aviso guarda.
MAX_EXEMPLOS = 50

TABELAS = [
    {"nome": "Projetos PD&I", "modelo": models.ProjetoPDI, "titulo": "titulo",
     "categorias": ["centro", "area", "natureza", "situacao", "modalidade", "agencia_fomento"],
     "pessoas": ["coordenador"]},
    {"nome": "Projetos FINEP", "modelo": models.ProjetoFinep, "titulo": "titulo",
     "categorias": ["status", "linha_area"], "pessoas": ["coordenador"]},
    {"nome": "Produção anual", "modelo": models.ProducaoAnual, "titulo": None,
     "categorias": ["tipo"], "pessoas": []},
    {"nome": "Vitrine do MEC", "modelo": models.VitrineProducao, "titulo": "titulo",
     "categorias": ["tipo"], "pessoas": ["inventores"]},
    {"nome": "Núcleos de Pesquisa", "modelo": models.NucleoPesquisa, "titulo": "denominacao",
     "categorias": ["situacao", "centro_campus", "vinculacao"], "pessoas": ["coordenador"]},
    {"nome": "Bolsistas", "modelo": models.Bolsista, "titulo": "nome",
     "categorias": ["nivel", "modalidade", "campus_centro", "orgao"], "pessoas": []},
    {"nome": "Grupos de Pesquisa", "modelo": models.GrupoPesquisa, "titulo": "nome_grupo",
     "categorias": ["instituicao", "area_predominante", "status"], "pessoas": ["nome_lider"]},
    {"nome": "Laboratórios", "modelo": models.Laboratorio, "titulo": "nome",
     "categorias": ["centro_campi"], "pessoas": ["responsavel"]},
    {"nome": "Empresas Incubadas", "modelo": models.EmpresaIncubada, "titulo": "nome_projeto",
     "categorias": ["tipo_empresa", "incubadora"], "pessoas": []},
    {"nome": "Pós-Graduação", "modelo": models.PosGraduacao, "titulo": "nome_curso",
     "categorias": ["centro", "tipo", "modalidade", "nivel"], "pessoas": []},
]

_VAZIOS = {"", "-", "--", "---", "nan", "none", "null", "n/a", "ni"}
_RE_ERRO_EXCEL = re.compile(
    r"#(?:N/D|N/A|REF!|DIV/0!|VALOR!|VALUE!|NOME\?|NAME\?|NUM!|NULO!|NULL!|CAMPO!|SPILL!|CALC!)", re.I)


def _vazio(valor) -> bool:
    return valor is None or (isinstance(valor, str) and valor.strip().casefold() in _VAZIOS)


def _chave_texto(texto: str) -> str:
    """Comparação de títulos: sem acento, pontuação, caixa e espaços repetidos."""
    s = unicodedata.normalize("NFKD", texto)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^\w\s]", " ", s.casefold())
    return " ".join(s.split())


def _celulas_suspeitas(linhas, colunas) -> list[dict]:
    achados = []
    for linha in linhas:
        for col in colunas:
            v = getattr(linha, col)
            if not isinstance(v, str):
                continue
            if _RE_ERRO_EXCEL.search(v):
                achados.append({"id": linha.id, "coluna": col, "valor": v[:120], "motivo": "erro de fórmula do Excel"})
            elif v.strip().casefold() == "nan":
                achados.append({"id": linha.id, "coluna": col, "valor": v, "motivo": "célula vazia gravada como 'nan'"})
    return achados


def _duplicatas(linhas, coluna) -> list[dict]:
    grupos = defaultdict(list)
    for linha in linhas:
        v = getattr(linha, coluna)
        if not _vazio(v):
            grupos[_chave_texto(v)].append((linha.id, v))
    repetidos = [{"valor": g[0][1][:120], "ids": sorted(i for i, _ in g)}
                 for g in grupos.values() if len(g) > 1]
    return sorted(repetidos, key=lambda d: (-len(d["ids"]), d["valor"]))


def _variantes(linhas, coluna) -> list[list[str]]:
    grafias = defaultdict(set)
    for linha in linhas:
        v = getattr(linha, coluna)
        if not _vazio(v):
            grafias[" ".join(v.casefold().split())].add(v)
    return sorted(sorted(g) for g in grafias.values() if len(g) > 1)


def avaliar_tabela(db: Session, cfg: dict, total_anterior: int | None = None) -> dict:
    modelo = cfg["modelo"]
    linhas = db.query(modelo).order_by(modelo.id).all()
    colunas = [c.name for c in modelo.__table__.columns if c.name != "id"]
    textos = [c.name for c in modelo.__table__.columns if c.name != "id" and c.type.python_type is str]

    vazios = {}
    for col in colunas:
        n = sum(1 for linha in linhas if _vazio(getattr(linha, col)))
        if n:
            vazios[col] = n

    ambiguos = []
    for col in cfg["pessoas"]:
        por_valor = defaultdict(list)
        for linha in linhas:
            por_valor[getattr(linha, col)].append(linha.id)
        for valor in casos_ambiguos(v for v in por_valor if v):
            ambiguos.append({"coluna": col, "valor": valor, "ids": por_valor[valor]})

    total = len(linhas)
    variacao = None
    if total_anterior:
        variacao = round((total - total_anterior) / total_anterior, 4)

    resultado = {
        "tabela": cfg["nome"],
        "total": total,
        "total_anterior": total_anterior,
        "variacao": variacao,
        "vazios": vazios,
        "celulas": _celulas_suspeitas(linhas, textos),
        "duplicatas": _duplicatas(linhas, cfg["titulo"]) if cfg["titulo"] else [],
        "ambiguos": ambiguos,
        "variantes": {c: v for c in cfg["categorias"] if (v := _variantes(linhas, c))},
    }
    # Limita exemplos para o relatório caber bem no banco e no terminal.
    for chave in ("celulas", "duplicatas", "ambiguos"):
        resultado[f"{chave}_total"] = len(resultado[chave])
        resultado[chave] = resultado[chave][:MAX_EXEMPLOS]
    return resultado


def _avisos_da_tabela(t: dict) -> int:
    queda = t["variacao"] is not None and t["variacao"] <= -LIMITE_QUEDA
    return (t["celulas_total"] + t["duplicatas_total"] + t["ambiguos_total"]
            + sum(len(g) for g in t["variantes"].values()) + int(queda)
            + sum(len(i["descartadas"]) + int(bool(i["erro"])) for i in t.get("importacao", [])))


def avaliar_carga(db: Session, importacao: list[dict] | None = None, anterior: dict | None = None) -> dict:
    """
    Relatório completo da carga.

    importacao  relatórios dos importadores (Relatorio.como_dict()), um por aba
    anterior    relatório da carga anterior, para comparar o total de linhas
    """
    importacao = importacao or []
    totais_antes = {t["tabela"]: t["total"] for t in (anterior or {}).get("tabelas", [])}
    tabelas = []
    for cfg in TABELAS:
        t = avaliar_tabela(db, cfg, totais_antes.get(cfg["nome"]))
        t["importacao"] = [i for i in importacao if i["tabela"] == cfg["nome"]]
        t["avisos"] = _avisos_da_tabela(t)
        tabelas.append(t)
    return {"avisos": sum(t["avisos"] for t in tabelas), "tabelas": tabelas}


def _milhar(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def resumo_em_texto(rel: dict) -> str:
    """Resumo para o terminal de quem fez a carga."""
    saida = []
    for t in rel["tabelas"]:
        cab = f"{t['tabela']} ".ljust(26, ".") + f" {_milhar(t['total'])} linhas"
        if t["total_anterior"] is not None:
            cab += f"  (carga anterior: {_milhar(t['total_anterior'])})"
            if t["variacao"] is not None and t["variacao"] <= -LIMITE_QUEDA:
                cab += f"  ⚠ {t['variacao']:+.0%}"
        saida.append(cab)
        for i in t["importacao"]:
            if i["erro"]:
                saida.append(f"  ⚠ {i['origem']}: {i['erro']}")
            if i["descartadas"]:
                ex = i["descartadas"][0]
                saida.append(f"  ⚠ {len(i['descartadas'])} linha(s) descartadas em {i['origem']}"
                             f" (ex.: linha {ex['linha']}, {ex['motivo']})")
        if t["celulas_total"]:
            ex = t["celulas"][0]
            saida.append(f"  ⚠ {t['celulas_total']} célula(s) suspeitas (ex.: id {ex['id']}, {ex['coluna']}: {ex['motivo']})")
        if t["duplicatas_total"]:
            ex = t["duplicatas"][0]
            saida.append(f"  ⚠ {t['duplicatas_total']} título(s) repetidos (ex.: \"{ex['valor'][:50]}\", ids {ex['ids'][:4]})")
        if t["ambiguos_total"]:
            saida.append(f"  ⚠ {t['ambiguos_total']} nome(s) com \"e\" ambíguo (ex.: \"{t['ambiguos'][0]['valor'][:50]}\")")
        for col, grupos in t["variantes"].items():
            saida.append(f"  ⚠ {len(grupos)} valor(es) com grafias diferentes em {col} (ex.: {' / '.join(map(repr, grupos[0]))})")
    saida.append("-" * 60)
    saida.append(f"  {rel['avisos']} aviso(s). Detalhes: GET /cargas/ultima/qualidade (administradores)")
    return "\n".join(saida)
