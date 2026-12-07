import os

from sqlalchemy.orm import Session
from app import models
from scripts.importers.utils import (
    Relatorio, ler_aba, obrigatorio, obrigatorio_int, processar, safe_float, safe_int, safe_str,
)


def importar_projetos_finep(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa os dados da tabela de Projetos UFPI FINEP.
    A linha de total no fim da planilha não tem título e sai como descartada."""
    aba = "Projetos UFPI FINEP 2025"
    rel = Relatorio("Projetos FINEP", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.ProjetoFinep(
            titulo=obrigatorio(row, "projeto", "PROJETO"),
            id=obrigatorio_int(row, "n", "Nº"),
            edital=safe_str(row.get("editalchamada")),
            linha_area=safe_str(row.get("linhaárea")),
            valor=safe_float(row.get("valor")),
            status=safe_str(row.get("situação")),
            coordenador=safe_str(row.get("coordenador")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]


def importar_projetos_pdi(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa projetos PD&I da primeira aba de PROJETOS_PDI.xlsx.
    Linhas sem título (coluna 'PROJETOS') são descartadas e contadas."""
    rel = Relatorio("Projetos PD&I", f"{os.path.basename(caminho_xlsx)} › 1ª aba")

    def construir(row):
        return models.ProjetoPDI(
            titulo=obrigatorio(row, "projetos", "PROJETOS"),
            registro=safe_str(row.get("registro")),
            coordenador=safe_str(row.get("coordenadores")),
            natureza=safe_str(row.get("natureza")),
            area=safe_str(row.get("área_do_conhecimento")),
            centro=safe_str(row.get("centro")),
            modalidade=safe_str(row.get("modalidade")),
            agencia_fomento=safe_str(row.get("agência_de_fomento")),
            valor_total=safe_float(row.get("valor_total")),
            ano_inicio=safe_int(row.get("anoi")),
            ano_fim=safe_int(row.get("anof")),
            situacao=safe_str(row.get("situação")),
        )

    return [processar(ler_aba(caminho_xlsx, 0, rel), rel, db, construir)]
