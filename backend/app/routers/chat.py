"""Conversa com o assistente (CHT-18 e CHT-19). Rotas públicas e anônimas.

O id da sessão é um UUID aleatório e não há listagem de sessões. O id é o acesso:
quem recebe o endereço /assistente/{id} lê e altera a conversa.

Rotas, sob /chat (422 quando o corpo ou o campo é inválido):

    GET    /situacao                       {disponivel, mensagem}
    POST   /sessoes                        cria; 201 {id}; 503 indisponível
    GET    /sessoes/{id}                   {id, titulo, mensagens}; 404
    PATCH  /sessoes/{id}                   {titulo}; 200 {id, titulo}; 404
    DELETE /sessoes/{id}                   204; 404
    POST   /sessoes/{id}/mensagens         {texto}; fluxo abaixo; 404, 503 indisponível
    PUT    .../mensagens/{n}/avaliacao     {nota: -1|0|1}; 204; 404

Mensagem: {id, papel, texto, fontes, encaminhada, avaliacao}, com as fontes como
dado, fora do texto. Pergunta sem resposta em seguida foi interrompida ou falhou;
reenviar o mesmo texto, sendo ela a última, responde sem duplicá-la.

Resposta a POST /chat/sessoes/{id}/mensagens (text/event-stream). Cada evento é
`data: {"type": ..., "content": ...}`; o cliente ignora tipos que não conhece.

    stage    etapa atual: "buscando", "fila" (modelo ocupado) ou "gerando"
    sources  trechos consultados, antes da geração: [{n, documento, pagina, url, citada}]
    token    pedaço do texto, só para exibição provisória
    message  mensagem final gravada; substitui os pedaços e as fontes anteriores
    error    frase para a pessoa; não há message depois

`data: [DONE]` encerra o fluxo, e `: vivo` mantém a conexão aberta. Fechar a
conexão cancela a geração.
"""
import asyncio
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import models
from app.chatbot import interruptor, orientacoes
from app.chatbot.busca import buscar
from app.chatbot.fluxo import montar_fluxo
from app.chatbot.gerador import GeradorOllama, GeradorResposta
from app.database import SessionLocal
from app.dependencies import get_db

router = APIRouter(prefix="/chat", tags=["Assistente"])
log = logging.getLogger(__name__)

INTERVALO_VIVO = 10  # segundos sem evento até mandar um comentário
FALHA = "Não foi possível responder agora. Tente novamente em instantes."
_ocupadas = 0


def _indisponivel(db: Session) -> HTTPException:
    return HTTPException(status_code=503, detail=interruptor.atual(db).mensagem)


def exigir_ativo(db: Session = Depends(get_db)):
    """Desligado pelo administrador ou parado pelo teto diário: o modelo não é chamado."""
    if not interruptor.disponivel(db):
        raise _indisponivel(db)


def get_fabrica():
    """Fábrica de sessões: o fluxo vive mais que a requisição."""
    return SessionLocal


def get_gerador() -> GeradorResposta:
    return GeradorOllama()


def get_buscador(fabrica=Depends(get_fabrica)):
    def procurar(consulta: str):
        with fabrica() as db:
            return buscar(db, consulta)
    return procurar


