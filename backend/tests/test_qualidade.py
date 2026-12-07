"""DAD-05: importadores contam o que descartam, e cada carga guarda um relatório de qualidade."""
from datetime import datetime

import pandas as pd
import pytest

from app import models
from app.qualidade import avaliar_carga, resumo_em_texto
from scripts.importers import (
    importar_bolsistas, importar_producao_intelectual, importar_projetos_finep, importar_projetos_pdi,
)
from tests.conftest import TestingSessionLocal

_TABELAS = (models.ProjetoPDI, models.ProjetoFinep, models.ProducaoAnual, models.VitrineProducao,
            models.Bolsista, models.Carga)


@pytest.fixture
def db(client):
    sessao = TestingSessionLocal()
    yield sessao
    sessao.rollback()
    for modelo in _TABELAS:
        sessao.query(modelo).delete()
    sessao.commit()
    sessao.close()


def _xlsx(caminho, abas: dict):
    with pd.ExcelWriter(caminho) as w:
        for nome, linhas in abas.items():
            pd.DataFrame(linhas).to_excel(w, sheet_name=nome, index=False)
    return str(caminho)


# ── Importadores ─────────────────────────────────────────────────────────────

def test_pdi_conta_lidas_gravadas_e_descartadas_com_a_linha_do_excel(db, tmp_path):
    arq = _xlsx(tmp_path / "PROJETOS_PDI.xlsx", {"Planilha1": [
        {"PROJETOS": "Projeto A", "COORDENADORES": "Ana", "CENTRO": "CT"},   # linha 2
        {"PROJETOS": None, "COORDENADORES": "Sem título", "CENTRO": "CT"},   # linha 3
        {"PROJETOS": None, "COORDENADORES": None, "CENTRO": None},           # linha 4, em branco
        {"PROJETOS": "--", "COORDENADORES": "Bia", "CENTRO": "CCN"},         # linha 5
        {"PROJETOS": "Projeto B", "COORDENADORES": None, "CENTRO": "CCN"},   # linha 6
    ]})
    [rel] = importar_projetos_pdi(arq, db)
    assert (rel.lidas, rel.inseridas, rel.em_branco) == (4, 2, 1)
    assert rel.descartadas == [
        {"linha": 3, "motivo": "PROJETOS vazio"},
        {"linha": 5, "motivo": "PROJETOS vazio"},
    ]
    assert rel.erro is None
    assert db.query(models.ProjetoPDI).count() == 2


def test_coluna_obrigatoria_ausente_nao_grava_nada_e_explica(db, tmp_path):
    arq = _xlsx(tmp_path / "PROJETOS_PDI.xlsx", {"Planilha1": [{"TITULO": "Projeto A"}]})
    [rel] = importar_projetos_pdi(arq, db)
    assert rel.inseridas == 0
    assert "coluna obrigatória 'projetos' não encontrada" in rel.erro
    assert "titulo" in rel.erro  # mostra as colunas que vieram
    assert db.query(models.ProjetoPDI).count() == 0


def test_arquivo_sem_a_aba_vira_erro_no_relatorio(db, tmp_path):
    arq = _xlsx(tmp_path / "BOLSISTAS.xlsx", {"2024": [{"NOME": "Ana"}]})
    [rel] = importar_bolsistas(arq, db)
    assert rel.erro.startswith("não foi possível ler a aba '2025'")
    assert rel.lidas == 0


def test_finep_descarta_linha_de_total(db, tmp_path):
    arq = _xlsx(tmp_path / "PROJETOS_FINEP.xlsx", {"Projetos UFPI FINEP 2025": [
        {"N": 1, "PROJETO": "Rede X", "VALOR": 10.0},
        {"N": "TOTAL", "PROJETO": None, "VALOR": 10.0},
    ]})
    [rel] = importar_projetos_finep(arq, db)
    assert rel.inseridas == 1
    assert rel.descartadas == [{"linha": 3, "motivo": "PROJETO vazio"}]


def test_producao_descarta_ano_nao_numerico_e_vitrine_sem_titulo(db, tmp_path):
    anual = [{"ANO": 2024, "DEPOSITADAS": 3}, {"ANO": "TOTAL", "DEPOSITADAS": 3}]
    arq = _xlsx(tmp_path / "PRODUCAO.xlsx", {
        "PATENTES": anual, "SOFTWARE": anual, "MARCAS": anual, "DESENHO INDUSTRIAL": anual,
        "VITRINE DO MEC": [
            {"TÍTULO": "Patente boa", "TIPO": "patente", "INVENTORES": "Ana"},
            {"TÍTULO": None, "TIPO": None, "INVENTORES": "Bia"},  # antes virava título "nan"
        ],
    })
    rels = importar_producao_intelectual(arq, db)
    assert [r.tabela for r in rels] == ["Produção anual"] * 4 + ["Vitrine do MEC"]
    assert rels[0].descartadas == [{"linha": 3, "motivo": "ANO não numérico ('TOTAL')"}]
    assert rels[-1].descartadas == [{"linha": 3, "motivo": "TÍTULO vazio"}]
    assert [v.titulo for v in db.query(models.VitrineProducao)] == ["Patente boa"]
    assert db.query(models.VitrineProducao).one().tipo == "PATENTE"


