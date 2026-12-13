"""Regras da biblioteca: registrar um PDF e (re)indexar seus trechos."""
import hashlib
import io
import re

from sqlalchemy.orm import Session

from app import models
from app.chatbot.ingestao import dividir, ler_paginas

TAMANHO_MAXIMO = 15 * 1024 * 1024


class ArquivoInvalido(ValueError):
    pass


def conferir_pdf(dados: bytes) -> None:
    if len(dados) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("o arquivo passa de 15 MB")
    if not dados.startswith(b"%PDF"):
        raise ArquivoInvalido("o arquivo não é um PDF")


def chave_livre(db: Session, armazenamento, nome: str) -> str:
    """Nome seguro e que não sobrescreve nada já guardado."""
    base = re.sub(r"[^\w .()-]+", "_", nome.rsplit("/")[-1]).strip(" .") or "documento"
    base = re.sub(r"\.pdf$", "", base, flags=re.I)[:200]
    chave, n = f"{base}.pdf", 1
    while armazenamento.existe(chave) or db.query(models.ChatDocumento).filter_by(chave=chave).first():
        n += 1
        chave = f"{base} ({n}).pdf"
    return chave


def descrever_arquivo(dados: bytes) -> dict:
    return {"sha256": hashlib.sha256(dados).hexdigest(), "tamanho": len(dados)}


def indexar(db: Session, doc: models.ChatDocumento, armazenamento) -> int:
    """Substitui os trechos do documento. Não faz commit."""
    db.query(models.DocTrecho).filter_by(documento_id=doc.id).delete()
    try:
        trechos = dividir(ler_paginas(io.BytesIO(armazenamento.ler(doc.chave)), doc.texto_revisado))
    except Exception:
        doc.estado = "erro"
        return 0
    db.add_all(
        models.DocTrecho(documento_id=doc.id, documento=doc.titulo, pagina=t.pagina,
                         secao=t.secao and t.secao[:300], texto=t.texto)
        for t in trechos
    )
    doc.estado = "indexado" if trechos else "sem_texto"
    return len(trechos)
