"""DAD-04: pessoas separadas no backend para contar e filtrar por coordenador e inventor."""
import pytest

from app import models
from app.pessoas import casos_ambiguos, chave_pessoa, contar_pessoas, separar_pessoas
from tests.conftest import TestingSessionLocal


# ── Separação ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("campo, esperado", [
    ("ANA SOUSA; JOÃO LIMA", ["ANA SOUSA", "JOÃO LIMA"]),
    ("Ana Sousa / João Lima", ["Ana Sousa", "João Lima"]),
    ("Prof. Dr. Edson Antônio de Freitas", ["Edson Antônio de Freitas"]),
    ("Maria Silva, Dra.", ["Maria Silva"]),
    ("Ana Sousa e Profa. Maria Lima", ["Ana Sousa", "Maria Lima"]),
    # papel entre parênteses some, e o "e" depois dele separa
    ("ISIDRO NASCIMENTO (COORDENADOR) e FRANCISCO FILHO (COORDENADOR ADJUNTO)",
     ["ISIDRO NASCIMENTO", "FRANCISCO FILHO"]),
    ("Edson Bastos (Embrapa Meio-Norte), Cláudio da Silva (UFPI)", ["Edson Bastos", "Cláudio da Silva"]),
    ("Cesar Zeferino (Geral) - IVAN SILVA e KELSON AIRES (Locais)", ["Cesar Zeferino", "IVAN SILVA", "KELSON AIRES"]),
    # "e" dentro do nome continua um nome só
    ("Angela Martins Napoleao Braz e Silva", ["Angela Martins Napoleao Braz e Silva"]),
    ("MARIA DO CARMO DE CARVALHO e MARTINS", ["MARIA DO CARMO DE CARVALHO e MARTINS"]),
    ("Fernando Lopes E Silva Júnior", ["Fernando Lopes E Silva Júnior"]),
    ("Maria e Silva Costa", ["Maria e Silva Costa"]),
    # "e" minúsculo entre nomes em maiúsculas separa
    ("JULIANO VARGAS e ROMINA DE OLIVEIRA", ["JULIANO VARGAS", "ROMINA DE OLIVEIRA"]),
    # vírgula de sobrenome primeiro não separa
    ("Silva, João", ["Silva, João"]),
    (None, []), ("-", []), ("#N/D", []), ("   ", []),
])
def test_separar_pessoas(campo, esperado):
    assert separar_pessoas(campo) == esperado


def test_chave_ignora_acento_caixa_e_pontos():
    assert chave_pessoa("Raimundo Prado Júnior") == chave_pessoa("RAIMUNDO  PRADO JUNIOR")
    assert chave_pessoa("D'Ávila") == chave_pessoa("DAVILA")


def test_ambiguos_sao_so_os_palpites_em_caixa_mista():
    campos = [
        "Robertônio Santos Pessoa e Francisco Meton de Lima",  # palpite: separa
        "JULIANO VARGAS e ROMINA DE OLIVEIRA",                 # regra clara: separa
        "Angela Martins Braz e Silva",                          # não separa
    ]
    assert casos_ambiguos(campos) == ["Robertônio Santos Pessoa e Francisco Meton de Lima"]
    assert separar_pessoas(campos[0]) == ["Robertônio Santos Pessoa", "Francisco Meton de Lima"]


def test_contar_junta_grafias_e_conta_uma_vez_por_registro():
    valores = [
        "RAIMUNDO PRADO JUNIOR",
        "Raimundo Prado Júnior",
        "Prof. Raimundo Prado Júnior; Ana Sousa",
        "Ana Sousa; ANA SOUSA",  # mesma pessoa duas vezes no registro
        None,
    ]
    assert contar_pessoas(valores) == [("Raimundo Prado Júnior", 3), ("Ana Sousa", 2)]


def test_contar_nome_so_em_maiusculas_vira_caixa_de_nome():
    assert contar_pessoas(["MARIA DO CARMO DE CARVALHO e MARTINS"]) == [("Maria do Carmo de Carvalho e Martins", 1)]


# ── Endpoints ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module", autouse=True)
def dados(client):
    db = TestingSessionLocal()
    db.add_all([
        models.ProjetoPDI(titulo="P1", centro="CT", coordenador="ANA SOUSA", situacao="Concluído"),
        models.ProjetoPDI(titulo="P2", centro="CT", coordenador="Profa. Ana Sousa; João Lima", situacao="Concluído"),
        models.ProjetoPDI(titulo="P3", centro="CCN", coordenador="João Lima (COORDENADOR) e MARIA REIS (ADJUNTA)", situacao="Em andamento"),
        models.ProjetoPDI(titulo="P4", centro="CCN", coordenador="Ana Sousa Neta", situacao="Concluído"),
        models.ProjetoPDI(titulo="P5", centro="CCN", coordenador=None, situacao="Concluído"),
        models.VitrineProducao(titulo="Patente 1", tipo="PATENTE", inventores="JOÃO LIMA; ANA SOUSA"),
        models.VitrineProducao(titulo="Patente 2", tipo="PATENTE", inventores="Ana Sousa; Carla Eiras"),
        models.VitrineProducao(titulo="Patente 3", tipo="PATENTE", inventores="-"),
    ])
    db.commit()
    yield
    for modelo in (models.ProjetoPDI, models.VitrineProducao):
        db.query(modelo).delete()
    db.commit()
    db.close()


def _titulos(resp):
    assert resp.status_code == 200
    return sorted(p["titulo"] for p in resp.json())


def test_ranking_de_coordenadores(client):
    r = client.get("/projetos/pdi/por-coordenador")
    assert r.status_code == 200
    assert r.json() == [
        {"coordenador": "Ana Sousa", "total": 2},
        {"coordenador": "João Lima", "total": 2},
        {"coordenador": "Ana Sousa Neta", "total": 1},
        {"coordenador": "Maria Reis", "total": 1},
    ]


def test_ranking_respeita_filtros_e_top(client):
    r = client.get("/projetos/pdi/por-coordenador", params={"centro": ["CCN"], "top": 1})
    assert r.json() == [{"coordenador": "Ana Sousa Neta", "total": 1}]


def test_filtro_por_coordenador_casa_a_pessoa_inteira(client):
    # "Ana Sousa" não traz "Ana Sousa Neta"; acento e caixa não importam
    assert _titulos(client.get("/projetos/pdi", params={"coordenador": ["ana sousa"]})) == ["P1", "P2"]
    assert _titulos(client.get("/projetos/pdi", params={"coordenador": ["JOAO LIMA"]})) == ["P2", "P3"]


def test_filtro_por_coordenador_vale_nos_graficos_e_nas_opcoes(client):
    centros = client.get("/projetos/pdi/por-centro", params={"coordenador": ["João Lima"]}).json()
    assert sorted((c["centro"], c["total"]) for c in centros) == [("CCN", 1), ("CT", 1)]
    opcoes = client.get("/projetos/pdi/filtros", params={"coordenador": ["Maria Reis"]}).json()
    assert opcoes["situacoes"] == ["Em andamento"]


def test_inventores_vem_separados_e_sem_repeticao(client):
    r = client.get("/producao/vitrine/inventores")
    assert r.status_code == 200
    assert r.json() == ["Ana Sousa", "Carla Eiras", "João Lima"]


def test_busca_por_inventor_ignora_acento_e_caixa(client):
    assert _titulos(client.get("/producao/vitrine", params={"inventor": "joao"})) == ["Patente 1"]
    assert _titulos(client.get("/producao/vitrine", params={"inventor": "SOUSA"})) == ["Patente 1", "Patente 2"]
