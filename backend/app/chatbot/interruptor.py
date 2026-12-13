"""Liga e desliga o assistente, com teto diário de perguntas (CHT-17).

A configuração vale a partir da próxima requisição, sem novo deploy. Cada mudança
é uma linha nova, que registra quem fez e quando. Sem nenhuma, está desligado.
"""
from datetime import date, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models

MENSAGEM_PADRAO = (
    "O assistente está indisponível no momento. Procure a Coordenadoria de Pesquisa e "
    "Inovação (CPESI/PROPESQI) pelo e-mail pesquisa@ufpi.edu.br."
)


def atual(db: Session) -> models.ChatConfiguracao:
    C = models.ChatConfiguracao
    return db.query(C).order_by(C.id.desc()).first() or C(
        ligado=False, mensagem=MENSAGEM_PADRAO, teto_diario=0)


def alterar(db: Session, usuario: str, **mudancas) -> None:
    """Grava uma versão com o que mudou; o resto vem da vigente. Não faz commit."""
    vigente = atual(db)
    campos = {c: getattr(vigente, c) for c in ("ligado", "mensagem", "teto_diario")}
    campos.update(mudancas)
    campos["mensagem"] = campos["mensagem"].strip() or MENSAGEM_PADRAO
    db.add(models.ChatConfiguracao(**campos, atualizado_por=usuario))


def hoje() -> date:
    return (datetime.utcnow() - timedelta(hours=3)).date()  # Teresina, sem horário de verão


def perguntas_hoje(db: Session) -> int:
    uso = db.get(models.ChatUso, hoje())
    return uso.perguntas if uso else 0


def disponivel(db: Session) -> bool:
    c = atual(db)
    return c.ligado and not (c.teto_diario and perguntas_hoje(db) >= c.teto_diario)


def contar_pergunta(db: Session) -> bool:
    """Soma uma pergunta ao dia; False se o teto já foi atingido. Faz commit."""
    U, dia, teto = models.ChatUso, hoje(), atual(db).teto_diario
    if not db.get(U, dia):
        try:
            db.add(U(dia=dia, perguntas=0))
            db.commit()
        except IntegrityError:  # outra requisição criou o dia primeiro
            db.rollback()
    # Uma só instrução: perguntas simultâneas não passam do teto.
    consulta = db.query(U).filter(U.dia == dia)
    if teto:
        consulta = consulta.filter(U.perguntas < teto)
    contou = consulta.update({U.perguntas: U.perguntas + 1}, synchronize_session=False)
    db.commit()
    return bool(contou)
