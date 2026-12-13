"""Documentos → trechos com documento, página e seção (CHT-03)."""
import re
from dataclasses import dataclass
from typing import BinaryIO

from pypdf import PdfReader

TAMANHO = 800
SOBREPOSICAO = 150

# "3. DOS REQUISITOS", "CAPÍTULO II", "ANEXO V"
_SECAO = re.compile(r"^\s*(\d{1,2}\.\s+[A-ZÀ-Ú][A-ZÀ-Ú ,()/\-–]{5,}|(?:CAPÍTULO|ANEXO)\s+\S+.*)$")


@dataclass
class Trecho:
    pagina: int
    secao: str | None
    texto: str


def ler_paginas(pdf: BinaryIO, texto_revisado: str | None = None) -> list[str]:
    """Texto por página. O texto revisado (OCR ou correção) tem prioridade."""
    if texto_revisado:
        paginas = texto_revisado.split("\f")
        return paginas[:-1] if not paginas[-1].strip() else paginas
    return [p.extract_text() or "" for p in PdfReader(pdf).pages]


def dividir(paginas: list[str], tamanho: int = TAMANHO, sobreposicao: int = SOBREPOSICAO) -> list[Trecho]:
    """Agrupa linhas em trechos de ~`tamanho` caracteres, sem cruzar página."""
    trechos: list[Trecho] = []
    secao = None
    for numero, pagina in enumerate(paginas, start=1):
        atual: list[str] = []
        secao_do_trecho = secao
        novas = 0  # linhas ainda não gravadas (a sobreposição não conta)

        def fechar():
            trechos.append(Trecho(numero, secao_do_trecho, "\n".join(atual)))

        for linha in pagina.splitlines():
            linha = re.sub(r"[ \t]+", " ", linha).strip()
            if not linha:
                continue
            if _SECAO.match(linha):
                secao = linha
            if novas and sum(len(x) + 1 for x in atual) + len(linha) > tamanho:
                fechar()
                cauda: list[str] = []
                while atual and sum(len(x) + 1 for x in cauda) + len(atual[-1]) <= sobreposicao:
                    cauda.insert(0, atual.pop())
                atual, novas, secao_do_trecho = cauda, 0, secao
            if not novas and _SECAO.match(linha):
                secao_do_trecho = secao
            atual.append(linha)
            novas += 1
        if novas:
            fechar()
    return trechos
