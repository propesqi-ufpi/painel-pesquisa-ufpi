"""Texto que o administrador mantém junto da biblioteca.

`instrucoes` (formato e tom) vão para o system prompt. `informacoes` (fatos ainda
sem documento oficial) viram trechos pesquisáveis: só assim passam pelo limiar e
podem ser citadas. Cada gravação é uma versão nova.
"""
import hashlib
import re
from datetime import date

from sqlalchemy.orm import Session

from app import models
from app.chatbot.ingestao import dividir

TIPO = "informacoes"
TITULO = "Informações provisórias da PROPESQI"
_CHAVE = "informacoes-provisorias"


def atual(db: Session) -> models.ChatOrientacao | None:
    return db.query(models.ChatOrientacao).order_by(models.ChatOrientacao.id.desc()).first()


def salvar(db: Session, instrucoes: str, informacoes: str, usuario: str) -> models.ChatOrientacao:
    """Guarda a versão e atualiza o que a busca enxerga. Não faz commit."""
    versao = models.ChatOrientacao(instrucoes=instrucoes.strip(), informacoes=informacoes.strip(),
                                   atualizado_por=usuario)
    db.add(versao)
    _publicar(db, versao.informacoes, usuario)
    db.flush()
    return versao


def _publicar(db: Session, texto: str, usuario: str) -> None:
    doc = db.query(models.ChatDocumento).filter_by(chave=_CHAVE).first()
    if doc:
        db.query(models.DocTrecho).filter_by(documento_id=doc.id).delete()
    if not texto:
        if doc:
            db.delete(doc)
        return
    if not doc:
        doc = models.ChatDocumento(chave=_CHAVE, tipo=TIPO, titulo=TITULO)
        db.add(doc)
    dados = texto.encode()
    doc.sha256, doc.tamanho = hashlib.sha256(dados).hexdigest(), len(dados)
    doc.data_publicacao, doc.estado, doc.ativo = date.today(), "indexado", True
    doc.atualizado_por = usuario
    db.flush()
    # Um parágrafo por trecho: assuntos diferentes não se diluem.
    for paragrafo in re.split(r"\n\s*\n", texto):
        for t in dividir([paragrafo]):
            db.add(models.DocTrecho(documento_id=doc.id, documento=TITULO, pagina=1, texto=t.texto))