class Pergunta(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


class Titulo(BaseModel):
    titulo: str = Field(min_length=1, max_length=80)


class Avaliacao(BaseModel):
    nota: int = Field(ge=-1, le=1)


def _sessao(db: Session, sessao_id: str) -> models.ChatSessao:
    sessao = db.get(models.ChatSessao, sessao_id)
    if not sessao:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    return sessao


def _mensagens(db: Session, sessao_id: str):
    return (db.query(models.ChatMensagem).filter_by(sessao_id=sessao_id)
            .order_by(models.ChatMensagem.id).all())


def _saida(m: models.ChatMensagem) -> dict:
    return {"id": m.id, "papel": m.papel, "texto": m.texto, "fontes": m.fontes or [],
            "encaminhada": m.encaminhada, "avaliacao": m.avaliacao}


def _historico(mensagens, trocas: int) -> list[dict]:
    """Últimas trocas completas; pergunta sem resposta (interrompida) fica de fora."""
    pares = [
        {"pergunta": p.texto, "resposta": r.texto, "consulta": r.consulta or p.texto}
        for p, r in zip(mensagens, mensagens[1:])
        if p.papel == "usuario" and r.papel == "assistente"
    ]
    return pares[-trocas:] if trocas > 0 else []


def _apagar(db: Session, ids: list[str]):
    db.query(models.ChatMensagem).filter(models.ChatMensagem.sessao_id.in_(ids)).delete()
    db.query(models.ChatSessao).filter(models.ChatSessao.id.in_(ids)).delete()


def limpar_antigas(db: Session):
    """Retenção em dias definida por CHAT_RETENCAO_DIAS; sem ela, nada é apagado."""
    if not (dias := int(os.getenv("CHAT_RETENCAO_DIAS") or 0)):
        return
    limite = datetime.utcnow() - timedelta(days=dias)
    velhas = [i for (i,) in db.query(models.ChatSessao.id)
              .filter(models.ChatSessao.atualizada_em < limite)]
    if velhas:
        _apagar(db, velhas)


@router.get("/situacao")
def situacao(db: Session = Depends(get_db)):
    livre = interruptor.disponivel(db)
    return {"disponivel": livre, "mensagem": None if livre else interruptor.atual(db).mensagem}


@router.post("/sessoes", status_code=201, dependencies=[Depends(exigir_ativo)])
def criar(db: Session = Depends(get_db)):
    limpar_antigas(db)
    sessao = models.ChatSessao(id=str(uuid.uuid4()))
    db.add(sessao)
    db.commit()
    return {"id": sessao.id}


@router.get("/sessoes/{sessao_id}")
def ler(sessao_id: str, db: Session = Depends(get_db)):
    sessao = _sessao(db, sessao_id)
    return {"id": sessao.id, "titulo": sessao.titulo,
            "mensagens": [_saida(m) for m in _mensagens(db, sessao_id)]}


@router.patch("/sessoes/{sessao_id}")
def renomear(sessao_id: str, corpo: Titulo, db: Session = Depends(get_db)):
    sessao = _sessao(db, sessao_id)
    if not (titulo := corpo.titulo.strip()):
        raise HTTPException(status_code=422, detail="Escreva um título")
    sessao.titulo = titulo  # não conta como atividade: atualizada_em fica
    db.commit()
    return {"id": sessao.id, "titulo": titulo}


@router.delete("/sessoes/{sessao_id}", status_code=204)
def apagar(sessao_id: str, db: Session = Depends(get_db)):
    _apagar(db, [_sessao(db, sessao_id).id])
    db.commit()
    return Response(status_code=204)


@router.put("/sessoes/{sessao_id}/mensagens/{mensagem_id}/avaliacao", status_code=204)
def avaliar(sessao_id: str, mensagem_id: int, corpo: Avaliacao, db: Session = Depends(get_db)):
    mensagem = db.get(models.ChatMensagem, mensagem_id)
    if not mensagem or mensagem.sessao_id != sessao_id or mensagem.papel != "assistente":
        raise HTTPException(status_code=404, detail="Mensagem não encontrada")
    mensagem.avaliacao = corpo.nota or None
    db.commit()
    return Response(status_code=204)


@asynccontextmanager
async def _vaga(avisar):
    """Limita gerações simultâneas (CHAT_SIMULTANEAS): o modelo local não aguenta várias."""
    global _ocupadas
    limite = int(os.getenv("CHAT_SIMULTANEAS") or 1)
    if _ocupadas >= limite:
        avisar()
    while _ocupadas >= limite:
        await asyncio.sleep(0.25)
    _ocupadas += 1
    try:
        yield
    finally:
        _ocupadas -= 1


def _evento(tipo: str, conteudo) -> str:
    return f"data: {json.dumps({'type': tipo, 'content': conteudo}, ensure_ascii=False)}\n\n"


def _gravar_resposta(fabrica, sessao_id: str, estado: dict) -> dict | None:
    with fabrica() as db:
        sessao = db.get(models.ChatSessao, sessao_id)
        if not sessao:  # apagada enquanto o modelo respondia
            return None
        geracao = estado.get("geracao")
        mensagem = models.ChatMensagem(
            sessao_id=sessao_id, papel="assistente", texto=estado["texto"],
            consulta=estado["consulta"], fontes=estado["fontes"],
            encaminhada=estado["encaminhada"],
            tokens_entrada=geracao.tokens_entrada if geracao else None,
            tokens_saida=geracao.tokens_saida if geracao else None,
        )
        sessao.atualizada_em = datetime.utcnow()
        db.add(mensagem)
        db.commit()
        return _saida(mensagem)


async def _transmitir(fluxo, entrada: dict, fabrica, sessao_id: str):
    fila: asyncio.Queue = asyncio.Queue()

    async def produzir():
        try:
            estado = {}
            partes = fluxo.astream(entrada, stream_mode=["custom", "values"], version="v2")
            async for parte in partes:
                if parte["type"] == "custom":
                    fila.put_nowait(_evento(*parte["data"]))
                else:
                    estado = parte["data"]
            if final := await asyncio.to_thread(_gravar_resposta, fabrica, sessao_id, estado):
                fila.put_nowait(_evento("message", final))
        except Exception:
            log.exception("Falha ao responder")  # o detalhe fica só no log
            fila.put_nowait(_evento("error", FALHA))
        finally:
            fila.put_nowait(None)

    tarefa = asyncio.create_task(produzir())
    try:
        while True:
            try:
                item = await asyncio.wait_for(fila.get(), INTERVALO_VIVO)
            except asyncio.TimeoutError:
                yield ": vivo\n\n"
                continue
            if item is None:
                break
            yield item
        yield "data: [DONE]\n\n"
    finally:
        tarefa.cancel()  # quem perguntou fechou a página: para de gerar


@router.post("/sessoes/{sessao_id}/mensagens", dependencies=[Depends(exigir_ativo)])
def perguntar(
    sessao_id: str,
    corpo: Pergunta,
    db: Session = Depends(get_db),
    fabrica=Depends(get_fabrica),
    buscador=Depends(get_buscador),
    gerador: GeradorResposta = Depends(get_gerador),
):
    texto = corpo.texto.strip()
    if not texto:
        raise HTTPException(status_code=422, detail="Escreva uma pergunta")
    sessao = _sessao(db, sessao_id)
    if not interruptor.contar_pergunta(db):
        raise _indisponivel(db)
    mensagens = _mensagens(db, sessao_id)
    historico = _historico(mensagens, int(os.getenv("CHAT_TROCAS") or 3))
    # Nova tentativa da pergunta que ficou sem resposta: não grava outra vez.
    repetida = bool(mensagens) and mensagens[-1].papel == "usuario" and mensagens[-1].texto == texto
    sessao.titulo = sessao.titulo or texto[:80]
    sessao.atualizada_em = datetime.utcnow()
    if not repetida:
        db.add(models.ChatMensagem(sessao_id=sessao_id, papel="usuario", texto=texto))
    db.commit()
    vigente = orientacoes.atual(db)
    fluxo = montar_fluxo(buscador, gerador, orientacoes=vigente.instrucoes if vigente else "",
                         vaga=_vaga)
    return StreamingResponse(
        _transmitir(fluxo, {"pergunta": texto, "historico": historico},
                    fabrica, sessao_id),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )
