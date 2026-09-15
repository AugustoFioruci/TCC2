from __future__ import annotations

import logging
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Alerta,
    AnaliseModelo,
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    PontoAcesso,
    RegistroAcesso,
)
from app.schemas.contracts import AcessoCreate, AcessoResponse, AlertaResponse, AnaliseResponse
from app.services.features import build_feature_vector
from app.services.model_registry import predict_active_models
from app.services.rules import AccessDecision, evaluate_access_rules

logger = logging.getLogger(__name__)


def _load_reader(db: Session, identifier: str) -> LeitorRFID | None:
    return db.scalar(
        select(LeitorRFID)
        .options(
            joinedload(LeitorRFID.ponto)
            .joinedload(PontoAcesso.area_origem)
            .joinedload(AreaAcesso.local),
            joinedload(LeitorRFID.ponto)
            .joinedload(PontoAcesso.area_destino)
            .joinedload(AreaAcesso.local),
        )
        .where(LeitorRFID.identificador == identifier)
    )


def _minutes_since_previous(
    db: Session,
    access: RegistroAcesso,
    card: CartaoRFID | None,
) -> float:
    statement = select(RegistroAcesso).where(
        RegistroAcesso.id_acesso != access.id_acesso,
        RegistroAcesso.data_hora <= access.data_hora,
    )
    if card is None:
        statement = statement.where(RegistroAcesso.codigo_tag_lido == access.codigo_tag_lido)
    else:
        statement = statement.where(
            RegistroAcesso.id_cartao.in_(
                select(CartaoRFID.id_cartao).where(CartaoRFID.id_pessoa == card.id_pessoa)
            )
        )
    previous = db.scalar(statement.order_by(desc(RegistroAcesso.data_hora)).limit(1))
    if previous is None:
        return 1440.0
    previous_time = previous.data_hora
    if previous_time.tzinfo is None and access.data_hora.tzinfo is not None:
        previous_time = previous_time.replace(tzinfo=access.data_hora.tzinfo)
    return max(0.0, (access.data_hora - previous_time) / timedelta(minutes=1))


def _base_response(
    access: RegistroAcesso,
    card: CartaoRFID | None,
    reader: LeitorRFID,
    decision: AccessDecision,
    analyses: list[AnaliseResponse] | None = None,
    alerts: list[AlertaResponse] | None = None,
) -> AcessoResponse:
    area = decision.movement.reference_area
    return AcessoResponse(
        id_acesso=access.id_acesso,
        data_hora=access.data_hora,
        pessoa=card.pessoa.nome if card is not None else None,
        codigo_tag_lido=access.codigo_tag_lido,
        local=area.local.nome,
        area=area.nome,
        ponto=reader.ponto.nome,
        tipo_acesso=access.tipo_acesso,
        resultado_leitura=access.resultado_leitura,
        motivo_regra=access.motivo_regra,
        analises=analyses or [],
        alertas=alerts or [],
    )


def process_access(db: Session, payload: AcessoCreate) -> AcessoResponse:
    reader = _load_reader(db, payload.identificador_leitor)
    if reader is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leitor RFID não cadastrado")

    card = db.scalar(
        select(CartaoRFID)
        .options(joinedload(CartaoRFID.pessoa))
        .where(CartaoRFID.codigo_tag == payload.codigo_tag)
    )
    decision = evaluate_access_rules(db, card, reader, payload.data_hora)
    access = RegistroAcesso(
        id_cartao=card.id_cartao if card is not None else None,
        id_leitor=reader.id_leitor,
        codigo_tag_lido=payload.codigo_tag,
        data_hora=payload.data_hora,
        tipo_acesso=decision.movement.direction,
        resultado_leitura="PERMITIDO" if decision.allowed else "NEGADO",
        motivo_regra=decision.reason,
        origem=payload.origem,
        anomalia_esperada=payload.anomalia_esperada,
    )
    db.add(access)
    db.commit()
    db.refresh(access)

    # O evento real já foi persistido. Qualquer falha posterior da IA não o desfaz.
    area = decision.movement.reference_area
    features = build_feature_vector(
        occurred_at=payload.data_hora,
        is_habitual_area=decision.has_area_permission,
        area_risk_level=area.nivel_restricao,
        minutes_since_last_access=_minutes_since_previous(db, access, card),
        access_type=access.tipo_acesso,
    )
    try:
        predictions = predict_active_models(db, features)
    except Exception:  # noqa: BLE001 - isolamento operacional deliberado da IA
        db.rollback()
        logger.exception("Falha na análise de IA; o acesso %s permaneceu registrado", access.id_acesso)
        return _base_response(access, card, reader, decision)

    algorithm_by_model = {item.model.id_modelo: item.model.algoritmo for item in predictions}
    analysis_rows: list[AnaliseModelo] = []
    alert_rows: list[Alerta] = []
    try:
        for prediction in predictions:
            analysis = AnaliseModelo(
                id_acesso=access.id_acesso,
                id_modelo=prediction.model.id_modelo,
                score_anomalia=prediction.anomaly_score,
                classificacao=prediction.classification,
                tempo_processamento_ms=prediction.elapsed_ms,
            )
            db.add(analysis)
            db.flush()
            analysis_rows.append(analysis)
            if prediction.classification == "ANOMALO":
                alert = Alerta(
                    id_analise=analysis.id_analise,
                    nivel="ALTO" if not decision.allowed else "MEDIO",
                    mensagem=(
                        f"Anomalia detectada por {prediction.model.algoritmo}: "
                        f"score={prediction.anomaly_score:.4f}. Regra: {decision.reason}."
                    ),
                )
                db.add(alert)
                alert_rows.append(alert)
        db.commit()
    except Exception:  # noqa: BLE001 - o controle tradicional deve continuar independente
        db.rollback()
        logger.exception("Falha ao salvar análise de IA do acesso %s", access.id_acesso)
        return _base_response(access, card, reader, decision)

    for row in analysis_rows + alert_rows:
        db.refresh(row)
    analyses = [
        AnaliseResponse(
            id_analise=row.id_analise,
            algoritmo=algorithm_by_model[row.id_modelo],
            score_anomalia=row.score_anomalia,
            classificacao=row.classificacao,
            tempo_processamento_ms=row.tempo_processamento_ms,
        )
        for row in analysis_rows
    ]
    alerts = [AlertaResponse.model_validate(row) for row in alert_rows]
    return _base_response(access, card, reader, decision, analyses, alerts)
