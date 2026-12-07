CAMPOS_KPIS = [
    "total_projetos_pdi",
    "total_projetos_finep",
    "total_producao_intelectual",
    "total_bolsistas",
    "total_nucleos",
    "total_grupos",
    "total_incubadas",
    "total_pos_graduacao",
    "total_laboratorios",
    "ultima_atualizacao",
]


def test_kpis_retorna_200(client):
    r = client.get("/dashboard/kpis")
    assert r.status_code == 200


def test_kpis_tem_todos_os_campos(client):
    data = client.get("/dashboard/kpis").json()
    for campo in CAMPOS_KPIS:
        assert campo in data, f"Campo ausente: {campo}"


_CAMPOS_INT = [
    "total_projetos_pdi",
    "total_producao_intelectual",
    "total_bolsistas",
    "total_nucleos",
    "total_grupos",
    "total_incubadas",
    "total_pos_graduacao",
    "total_laboratorios",
]


def test_kpis_valores_numericos(client):
    data = client.get("/dashboard/kpis").json()
    for campo in _CAMPOS_INT:
        assert isinstance(data[campo], int), f"{campo} deveria ser int"
    assert isinstance(data["total_projetos_finep"], float)
    assert data["ultima_atualizacao"] is None or isinstance(data["ultima_atualizacao"], str)


def test_kpis_sem_auth_retorna_401(client_sem_auth):
    r = client_sem_auth.get("/dashboard/kpis")
    assert r.status_code == 401


def test_ultima_atualizacao_vem_da_carga_mais_recente(client):
    from datetime import datetime

    from app.models import Carga
    from tests.conftest import TestingSessionLocal

    db = TestingSessionLocal()
    try:
        db.add(Carga(realizada_em=datetime(2026, 3, 1, 12, 0), autor="antiga", arquivos="A.xlsx"))
        # 01h UTC do dia 8 ainda é dia 7 em Teresina (UTC-3).
        db.add(Carga(realizada_em=datetime(2026, 12, 8, 1, 30), autor="maria", arquivos="B.xlsx"))
        db.commit()
        data = client.get("/dashboard/kpis").json()
        assert data["ultima_atualizacao"] == "07/12/2026"
        assert data["ultima_atualizacao_autor"] == "maria"
    finally:
        db.query(Carga).delete()
        db.commit()
        db.close()


def test_sem_carga_usa_a_variavel_de_ambiente(client, monkeypatch):
    monkeypatch.setenv("ULTIMA_ATUALIZACAO", "08/02/2026")
    data = client.get("/dashboard/kpis").json()
    assert data["ultima_atualizacao"] == "08/02/2026"
    assert data["ultima_atualizacao_autor"] is None


def test_sem_carga_e_sem_variavel_nao_inventa_data(client, monkeypatch):
    monkeypatch.delenv("ULTIMA_ATUALIZACAO", raising=False)
    assert client.get("/dashboard/kpis").json()["ultima_atualizacao"] is None


def test_banco_sem_a_tabela_cargas_nao_derruba_os_kpis(monkeypatch):
    """Produção antes de `alembic upgrade head`: a consulta falha e cai na variável."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.routers.dashboard import ultima_carga

    engine = create_engine("sqlite://")
    db = sessionmaker(bind=engine)()
    monkeypatch.setenv("ULTIMA_ATUALIZACAO", "01/01/2026")
    try:
        assert ultima_carga(db) == ("01/01/2026", None)
    finally:
        db.close()
