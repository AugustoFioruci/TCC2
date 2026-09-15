from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import CartaoRFID, PontoAcesso


def test_person_keeps_card_history_but_has_only_one_active_card(db, access_scenario):
    historical = CartaoRFID(
        pessoa=access_scenario.pessoa,
        codigo_tag="RFID-HISTORICO-001",
        status="BLOQUEADO",
        data_emissao=date(2025, 1, 1),
        data_bloqueio=date(2025, 12, 31),
    )
    db.add(historical)
    db.commit()

    second_active = CartaoRFID(
        pessoa=access_scenario.pessoa,
        codigo_tag="RFID-ATIVO-DUPLICADO",
        status="ATIVO",
        data_emissao=date(2026, 9, 1),
    )
    db.add(second_active)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_access_point_requires_at_least_one_area(db):
    invalid_point = PontoAcesso(
        nome="Ponto sem origem e destino",
        tipo="PORTA",
        sentido_controlado="BIDIRECIONAL",
    )
    db.add(invalid_point)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
