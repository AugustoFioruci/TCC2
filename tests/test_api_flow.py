from datetime import datetime, timezone

from sqlalchemy import func, select

import app.services.access_service as access_service
from app.models import Alerta, AnaliseModelo, ModeloDeteccao, RegistroAcesso
from app.services.model_registry import Prediction


def _payload(tag: str, reader: str, occurred_at: str) -> dict:
    return {
        "codigo_tag": tag,
        "identificador_leitor": reader,
        "data_hora": occurred_at,
        "tipo_acesso": "ENTRADA",
        "origem": "SIMULADOR",
        "anomalia_esperada": False,
    }


def test_health_and_idempotent_seed(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"

    first = client.post("/api/v1/demo/seed")
    second = client.post("/api/v1/demo/seed")
    assert first.status_code == 200, first.text
    assert first.json()["criado"] is True
    assert second.status_code == 200, second.text
    assert second.json()["criado"] is False


def test_permitted_and_denied_flows_do_not_create_rule_alerts(client, db, access_scenario):
    permitted = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-TESTE-001", "LAB-ENTRADA-01", "2026-09-14T10:00:00-03:00"),
    )
    assert permitted.status_code == 201, permitted.text
    assert permitted.json()["resultado_leitura"] == "PERMITIDO"
    assert permitted.json()["motivo_regra"] == "ACESSO_COMPATIVEL_COM_AS_REGRAS"
    assert permitted.json()["alertas"] == []

    denied = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-TESTE-001", "CPD-ENTRADA-01", "2026-09-14T11:00:00-03:00"),
    )
    assert denied.status_code == 201, denied.text
    assert denied.json()["resultado_leitura"] == "NEGADO"
    assert denied.json()["motivo_regra"] == "SEM_PERMISSAO_PARA_AREA"
    assert denied.json()["alertas"] == []

    db.expire_all()
    assert db.scalar(select(func.count()).select_from(RegistroAcesso)) == 2
    assert db.scalar(select(func.count()).select_from(Alerta)) == 0


def test_unknown_tag_is_denied_and_persisted_without_card(client, db, access_scenario):
    response = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-DESCONHECIDA", "LAB-ENTRADA-01", "2026-09-14T12:00:00-03:00"),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["resultado_leitura"] == "NEGADO"
    assert body["motivo_regra"] == "TAG_NAO_CADASTRADA"
    assert body["codigo_tag_lido"] == "RFID-DESCONHECIDA"
    assert "pessoa" in body
    assert body["pessoa"] is None
    assert body["alertas"] == []

    db.expire_all()
    row = db.scalar(
        select(RegistroAcesso).where(RegistroAcesso.codigo_tag_lido == "RFID-DESCONHECIDA")
    )
    assert row is not None
    assert row.id_cartao is None
    assert row.resultado_leitura == "NEGADO"

    listed = client.get("/api/v1/accesses")
    assert listed.status_code == 200, listed.text
    unknown = next(item for item in listed.json() if item["codigo_tag_lido"] == "RFID-DESCONHECIDA")
    assert unknown["pessoa"] is None
    assert unknown["area"] == "Laboratório de Redes"


def test_ai_failure_does_not_roll_back_access(client, db, access_scenario, monkeypatch):
    def unavailable_model(_db, _features):
        raise RuntimeError("modelo temporariamente indisponível")

    monkeypatch.setattr(access_service, "predict_active_models", unavailable_model)
    response = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-TESTE-001", "LAB-ENTRADA-01", "2026-09-14T13:00:00-03:00"),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["resultado_leitura"] == "PERMITIDO"
    assert body["analises"] == []
    assert body["alertas"] == []

    db.expire_all()
    persisted = db.get(RegistroAcesso, body["id_acesso"])
    assert persisted is not None
    assert persisted.codigo_tag_lido == "RFID-TESTE-001"
    assert db.scalar(select(func.count()).select_from(AnaliseModelo)) == 0
    assert db.scalar(select(func.count()).select_from(Alerta)) == 0


def test_only_anomalous_analysis_generates_alert(client, db, access_scenario, monkeypatch):
    model = ModeloDeteccao(
        algoritmo="ModeloMock",
        versao="teste-1",
        hiperparametros={},
        metricas={},
        limiar_anomalia=0.5,
        data_treinamento=datetime.now(timezone.utc),
        artifact_path="artifacts/test-models/mock.joblib",
        ativo=True,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    db.commit()

    classifications = iter(((0.10, "NORMAL"), (0.95, "ANOMALO")))

    def mocked_predictions(_db, _features):
        score, classification = next(classifications)
        return [
            Prediction(
                model=model,
                anomaly_score=score,
                classification=classification,
                elapsed_ms=0.25,
            )
        ]

    monkeypatch.setattr(access_service, "predict_active_models", mocked_predictions)

    normal = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-TESTE-001", "LAB-ENTRADA-01", "2026-09-14T14:00:00-03:00"),
    )
    anomalous = client.post(
        "/api/v1/accesses",
        json=_payload("RFID-TESTE-001", "LAB-ENTRADA-01", "2026-09-14T15:00:00-03:00"),
    )

    assert normal.status_code == 201, normal.text
    assert normal.json()["analises"][0]["classificacao"] == "NORMAL"
    assert normal.json()["alertas"] == []
    assert anomalous.status_code == 201, anomalous.text
    assert anomalous.json()["analises"][0]["classificacao"] == "ANOMALO"
    assert len(anomalous.json()["alertas"]) == 1

    db.expire_all()
    analyses = db.scalars(select(AnaliseModelo).order_by(AnaliseModelo.id_analise)).all()
    alerts = db.scalars(select(Alerta)).all()
    assert [item.classificacao for item in analyses] == ["NORMAL", "ANOMALO"]
    assert len(alerts) == 1
    assert alerts[0].id_analise == analyses[1].id_analise
    assert analyses[0].alerta is None
    assert analyses[1].alerta is not None

    listed = client.get("/api/v1/alerts")
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1
    assert listed.json()[0]["pessoa"] == "Pessoa de Teste"
    assert listed.json()[0]["area"] == "Laboratório de Redes"
    assert listed.json()[0]["algoritmo"] == "ModeloMock"

    alert_id = listed.json()[0]["id_alerta"]
    updated = client.patch(
        f"/api/v1/alerts/{alert_id}/status",
        json={"status": "EM_ANALISE"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "EM_ANALISE"

    stats = client.get("/api/v1/stats")
    assert stats.status_code == 200, stats.text
    assert stats.json()["anomalias_modelo"] == 1
    assert stats.json()["total_alertas"] == 1
