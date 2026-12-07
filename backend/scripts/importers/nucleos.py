import os

from sqlalchemy.orm import Session
from app import models
from scripts.importers.utils import (
    Relatorio, ler_aba, obrigatorio, obrigatorio_int, processar, safe_int, safe_str,
)


def importar_nucleos(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa núcleos de pesquisa da aba 'Página1'.
    Apenas as colunas relevantes são mapeadas: denominação, situação,
    centro/campus, vinculação, ano da resolução e coordenador.
    """
    aba = "Página1"
    rel = Relatorio("Núcleos de Pesquisa", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.NucleoPesquisa(
            denominacao=obrigatorio(row, "denominação", "DENOMINAÇÃO"),
            id=obrigatorio_int(row, "n", "Nº"),
            situacao=safe_str(row.get("situação")),
            centro_campus=safe_str(row.get("centrocampuspróreitoria")),
            vinculacao=safe_str(row.get("vinculação")),
            ano_resolucao=safe_int(row.get("ano_da_resolução")),
            coordenador=safe_str(row.get("coordenador")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]
