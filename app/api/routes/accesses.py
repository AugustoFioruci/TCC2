from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.session import get_db
from app.models import (
    AnaliseModelo,
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    Pessoa,
    PontoAcesso,
    RegistroAcesso,
    Vinculo,
)
from app.schemas.contracts import AcessoCreate, AcessoListItem, AcessoResponse
from app.services.access_service import process_access
from app.services.rules import resolve_movement

router = APIRouter(prefix="/accesses", tags=["acessos"])


@router.post("", response_model=AcessoResponse, status_code=status.HTTP_201_CREATED)
def create_access(payload: AcessoCreate, db: Session = Depends(get_db)) -> AcessoResponse:
    return process_access(db, payload)


@router.get("", response_model=list[AcessoListItem])
def list_accesses(
    limit: int = Query(100, ge=1, le=1000),
    only_anomalies: bool = False,
    db: Session = Depends(get_db),
) -> list[AcessoListItem]:
    statement = (
        select(RegistroAcesso)
        .options(
            joinedload(RegistroAcesso.cartao)
            .joinedload(CartaoRFID.pessoa)
            .selectinload(Pessoa.vinculos)
            .joinedload(Vinculo.unidade),
            joinedload(RegistroAcesso.leitor)
            .joinedload(LeitorRFID.ponto)
            .joinedload(PontoAcesso.area_origem)
            .joinedload(AreaAcesso.local),
            joinedload(RegistroAcesso.leitor)
            .joinedload(LeitorRFID.ponto)
            .joinedload(PontoAcesso.area_destino)
            .joinedload(AreaAcesso.local),
            selectinload(RegistroAcesso.analises).joinedload(AnaliseModelo.modelo),
        )
        .order_by(desc(RegistroAcesso.data_hora))
        .limit(limit)
    )
    if only_anomalies:
        statement = statement.where(
            RegistroAcesso.analises.any(AnaliseModelo.classificacao == "ANOMALO")
        )

    rows = db.scalars(statement).unique().all()
    result: list[AcessoListItem] = []
    for row in rows:
        anomaly = next((item for item in row.analises if item.classificacao == "ANOMALO"), None)
        analysis = anomaly or (row.analises[0] if row.analises else None)
        person = row.cartao.pessoa if row.cartao is not None else None
        occurred_date = row.data_hora.date()
        links = (
            [
                item
                for item in person.vinculos
                if item.status == "ATIVO"
                and item.data_inicio <= occurred_date
                and (item.data_fim is None or item.data_fim >= occurred_date)
            ]
            if person
            else []
        )
        area = resolve_movement(row.leitor).reference_area
        result.append(
            AcessoListItem(
                id_acesso=row.id_acesso,
                data_hora=row.data_hora,
                pessoa=person.nome if person else None,
                tipos_vinculo=sorted({item.tipo_vinculo for item in links}),
                unidades=sorted(
                    {item.unidade.nome for item in links if item.unidade is not None}
                ),
                local=area.local.nome,
                area=area.nome,
                ponto=row.leitor.ponto.nome,
                codigo_tag_lido=row.codigo_tag_lido,
                tipo_acesso=row.tipo_acesso,
                resultado_leitura=row.resultado_leitura,
                motivo_regra=row.motivo_regra,
                classificacao=analysis.classificacao if analysis else None,
                score_anomalia=analysis.score_anomalia if analysis else None,
                anomalia_esperada=row.anomalia_esperada,
            )
        )
    return result