# ── Relatório sobre o banco ──────────────────────────────────────────────────

def _semear(db):
    db.add_all([
        models.ProjetoPDI(titulo="Estudo da água", centro="CT", coordenador="Ana Sousa"),
        models.ProjetoPDI(titulo="ESTUDO DA ÁGUA.", centro=" ct ", coordenador="Bia Reis"),
        models.ProjetoPDI(titulo="#N/D", centro="CCN", coordenador="--"),
        models.ProjetoPDI(titulo="Outro", centro="CCN",
                          coordenador="Robertônio Santos Pessoa e Francisco Meton de Lima"),
        models.VitrineProducao(titulo="nan", tipo="nan"),
    ])
    db.commit()


def _tabela(rel, nome):
    return next(t for t in rel["tabelas"] if t["tabela"] == nome)


def test_relatorio_aponta_cada_tipo_de_problema(db):
    _semear(db)
    rel = avaliar_carga(db)
    pdi = _tabela(rel, "Projetos PD&I")
    assert pdi["total"] == 4
    assert pdi["vazios"]["coordenador"] == 1          # "--" conta como vazio
    assert [(c["coluna"], c["motivo"]) for c in pdi["celulas"]] == [("titulo", "erro de fórmula do Excel")]
    assert pdi["duplicatas_total"] == 1 and len(pdi["duplicatas"][0]["ids"]) == 2
    assert pdi["ambiguos"][0]["valor"].startswith("Robertônio")
    assert pdi["variantes"] == {"centro": [[" ct ", "CT"]]}
    assert pdi["avisos"] == 4  # célula, duplicata, ambíguo, variante

    vitrine = _tabela(rel, "Vitrine do MEC")
    assert {c["motivo"] for c in vitrine["celulas"]} == {"célula vazia gravada como 'nan'"}
    assert rel["avisos"] == sum(t["avisos"] for t in rel["tabelas"])


def test_relatorio_compara_com_a_carga_anterior_e_soma_descartes(db):
    _semear(db)
    anterior = {"tabelas": [{"tabela": "Projetos PD&I", "total": 10}]}
    importacao = [{"tabela": "Projetos PD&I", "origem": "PROJETOS_PDI.xlsx › 1ª aba", "lidas": 6,
                   "em_branco": 0, "inseridas": 4, "erro": None,
                   "descartadas": [{"linha": 3, "motivo": "PROJETOS vazio"}, {"linha": 9, "motivo": "PROJETOS vazio"}]}]
    rel = avaliar_carga(db, importacao, anterior)
    pdi = _tabela(rel, "Projetos PD&I")
    assert (pdi["total_anterior"], pdi["variacao"]) == (10, -0.6)
    assert pdi["avisos"] == 4 + 1 + 2  # os de antes, a queda e os 2 descartes

    texto = resumo_em_texto(rel)
    assert "(carga anterior: 10)  ⚠ -60%" in texto
    assert "2 linha(s) descartadas em PROJETOS_PDI.xlsx › 1ª aba (ex.: linha 3, PROJETOS vazio)" in texto
    assert "GET /cargas/ultima/qualidade" in texto


def test_tabela_vazia_e_sem_carga_anterior_nao_quebra(db):
    rel = avaliar_carga(db)
    assert all(t["total"] == 0 and t["variacao"] is None for t in rel["tabelas"])
    assert rel["avisos"] == 0


# ── Endpoints ────────────────────────────────────────────────────────────────

def _como(usuario):
    from app.dependencies import verificar_autenticacao
    from app.main import app
    app.dependency_overrides[verificar_autenticacao] = lambda: {"sub": usuario}


def test_sem_carga_com_relatorio_responde_404(client, db):
    assert client.get("/cargas/ultima/qualidade").status_code == 404
    db.add(models.Carga(realizada_em=datetime(2026, 1, 1), autor="antiga", arquivos="A.xlsx"))
    db.commit()
    r = client.get("/cargas/ultima/qualidade")
    assert r.status_code == 404
    assert "antes do relatório" in r.json()["detail"]


def test_admin_ve_historico_e_relatorio_da_ultima(client, db):
    db.add_all([
        models.Carga(realizada_em=datetime(2026, 1, 1), autor="antiga", arquivos="A.xlsx"),
        models.Carga(realizada_em=datetime(2026, 2, 1), autor="guto", arquivos="A.xlsx, B.xlsx",
                     relatorio={"avisos": 3, "tabelas": []}),
    ])
    db.commit()
    historico = client.get("/cargas").json()
    assert [(c["autor"], c["avisos"]) for c in historico] == [("guto", 3), ("antiga", None)]
    assert historico[0]["arquivos"] == ["A.xlsx", "B.xlsx"]

    r = client.get("/cargas/ultima/qualidade")
    assert r.status_code == 200
    assert r.json()["relatorio"] == {"avisos": 3, "tabelas": []}
    assert client.get(f"/cargas/{historico[0]['id']}/qualidade").status_code == 200
    assert client.get("/cargas/99999/qualidade").status_code == 404


def test_usuario_comum_nao_ve_cargas(client):
    _como("leitor")
    try:
        assert client.get("/cargas").status_code == 403
        assert client.get("/cargas/ultima/qualidade").status_code == 403
    finally:
        _como("admin")
