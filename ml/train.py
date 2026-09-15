from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select, update

import app.models  # noqa: F401
from app.db.session import SessionLocal
from app.models import ModeloDeteccao
from app.services.features import FEATURE_NAMES
from ml.dataset import generate_synthetic_dataset


def choose_threshold(labels: np.ndarray, scores: np.ndarray) -> float:
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    if thresholds.size == 0:
        return float(np.quantile(scores, 0.92))
    f1_values = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    index = int(np.argmax(f1_values))
    return float(thresholds[index])


def evaluate(estimator, threshold: float, features: np.ndarray, labels: np.ndarray) -> dict:
    scores = -estimator.decision_function(features)
    predictions = (scores >= threshold).astype(int)
    sample_count = min(250, len(features))
    latencies: list[float] = []
    for row in features[:sample_count]:
        started = perf_counter()
        estimator.decision_function(row.reshape(1, -1))
        latencies.append((perf_counter() - started) * 1000)
    matrix = confusion_matrix(labels, predictions, labels=[0, 1])
    return {
        "accuracy": round(float(accuracy_score(labels, predictions)), 6),
        "precision": round(float(precision_score(labels, predictions, zero_division=0)), 6),
        "recall": round(float(recall_score(labels, predictions, zero_division=0)), 6),
        "f1": round(float(f1_score(labels, predictions, zero_division=0)), 6),
        "confusion_matrix": matrix.tolist(),
        "latency_mean_ms": round(float(np.mean(latencies)), 6),
        "latency_p95_ms": round(float(np.percentile(latencies, 95)), 6),
        "test_rows": int(len(labels)),
    }


def register_models(results: list[dict]) -> None:
    selected_name = max(results, key=lambda item: (item["metrics"]["f1"], item["metrics"]["recall"]))[
        "algorithm"
    ]
    with SessionLocal() as db:
        db.execute(update(ModeloDeteccao).values(ativo=False))
        for result in results:
            row = db.scalar(
                select(ModeloDeteccao).where(
                    ModeloDeteccao.algoritmo == result["algorithm"],
                    ModeloDeteccao.versao == result["version"],
                )
            )
            values = {
                "hiperparametros": result["hyperparameters"],
                "metricas": {**result["metrics"], "selecionado": result["algorithm"] == selected_name},
                "limiar_anomalia": result["threshold"],
                "artifact_path": result["artifact_path"],
                "data_treinamento": datetime.now(timezone.utc),
                "ativo": result["algorithm"] == selected_name,
            }
            if row is None:
                row = ModeloDeteccao(
                    algoritmo=result["algorithm"],
                    versao=result["version"],
                    **values,
                )
                db.add(row)
            else:
                for key, value in values.items():
                    setattr(row, key, value)
        db.commit()
    print(f"Modelo selecionado para o protótipo: {selected_name}")


def train(rows: int, anomaly_rate: float, seed: int, output_dir: Path, data_path: Path) -> list[dict]:
    output_dir.mkdir(parents=True, exist_ok=True)
    data_path.parent.mkdir(parents=True, exist_ok=True)
    frame = generate_synthetic_dataset(rows=rows, anomaly_rate=anomaly_rate, seed=seed)
    frame.to_csv(data_path, index=False)
    features = frame.loc[:, FEATURE_NAMES].to_numpy(dtype=float)
    labels = frame["anomalia_esperada"].to_numpy(dtype=int)

    x_train_val, x_test, y_train_val, y_test = train_test_split(
        features,
        labels,
        test_size=0.20,
        stratify=labels,
        random_state=seed,
    )
    x_train, x_validation, y_train, y_validation = train_test_split(
        x_train_val,
        y_train_val,
        test_size=0.25,
        stratify=y_train_val,
        random_state=seed,
    )
    normal_train = x_train[y_train == 0]

    candidates = {
        "IsolationForest": Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    IsolationForest(
                        n_estimators=250,
                        max_samples="auto",
                        contamination="auto",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "LocalOutlierFactor": Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    LocalOutlierFactor(
                        n_neighbors=35,
                        contamination="auto",
                        novelty=True,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }

    version = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    results: list[dict] = []
    for algorithm, estimator in candidates.items():
        estimator.fit(normal_train)
        validation_scores = -estimator.decision_function(x_validation)
        threshold = choose_threshold(y_validation, validation_scores)
        metrics = evaluate(estimator, threshold, x_test, y_test)
        artifact_path = output_dir / f"{algorithm.lower()}_{version}.joblib"
        hyperparameters = estimator.named_steps["model"].get_params(deep=False)
        serializable_parameters = {
            key: value if isinstance(value, (str, int, float, bool, type(None))) else str(value)
            for key, value in hyperparameters.items()
        }
        joblib.dump(
            {
                "estimator": estimator,
                "threshold": threshold,
                "feature_names": FEATURE_NAMES,
                "algorithm": algorithm,
                "version": version,
                "metrics": metrics,
            },
            artifact_path,
        )
        results.append(
            {
                "algorithm": algorithm,
                "version": version,
                "threshold": threshold,
                "metrics": metrics,
                "hyperparameters": serializable_parameters,
                "artifact_path": artifact_path.as_posix(),
            }
        )

    report_path = output_dir.parent / "training_report.json"
    report_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Treina e compara Isolation Forest e LOF")
    parser.add_argument("--rows", type=int, default=15_000)
    parser.add_argument("--anomaly-rate", type=float, default=0.08)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--data-path", type=Path, default=Path("data/synthetic_accesses.csv"))
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    results = train(args.rows, args.anomaly_rate, args.seed, args.output_dir, args.data_path)
    for result in results:
        print(result["algorithm"], json.dumps(result["metrics"], ensure_ascii=False))
    if args.register:
        register_models(results)


if __name__ == "__main__":
    main()
