import os

from sqlalchemy.orm import Session
from app import models
from scripts.importers.utils import Relatorio, ler_aba, obrigatorio, processar, safe_str


def importar_bolsistas(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa bolsistas de produtividade da aba '2025'."""
    aba = "2025"
    rel = Relatorio("Bolsistas", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.Bolsista(
            nome=obrigatorio(row, "nome", "NOME"),
            nivel=safe_str(row.get("nível")),
            modalidade=safe_str(row.get("modalidade")),
            campus_centro=safe_str(row.get("campuscentro")),
            orgao=safe_str(row.get("órgão")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]


def importar_grupos(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa grupos de pesquisa da aba 'GRUPOS DE PESQUISA'.
    Colunas unnamed (vazias) são ignoradas automaticamente via .get().
    """
    aba = "GRUPOS DE PESQUISA"
    rel = Relatorio("Grupos de Pesquisa", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.GrupoPesquisa(
            nome_grupo=obrigatorio(row, "nome_do_grupo", "NOME DO GRUPO"),
            nome_lider=safe_str(row.get("nome_do_líder")),
            instituicao=safe_str(row.get("instituição")),
            area_predominante=safe_str(row.get("área_predominante")),
            ultimo_envio=safe_str(row.get("último_envio")),
            status=safe_str(row.get("situação")),
            link_acesso=safe_str(row.get("link_de_acesso")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]
