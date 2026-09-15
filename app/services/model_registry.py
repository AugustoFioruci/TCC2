from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ModeloDeteccao
from app.services.features import FEATURE_NAMES

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Prediction:
    model: ModeloDeteccao
    anomaly_score: float
    classification: str
    elapsed_ms: float


_artifact_cache: dict[Path, tuple[float, dict]] = {}


def _load_artifact(path: Path) -> dict:
    modified = path.stat().st_mtime
    cached = _artifact_cache.get(path)
    if cached is not None and cached[0] == modified:
        return cached[1]
    payload = joblib.load(path)
    if not isinstance(payload, dict) or "estimator" not in payload:
        raise ValueError("artefato de modelo inválido")
    artifact_features = tuple(payload.get("feature_names", ()))
    if artifact_features != FEATURE_NAMES:
        raise ValueError("artefato treinado com conjunto de atributos incompatível")
    _artifact_cache[path] = (modified, payload)
    return payload


def predict_active_models(db: Session, features: np.ndarray) -> list[Prediction]:
    models = db.scalars(
        select(ModeloDeteccao)
        .where(ModeloDeteccao.ativo.is_(True))
        .order_by(ModeloDeteccao.id_modelo)
    ).all()
    predictions: list[Prediction] = []
    for model_row in models:
        try:
            artifact_path = Path(model_row.artifact_path)
            if not artifact_path.exists():
                raise FileNotFoundError(artifact_path)
            payload = _load_artifact(artifact_path)
            estimator = payload["estimator"]
            threshold = float(payload.get("threshold", model_row.limiar_anomalia))
            started = perf_counter()
            decision = float(estimator.decision_function(features)[0])
            elapsed_ms = (perf_counter() - started) * 1000
            anomaly_score = -decision
            predictions.append(
                Prediction(
                    model=model_row,
                    anomaly_score=anomaly_score,
                    classification="ANOMALO" if anomaly_score >= threshold else "NORMAL",
                    elapsed_ms=elapsed_ms,
                )
            )
        except Exception:  # noqa: BLE001 - um artefato ruim não bloqueia os demais
            logger.exception(
                "Modelo %s (id=%s) ignorado por falha operacional",
                model_row.algoritmo,
                model_row.id_modelo,
            )
    return predictions
