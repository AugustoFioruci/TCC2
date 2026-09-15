from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone
from time import sleep

import requests


def next_business_time(base: datetime, rng: random.Random) -> datetime:
    candidate = base + timedelta(days=rng.randint(0, 20))
    while candidate.weekday() > 4:
        candidate += timedelta(days=1)
    return candidate.replace(hour=rng.randint(8, 17), minute=rng.randint(0, 59), second=0, microsecond=0)


def anomalous_time(base: datetime, rng: random.Random) -> datetime:
    candidate = base + timedelta(days=rng.randint(0, 20))
    return candidate.replace(
        hour=rng.choice([0, 1, 2, 3, 22, 23]),
        minute=rng.randint(0, 59),
        second=0,
        microsecond=0,
    )


def generate_events(api_url: str, count: int, anomaly_rate: float, seed: int, delay: float) -> None:
    rng = random.Random(seed)
    base = datetime.now(timezone.utc).replace(hour=8, minute=0, second=0, microsecond=0)
    seed_response = requests.post(f"{api_url}/demo/seed", timeout=20)
    seed_response.raise_for_status()

    normal = 0
    anomalous = 0
    for _index in range(count):
        is_anomaly = rng.random() < anomaly_rate
        payload = {
            "codigo_tag": "RFID-DEMO-FUNCIONARIO",
            "identificador_leitor": (
                "DEMO-CPD-ENTRADA" if is_anomaly else "DEMO-PORTARIA-ENTRADA"
            ),
            "data_hora": (
                anomalous_time(base, rng) if is_anomaly else next_business_time(base, rng)
            ).isoformat(),
            "origem": "SIMULADOR",
            "anomalia_esperada": is_anomaly,
        }
        response = requests.post(f"{api_url}/accesses", json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        if result["resultado_leitura"] == "NEGADO" or any(
            item["classificacao"] == "ANOMALO" for item in result["analises"]
        ):
            anomalous += 1
        else:
            normal += 1
        if delay:
            sleep(delay)

    print(f"Eventos enviados: {count}")
    print(f"Classificados sem alerta: {normal}")
    print(f"Negados ou anômalos: {anomalous}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera eventos para a API RFID")
    parser.add_argument("--api-url", default="http://localhost:8000/api/v1")
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--anomaly-rate", type=float, default=0.10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--delay", type=float, default=0.0)
    args = parser.parse_args()
    generate_events(args.api_url.rstrip("/"), args.count, args.anomaly_rate, args.seed, args.delay)


if __name__ == "__main__":
    main()
