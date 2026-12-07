import getpass
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import Carga
from app.qualidade import avaliar_carga, resumo_em_texto
from scripts.importers import (
    importar_projetos_pdi,
    importar_projetos_finep,
    importar_producao_intelectual,
    importar_nucleos,
    importar_bolsistas,
    importar_grupos,
    importar_laboratorios,
    importar_incubadas,
    importar_pos_graduacao,
)

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "xlsx")

ETAPAS = [
    (importar_projetos_pdi,           "PROJETOS_PDI.xlsx"),
    (importar_projetos_finep,         "PROJETOS_FINEP.xlsx"),
    (importar_producao_intelectual,   "PRODUCAO_INTELECTUAL.xlsx"),
    (importar_nucleos,                "NUCLEOS.xlsx"),
    (importar_bolsistas,              "BOLSISTAS.xlsx"),
    (importar_grupos,                 "GRUPOS.xlsx"),
    (importar_laboratorios,           "LABORATORIOS.xlsx"),
    (importar_incubadas,              "EMPRESAS_INCUBADAS.xlsx"),
    (importar_pos_graduacao,          "POS_GRADUACAO.xlsx"),
]


def registrar_carga(db, arquivos, relatorio=None):
    """Grava a carga em `cargas`: é a data de "Última atualização" do painel.

    O autor vem de CARGA_AUTOR ou, sem ela, do usuário do sistema. O relatório
    de qualidade (DAD-05) fica guardado junto.
    """
    autor = os.getenv("CARGA_AUTOR") or getpass.getuser()
    db.add(Carga(
        realizada_em=datetime.now(timezone.utc).replace(tzinfo=None),
        autor=autor,
        arquivos=", ".join(arquivos),
        relatorio=relatorio,
    ))
    db.commit()
    print(f"\n  Carga registrada ({len(arquivos)} arquivo(s), autor: {autor}).")


def main():
    print("=" * 60)
    print("  IMPORTAÇÃO COMPLETA — Painel de Pesquisa e Inovação")
    print("=" * 60)

    db = SessionLocal()
    importados, relatorios = [], []
    try:
        for fn, arquivo in ETAPAS:
            caminho = os.path.join(BASE, arquivo)
            print(f"\n▶ {fn.__name__} ({arquivo})")
            print("-" * 60)
            if not os.path.exists(caminho):
                print(f"  [Pulado] {arquivo} não encontrado em {BASE}")
                continue
            try:
                relatorios += [r.como_dict() for r in fn(caminho, db) or []]
                importados.append(arquivo)
            except Exception as e:
                db.rollback()
                print(f"  [FALHA CRÍTICA] {fn.__name__}: {e}")
        if importados:
            anterior = (
                db.query(Carga.relatorio)
                .filter(Carga.relatorio.isnot(None))
                .order_by(Carga.realizada_em.desc())
                .first()
            )
            relatorio = avaliar_carga(db, relatorios, anterior[0] if anterior else None)
            print("\n" + "=" * 60)
            print("  QUALIDADE DA CARGA")
            print("=" * 60)
            print(resumo_em_texto(relatorio))
            registrar_carga(db, importados, relatorio)
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("  Importação finalizada.")
    print("=" * 60)


if __name__ == "__main__":
    main()
