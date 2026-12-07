import os

import pandas as pd
from sqlalchemy.orm import Session
from app import models
from scripts.importers.utils import (
    Relatorio, ler_aba, obrigatorio, obrigatorio_int, processar, safe_int, safe_str,
)


def importar_producao_intelectual(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa métricas anuais (PATENTES, SOFTWARE, MARCAS, DESENHO INDUSTRIAL)
    e os detalhes analíticos da aba VITRINE DO MEC. Um relatório por aba.
    """
    arquivo = os.path.basename(caminho_xlsx)
    abas_anuais = {
        "PATENTES":           "PATENTE",
        "SOFTWARE":           "SOFTWARE",
        "MARCAS":             "MARCA",
        "DESENHO INDUSTRIAL": "DESENHO INDUSTRIAL",
    }
    relatorios = []

    for aba, tipo_nome in abas_anuais.items():
        rel = Relatorio("Produção anual", f"{arquivo} › {aba}")

        def construir(row, tipo_nome=tipo_nome):
            return models.ProducaoAnual(
                ano=obrigatorio_int(row, "ano", "ANO"),
                tipo=tipo_nome,
                depositadas=safe_int(row.get("depositadas")) or 0,
                concedidas=safe_int(row.get("concedido")) or 0,
                pendencias=safe_int(row.get("pendências")) or 0,
                co_titularidade=safe_int(row.get("cotitularidade")) or 0,
                arquivadas=safe_int(row.get("arquivadas")) or safe_int(row.get("arquivada")) or 0,
                anuladas=safe_int(row.get("anuladas")) or safe_int(row.get("anulada")) or 0,
                andamento_ufpi=safe_int(row.get("andamento_ufpi")) or 0,
            )

        relatorios.append(processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir))

    aba = "VITRINE DO MEC"
    rel = Relatorio("Vitrine do MEC", f"{arquivo} › {aba}")

    def construir_vitrine(row):
        dep_date = pd.to_datetime(row.get("depósito"), errors="coerce")
        conc_date = pd.to_datetime(row.get("concessão"), errors="coerce")
        return models.VitrineProducao(
            titulo=obrigatorio(row, "título", "TÍTULO"),
            tipo=obrigatorio(row, "tipo", "TIPO").upper(),
            pedido=safe_str(row.get("pedido")),
            deposito=dep_date.date() if pd.notna(dep_date) else None,
            concessao=conc_date.date() if pd.notna(conc_date) else None,
            descricao=safe_str(row.get("descrição")),
            diferencial_tecnologico=safe_str(row.get("diferencial_tecnológico")),
            inventores=safe_str(row.get("inventores")),
            ano=safe_int(row.get("ano")),
        )

    relatorios.append(processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir_vitrine))
    return relatorios
