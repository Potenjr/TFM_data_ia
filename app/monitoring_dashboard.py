"""Monitoring dashboard: service health, log-derived metrics, drift and model registry.

Run from the repository root:

    streamlit run app/monitoring_dashboard.py

It reads the JSON evidence written by ``scripts/log_metrics.py`` and
``scripts/check_drift.py`` plus the local model registry. No database required.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REGISTRY = ROOT / "models" / "registry" / "registry.json"
EXPERIMENTS = ROOT / "experiments" / "index.csv"

st.set_page_config(page_title="Football Intelligence · Monitorización", page_icon="📈", layout="wide")
st.title("Football Intelligence · Monitorización")
st.caption("Evidencia local generada por los jobs de logs, drift y el registro de modelos.")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


metrics = load_json(REPORTS / "log_metrics.json")
drift = load_json(REPORTS / "drift_report.json")
registry = load_json(REGISTRY)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Peticiones", metrics.get("n_requests", 0))
col2.metric("Predicciones", metrics.get("n_predictions", 0))
col3.metric("Error rate", f"{metrics.get('error_rate', 0) * 100:.2f} %")
col4.metric("p95 latencia", f"{metrics.get('latency_p95_ms', 0):.0f} ms")

if metrics.get("alerting") or drift.get("drift_detected"):
    st.warning("Hay alertas activas. Revisa las tablas de abajo antes de desplegar.")
else:
    st.success("Sin alertas activas en los últimos informes.")

left, right = st.columns(2)

with left:
    st.subheader("Alertas de servicio")
    alerts = metrics.get("alerts_detail") or []
    if alerts:
        st.dataframe(pd.DataFrame(alerts), use_container_width=True, hide_index=True)
    else:
        st.caption("Sin alertas de error rate o latencia.")
    st.subheader("Distribución de predicciones (€)")
    distribution = metrics.get("predicted_value_eur") or {}
    if distribution:
        st.dataframe(pd.DataFrame([distribution]), use_container_width=True, hide_index=True)
    else:
        st.caption("Ejecuta `python scripts/log_metrics.py` para generar el informe.")

with right:
    st.subheader("Drift de features")
    features = drift.get("features") or {}
    if features:
        table = pd.DataFrame(features).T.reset_index().rename(columns={"index": "feature"})
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.caption(
            f"Baseline: {drift.get('n_baseline', 0)} filas · actual: {drift.get('n_current', 0)} filas · "
            f"PSI ≥ {drift.get('psi_threshold', 0.2)} o KS p < {drift.get('ks_alpha', 0.05)}"
        )
    else:
        st.caption("Ejecuta `python scripts/check_drift.py` para generar el informe.")

st.subheader("Registro de modelos")
versions = registry.get("versions", [])
if versions:
    rows = [
        {
            "versión": f"v{item.get('version')}",
            "modelo": item.get("model"),
            "MdAPE": item.get("metrics", {}).get("mdape_eur"),
            "MAE log": item.get("metrics", {}).get("mae_log"),
            "aliases": ", ".join(item.get("aliases", [])),
            "run": item.get("run_id"),
        }
        for item in versions
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption(f"Aliases activos: {registry.get('aliases', {})}")
else:
    st.caption("Registro vacío. Entrena y registra un modelo primero.")

st.subheader("Ejecuciones de entrenamiento")
if EXPERIMENTS.exists():
    index = pd.read_csv(EXPERIMENTS)
    columns = [c for c in ["run_id", "created_at", "model", "mae_log", "rmse_log", "mdape_eur", "spearman"] if c in index]
    st.dataframe(index[columns].tail(10), use_container_width=True, hide_index=True)
else:
    st.caption("Sin ejecuciones registradas.")
