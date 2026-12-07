import os

from sqlalchemy.orm import Session
from app import models
from scripts.importers.utils import Relatorio, ler_aba, obrigatorio, processar, safe_int, safe_str


def importar_laboratorios(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa laboratórios da aba 'LABORATÓRIOS'."""
    aba = "LABORATÓRIOS"
    rel = Relatorio("Laboratórios", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.Laboratorio(
            nome=obrigatorio(row, "nome", "NOME"),
            sigla=safe_str(row.get("sigla")),
            centro_campi=safe_str(row.get("centrocampi")),
            endereco=safe_str(row.get("endereço")),
            responsavel=safe_str(row.get("responsável")),
            email=safe_str(row.get("email")),
            site=safe_str(row.get("site")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]


def importar_incubadas(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa empresas incubadas da aba 'INBATE'.
    Várias colunas têm baixo preenchimento (cidade, períodos, investimento);
    só o nome do projeto é obrigatório.
    """
    aba = "INBATE"
    rel = Relatorio("Empresas Incubadas", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.EmpresaIncubada(
            nome_projeto=obrigatorio(row, "nome_dos_projetos_incubados", "NOME DOS PROJETOS INCUBADOS"),
            tipo_produto_servico=safe_str(row.get("tipo_de_produtoserviços_desenvolvidos")),
            objetivo=safe_str(row.get("objetivo")),
            equipe_projeto=safe_str(row.get("equipe_do_projeto")),
            departamento_coordenador=safe_str(row.get("departamentos_dos_coordenadores")),
            cidade_estado=safe_str(row.get("cidadeestado")),
            periodo_inicio=safe_str(row.get("período_de_início_de_incubação_do_projeto")),
            periodo_final=safe_str(row.get("período_final_de_incubação_do_projeto")),
            tipo_empresa=safe_str(row.get("tipo_de_empresas")),
            contato=safe_str(row.get("contato")),
            investimento=safe_str(row.get("investimento")),
            incubadora=safe_str(row.get("incubadora")),
            graduada=safe_str(row.get("contagem_de_tipo_de_empresas_para_empresa_graduada")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]


def importar_pos_graduacao(caminho_xlsx: str, db: Session) -> list[Relatorio]:
    """Importa programas de pós-graduação da aba 'PÓS-GRADUAÇÃO'.
    CODIGO CURSO está vazio na planilha — sempre None.
    CONCEITO CAPES vem da coluna 'conceito_capes_os_que_possuem'.
    """
    aba = "PÓS-GRADUAÇÃO"
    rel = Relatorio("Pós-Graduação", f"{os.path.basename(caminho_xlsx)} › {aba}")

    def construir(row):
        return models.PosGraduacao(
            programa=obrigatorio(row, "programa", "PROGRAMA"),
            id=safe_int(row.get("item")),
            codigo_curso=safe_str(row.get("codigo_curso")),
            nome_curso=safe_str(row.get("nome_do_curso")),
            fone=safe_str(row.get("fone")),
            email=safe_str(row.get("email")),
            centro=safe_str(row.get("centro")),
            tipo=safe_str(row.get("tipo")),
            modalidade=safe_str(row.get("modalidade")),
            nivel=safe_str(row.get("nível")),
            conceito_capes=safe_int(row.get("conceito_capes_os_que_possuem")),
        )

    return [processar(ler_aba(caminho_xlsx, aba, rel), rel, db, construir)]
