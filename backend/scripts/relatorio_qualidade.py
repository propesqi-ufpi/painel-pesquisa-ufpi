"""
Relatório de qualidade do banco atual, sem importar nada (DAD-05).

    python scripts/relatorio_qualidade.py           # resumo no terminal
    python scripts/relatorio_qualidade.py --json    # relatório completo em JSON

A importação (scripts/import_xlsx.py) já gera e guarda este relatório a cada
carga; este comando serve para olhar o banco a qualquer momento.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.qualidade import avaliar_carga, resumo_em_texto


def main(argv):
    db = SessionLocal()
    try:
        relatorio = avaliar_carga(db)
    finally:
        db.close()
    if "--json" in argv:
        print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    else:
        print(resumo_em_texto(relatorio))


if __name__ == "__main__":
    main(sys.argv[1:])
