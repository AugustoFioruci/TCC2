from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from app.services.features import FEATURE_NAMES


def generate_synthetic_dataset(
    rows: int = 15_000,
    anomaly_rate: float = 0.08,
    seed: int = 42,
) -> pd.DataFrame:
    if rows < 100:
        raise ValueError("O conjunto precisa ter pelo menos 100 registros")
    if not 0.01 <= anomaly_rate <= 0.40:
        raise ValueError("A taxa de anomalias deve ficar entre 1% e 40%")

    rng = np.random.default_rng(seed)
    person_ids = rng.integers(1, 301, size=rows)
    labels = (rng.random(rows) < anomaly_rate).astype(int)
    anomaly_types = rng.integers(0, 3, size=rows)
    base = datetime(2026, 1, 5, tzinfo=timezone.utc)

    raw_rows: list[dict] = []
    for index in range(rows):
        person_id = int(person_ids[index])
        expected_area = person_id % 8 + 1
        is_anomaly = bool(labels[index])
        day_offset = int(rng.integers(0, 90))
        weekday = (base + timedelta(days=day_offset)).weekday()
        access_type = "ENTRADA" if rng.random() < 0.52 else "SAIDA"
        minutes_since_last = float(np.clip(rng.exponential(210), 3, 1440))
        area_id = expected_area if rng.random() < 0.85 else 1
        hour = int(np.clip(rng.normal(12.5, 2.8), 7, 19))
        minute = int(rng.integers(0, 60))

        if is_anomaly:
            anomaly_type = int(anomaly_types[index])
            if anomaly_type == 0:
                hour = int(rng.choice([0, 1, 2, 3, 4, 22, 23]))
            elif anomaly_type == 1:
                choices = [item for item in range(2, 9) if item != expected_area]
                area_id = int(rng.choice(choices))
            else:
                minutes_since_last = float(rng.uniform(0.05, 0.9))
            if rng.random() < 0.35:
                weekday = int(rng.choice([5, 6]))
                day_offset += (weekday - (base + timedelta(days=day_offset)).weekday()) % 7

        occurred_at = base + timedelta(days=day_offset, hours=hour, minutes=minute)
        hour_value = occurred_at.hour + occurred_at.minute / 60
        weekday_value = occurred_at.weekday()
        is_habitual = not (is_anomaly and int(anomaly_types[index]) == 1)
        raw_rows.append(
            {
                "data_hora": occurred_at.isoformat(),
                "id_pessoa": person_id,
                "id_area": area_id,
                "tipo_acesso": access_type,
                "minutos_desde_ultimo_acesso": minutes_since_last,
                "anomalia_esperada": int(is_anomaly),
                "hora_seno": np.sin(2 * np.pi * hour_value / 24),
                "hora_cosseno": np.cos(2 * np.pi * hour_value / 24),
                "dia_seno": np.sin(2 * np.pi * weekday_value / 7),
                "dia_cosseno": np.cos(2 * np.pi * weekday_value / 7),
                "area_habitual": 1.0 if is_habitual else 0.0,
                "nivel_restricao_area": float(area_id),
                "sentido_movimento_codigo": 1.0 if access_type == "ENTRADA" else 0.0,
            }
        )

    frame = pd.DataFrame(raw_rows)
    return frame[
        [
            "data_hora",
            "id_pessoa",
            "id_area",
            "tipo_acesso",
            "anomalia_esperada",
            *FEATURE_NAMES,
        ]
    ]
