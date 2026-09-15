from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models import (
    Alerta,
    AnaliseModelo,
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    PontoAcesso,
    RegistroAcesso,
)
from app.schemas.contracts import AlertaListItem, AlertaStatusUpdate
from app.services.rules import resolve_movement

router = APIRouter(prefix="/alerts", tags=["alertas"])


def _load_options():
    analysis_access = joinedload(Alerta.analise).joinedload(AnaliseModelo.acesso)
    return (
        joinedload(Alerta.analise).joinedload(AnaliseModelo.modelo),
        analysis_access.joinedload(RegistroAcesso.cartao).joinedload(CartaoRFID.pessoa),
        analysis_access.joinedload(RegistroAcesso.leitor)
        .joinedload(LeitorRFID.ponto)
        .joinedload(PontoAcesso.area_origem)
        .joinedload(AreaAcesso.local),
        analysis_access.joinedload(RegistroAcesso.leitor)
        .joinedload(LeitorRFID.ponto)
        .joinedload(PontoAcesso.area_destino)
        .joinedload(AreaAcesso.local),
    )


def _to_item(row: Alerta) -> AlertaListItem:
    analysis = row.analise
    access = analysis.acesso
    person = access.cartao.pessoa if access.cartao is not None else None
    area = resolve_movement(access.leitor).reference_area
    return AlertaListItem(
        id_alerta=row.id_alerta,
        data_hora=row.data_hora,
        nivel=row.nivel,
        status=row.status,
        mensagem=row.mensagem,
        id_acesso=access.id_acesso,
        pessoa=person.nome if person else None,
        local=area.local.nome,
        area=area.nome,
        ponto=access.leitor.ponto.nome,
        algoritmo=analysis.modelo.algoritmo,
        score_anomalia=analysis.score_anomalia,
    )


@router.get("", response_model=list[AlertaListItem])
def list_alerts(
    limit: int = Query(100, ge=1, le=1000),
    alert_status: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> list[AlertaListItem]:
    statement = (
        select(Alerta)
        .options(*_load_options())
        .order_by(desc(Alerta.data_hora))
        .limit(limit)
    )
    if alert_status:
        statement = statement.where(Alerta.status == alert_status.upper())
    rows = db.scalars(statement).unique().all()
    return [_to_item(row) for row in rows]


@router.patch("/{alert_id}/status", response_model=AlertaListItem)
def update_alert_status(
    alert_id: int,
    payload: AlertaStatusUpdate,
    db: Session = Depends(get_db),
) -> AlertaListItem:
    alert = db.scalar(
        select(Alerta)
        .options(*_load_options())
        .where(Alerta.id_alerta == alert_id)
    )
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alerta não encontrado")
    alert.status = payload.status
    db.commit()
    return _to_item(alert)
