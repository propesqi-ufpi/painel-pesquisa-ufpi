"""Biblioteca do chatbot (CHT-14). Todas as rotas são só para administradores."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.auth import exigir_admin
from app.chatbot import biblioteca, interruptor, orientacoes
from app.chatbot.armazenamento import get_armazenamento
from app.dependencies import get_db

router = APIRouter(prefix="/chatbot/documentos", tags=["Biblioteca do chatbot"],
                   dependencies=[Depends(exigir_admin)])

Tipo = Literal["edital", "aditivo", "resolucao", "outro"]
Programa = Literal["pibic", "pibiti", "pibic-em"]
_D = models.ChatDocumento


class Alteracao(BaseModel):
    titulo: str | None = Field(None, min_length=3, max_length=300)
    tipo: Tipo | None = None
    programa: Programa | None = None
    data_publicacao: date | None = None
    url_oficial: str | None = Field(None, pattern=r"^https?://")
    ativo: bool | None = None


def _saida(doc, trechos: int) -> dict:
    campos = ("id", "titulo", "tipo", "programa", "data_publicacao", "url_oficial",
              "ativo", "chave", "tamanho", "estado", "atualizado_por", "atualizado_em")
    return {**{c: getattr(doc, c) for c in campos}, "trechos": trechos}


def _contar(db: Session, doc) -> int:
    return db.query(models.DocTrecho).filter_by(documento_id=doc.id).count()


def _achar(db: Session, documento_id: int):
    doc = db.get(_D, documento_id)
    # As informações provisórias não são um arquivo: só mudam pela própria tela.
    if doc is None or doc.tipo == orientacoes.TIPO:
        raise HTTPException(404, "Documento não encontrado")
    return doc


def _ler_pdf(arquivo: UploadFile) -> bytes:
    dados = arquivo.file.read(biblioteca.TAMANHO_MAXIMO + 1)
    try:
        biblioteca.conferir_pdf(dados)
    except biblioteca.ArquivoInvalido as erro:
        raise HTTPException(422, str(erro))
    return dados


@router.get("")
def listar(db: Session = Depends(get_db)):
    T = models.DocTrecho
    contagem = dict(db.query(T.documento_id, func.count()).group_by(T.documento_id).all())
    docs = db.query(_D).filter(_D.tipo != orientacoes.TIPO).order_by(_D.data_publicacao.desc(), _D.titulo).all()
    return [_saida(d, contagem.get(d.id, 0)) for d in docs]


@router.post("", status_code=201)
def enviar(
    arquivo: UploadFile = File(...),
    titulo: str = Form(..., min_length=3, max_length=300),
    tipo: Tipo = Form(...),
    programa: Programa | None = Form(None),
    data_publicacao: date | None = Form(None),
    url_oficial: str | None = Form(None, pattern=r"^https?://"),
    db: Session = Depends(get_db),
    armazenamento=Depends(get_armazenamento),
    usuario: dict = Depends(exigir_admin),
):
    dados = _ler_pdf(arquivo)
    arquivo_info = biblioteca.descrever_arquivo(dados)
    if db.query(_D).filter_by(sha256=arquivo_info["sha256"]).first():
        raise HTTPException(409, "Este arquivo já está na biblioteca")
    doc = _D(titulo=titulo, tipo=tipo, programa=programa, data_publicacao=data_publicacao,
             url_oficial=url_oficial, ativo=False,  # só responde ao público depois de conferido
             chave=biblioteca.chave_livre(db, armazenamento, arquivo.filename or ""),
             atualizado_por=usuario["sub"], **arquivo_info)
    armazenamento.gravar(doc.chave, dados)
    db.add(doc)
    db.flush()
    trechos = biblioteca.indexar(db, doc, armazenamento)
    db.commit()
    return _saida(doc, trechos)


@router.patch("/{documento_id}")
def alterar(documento_id: int, alteracao: Alteracao, db: Session = Depends(get_db),
            armazenamento=Depends(get_armazenamento), usuario: dict = Depends(exigir_admin)):
    doc = _achar(db, documento_id)
    mudancas = alteracao.model_dump(exclude_unset=True)
    for campo in ("titulo", "tipo", "ativo"):
        if campo in mudancas and mudancas[campo] is None:
            raise HTTPException(422, f"{campo} não pode ficar vazio")
    for campo, valor in mudancas.items():
        setattr(doc, campo, valor)
    doc.atualizado_por = usuario["sub"]
    if "titulo" in mudancas:  # o título entra na busca
        biblioteca.indexar(db, doc, armazenamento)
    db.commit()
    return _saida(doc, _contar(db, doc))


@router.put("/{documento_id}/arquivo")
def substituir(documento_id: int, arquivo: UploadFile = File(...), db: Session = Depends(get_db),
               armazenamento=Depends(get_armazenamento), usuario: dict = Depends(exigir_admin)):
    doc = _achar(db, documento_id)
    dados = _ler_pdf(arquivo)
    antiga = doc.chave
    nova = biblioteca.chave_livre(db, armazenamento, arquivo.filename or antiga)
    armazenamento.gravar(nova, dados)
    for campo, valor in biblioteca.descrever_arquivo(dados).items():
        setattr(doc, campo, valor)
    doc.chave, doc.texto_revisado, doc.atualizado_por = nova, None, usuario["sub"]
    trechos = biblioteca.indexar(db, doc, armazenamento)
    db.commit()
    armazenamento.apagar(antiga)  # só depois de o banco apontar para o novo
    return _saida(doc, trechos)


@router.post("/{documento_id}/reindexar")
def reindexar(documento_id: int, db: Session = Depends(get_db), armazenamento=Depends(get_armazenamento)):
    doc = _achar(db, documento_id)
    trechos = biblioteca.indexar(db, doc, armazenamento)
    db.commit()
    return _saida(doc, trechos)


@router.get("/{documento_id}/texto")
def texto_extraido(documento_id: int, db: Session = Depends(get_db)):
    """O que a busca enxerga, para conferir antes de ativar."""
    doc = _achar(db, documento_id)
    trechos = db.query(models.DocTrecho).filter_by(documento_id=doc.id).order_by(models.DocTrecho.id)
    return [{"pagina": t.pagina, "texto": t.texto} for t in trechos]


@router.get("/{documento_id}/arquivo")
def baixar(documento_id: int, db: Session = Depends(get_db), armazenamento=Depends(get_armazenamento)):
    doc = _achar(db, documento_id)
    if not armazenamento.existe(doc.chave):
        raise HTTPException(404, "Arquivo não encontrado no armazenamento")
    return Response(armazenamento.ler(doc.chave), media_type="application/pdf")


@router.delete("/{documento_id}", status_code=204)
def excluir(documento_id: int, db: Session = Depends(get_db), armazenamento=Depends(get_armazenamento)):
    doc = _achar(db, documento_id)
    chave = doc.chave
    db.query(models.DocTrecho).filter_by(documento_id=doc.id).delete()
    db.delete(doc)
    db.commit()
    armazenamento.apagar(chave)


router_orientacoes = APIRouter(prefix="/chatbot/orientacoes", tags=["Biblioteca do chatbot"],
                               dependencies=[Depends(exigir_admin)])


class Orientacoes(BaseModel):
    # Os limites protegem a janela de contexto do modelo.
    instrucoes: str = Field("", max_length=2000)
    informacoes: str = Field("", max_length=8000)


def _versao(v) -> dict:
    return {c: getattr(v, c) for c in ("id", "instrucoes", "informacoes", "atualizado_por", "atualizado_em")}


@router_orientacoes.get("")
def ler_orientacoes(db: Session = Depends(get_db)):
    O = models.ChatOrientacao
    versoes = [_versao(v) for v in db.query(O).order_by(O.id.desc()).limit(20)]
    vigente = versoes[0] if versoes else {"instrucoes": "", "informacoes": ""}
    return {**vigente, "historico": versoes[1:]}


@router_orientacoes.put("")
def salvar_orientacoes(corpo: Orientacoes, db: Session = Depends(get_db),
                       usuario: dict = Depends(exigir_admin)):
    versao = orientacoes.salvar(db, corpo.instrucoes, corpo.informacoes, usuario["sub"])
    db.commit()
    return _versao(versao)


router_interruptor = APIRouter(prefix="/chatbot/interruptor", tags=["Biblioteca do chatbot"],
                               dependencies=[Depends(exigir_admin)])


class Interruptor(BaseModel):
    """Só o que for enviado muda."""
    ligado: bool = False
    mensagem: str = Field("", max_length=500)
    teto_diario: int = Field(0, ge=0, le=100_000)


def _interruptor(db: Session) -> dict:
    C = models.ChatConfiguracao
    campos = ("ligado", "mensagem", "teto_diario", "atualizado_por", "atualizado_em")
    historico = [{c: getattr(v, c) for c in ("id", *campos)}
                 for v in db.query(C).order_by(C.id.desc()).limit(20)]
    vigente = interruptor.atual(db)
    return {**{c: getattr(vigente, c) for c in campos},
            "disponivel": interruptor.disponivel(db),
            "perguntas_hoje": interruptor.perguntas_hoje(db), "historico": historico}


@router_interruptor.get("")
def ler_interruptor(db: Session = Depends(get_db)):
    return _interruptor(db)


@router_interruptor.patch("")
def alterar_interruptor(corpo: Interruptor, db: Session = Depends(get_db),
                        usuario: dict = Depends(exigir_admin)):
    interruptor.alterar(db, usuario["sub"], **corpo.model_dump(exclude_unset=True))
    db.commit()
    return _interruptor(db)
