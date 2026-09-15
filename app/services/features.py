from __future__ import annotations

import math
from datetime import datetime

import numpy as np

FEATURE_NAMES = (
    "hora_seno",
    "hora_cosseno",
    "dia_seno",
    "dia_cosseno",
    "area_habitual",
    "nivel_restricao_area",
    "minutos_desde_ultimo_acesso",
    "sentido_movimento_codigo",
)


def build_feature_vector(
    *,
    occurred_at: datetime,
    is_habitual_area: bool,
    area_risk_level: int,
    minutes_since_last_access: float,
    access_type: str,
) -> np.ndarray:
    hour = occurred_at.hour + occurred_at.minute / 60
    weekday = occurred_at.weekday()
    values = [
        math.sin(2 * math.pi * hour / 24),
        math.cos(2 * math.pi * hour / 24),
        math.sin(2 * math.pi * weekday / 7),
        math.cos(2 * math.pi * weekday / 7),
        1.0 if is_habitual_area else 0.0,
        float(area_risk_level),
        float(max(0, min(minutes_since_last_access, 1440))),
        1.0 if access_type in {"ENTRADA", "ORIGEM_DESTINO"} else 0.0,
    ]
    return np.asarray([values], dtype=float)
