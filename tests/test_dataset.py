from app.services.features import FEATURE_NAMES
from ml.dataset import generate_synthetic_dataset


def test_synthetic_dataset_is_reproducible_and_has_required_fields():
    first = generate_synthetic_dataset(rows=500, anomaly_rate=0.10, seed=42)
    second = generate_synthetic_dataset(rows=500, anomaly_rate=0.10, seed=42)
    assert first.equals(second)
    assert set(FEATURE_NAMES).issubset(first.columns)
    assert set(first["anomalia_esperada"].unique()) == {0, 1}
    assert 0.05 <= first["anomalia_esperada"].mean() <= 0.15
