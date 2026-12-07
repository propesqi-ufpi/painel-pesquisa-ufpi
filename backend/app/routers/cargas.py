from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models
from app.auth import exigir_admin
from app.dependencies import get_db

router = APIRouter(prefix="/cargas", tags=["Cargas"])

_C = models.Carga


def _resumo(carga) -> dict:
    return {
        "id": carga.id,
        "realizada_em": carga.realizada_em.isoformat() + "Z",
        "autor": carga.autor,
        "arquivos": [a.strip() for a in (carga.arquivos or "").split(",") if a.strip()],
        "avisos": (carga.relatorio or {}).get("avisos"),
    }


@router.get("")
def listar_cargas(db: Session = Depends(get_db), _: dict = Depends(exigir_admin)):
    """Histórico de importações, da mais recente para a mais antiga (só administradores)."""
    return [_resumo(c) for c in db.query(_C).order_by(_C.realizada_em.desc(), _C.id.desc()).all()]


def _com_relatorio(carga):
    if carga is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carga não encontrada")
    if carga.relatorio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Esta carga foi feita antes do relatório de qualidade existir")
    return {**_resumo(carga), "relatorio": carga.relatorio}


# /ultima antes de /{id} para não ser capturada pelo parâmetro
@router.get("/ultima/qualidade")
def qualidade_da_ultima(db: Session = Depends(get_db), _: dict = Depends(exigir_admin)):
    """Relatório de qualidade da carga mais recente (só administradores)."""
    return _com_relatorio(db.query(_C).order_by(_C.realizada_em.desc(), _C.id.desc()).first())


@router.get("/{carga_id}/qualidade")
def qualidade_da_carga(carga_id: int, db: Session = Depends(get_db), _: dict = Depends(exigir_admin)):
    return _com_relatorio(db.get(_C, carga_id))
