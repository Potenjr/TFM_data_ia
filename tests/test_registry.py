"""Model registry and inference-from-registry tests."""
from __future__ import annotations

from pathlib import Path

from football_intelligence import registry
from football_intelligence.model import load_bundle, predict_one, predict_players


def test_registry_has_baseline_champion_challenger():
    reg = registry.load_registry()
    assert reg["aliases"]["baseline"] == 1
    assert "champion" in reg["aliases"]
    assert "challenger" in reg["aliases"]
    versions = {item["version"]: item for item in reg["versions"]}
    assert versions[1]["aliases"][0] == "baseline"


def test_registered_model_has_signature_and_metrics():
    _, metadata, signature = load_bundle("champion")
    assert metadata["version"] >= 1
    assert "mae_log" in metadata["metrics"]
    assert signature["model_features"]
    assert (registry.version_dir("champion") / "model.joblib").exists()


def test_predict_one_returns_typed_output(sample_player):
    result = predict_one(sample_player)
    assert result.predicted_value_eur > 0
    assert result.model_version.startswith("v")
    assert result.signal_strength in {"alta", "media", "baja"}


def test_predict_batch_same_as_single(sample_player):
    batch = predict_players([sample_player, sample_player])
    assert len(batch) == 2
    assert batch[0].predicted_value_eur == batch[1].predicted_value_eur


def test_registration_and_promotion_are_metric_driven(tmp_path):
    def make_run(name: str, mae: float) -> Path:
        run = tmp_path / name
        run.mkdir()
        (run / "metadata.json").write_text(
            f'{{"run_id":"{name}","model":"dummy","data_version":"gold-test","finished_at":"now"}}',
            encoding="utf-8",
        )
        (run / "metrics.json").write_text(f'{{"mae_log": {mae}, "rmse_log": {mae + 0.1}}}', encoding="utf-8")
        (run / "params.json").write_text('{"seed": 42}', encoding="utf-8")
        (run / "signature.json").write_text('{"model_features": []}', encoding="utf-8")
        (run / "model.joblib").write_bytes(b"dummy")
        return run

    root = tmp_path / "registry"
    baseline = registry.register_run(make_run("baseline", 0.8), baseline=True, root=root)
    assert baseline["version"] == 1
    challenger = registry.register_run(make_run("challenger", 0.7), alias="challenger", root=root)
    assert challenger["version"] == 2

    report = registry.promote("challenger", metric="mae_log", root=root, report_dir=tmp_path / "reports")
    assert report["improved"] is True
    assert registry.load_registry(root)["aliases"]["champion"] == 2
    assert registry.load_registry(root)["aliases"]["baseline"] == 1


def test_promotion_rejects_worse_candidate(tmp_path):
    def make_run(name: str, mae: float) -> Path:
        run = tmp_path / name
        run.mkdir()
        (run / "metadata.json").write_text(f'{{"run_id":"{name}","model":"dummy"}}', encoding="utf-8")
        (run / "metrics.json").write_text(f'{{"mae_log": {mae}}}', encoding="utf-8")
        (run / "params.json").write_text("{}", encoding="utf-8")
        (run / "signature.json").write_text("{}", encoding="utf-8")
        (run / "model.joblib").write_bytes(b"dummy")
        return run

    root = tmp_path / "registry"
    registry.register_run(make_run("baseline", 0.5), baseline=True, root=root)
    registry.register_run(make_run("worse", 0.9), alias="challenger", root=root)
    report = registry.promote("challenger", metric="mae_log", root=root, report_dir=tmp_path / "reports")
    assert report["improved"] is False
    assert registry.load_registry(root)["aliases"]["champion"] == 1
