"""Real-artifact smoke tests using committed public research inputs.

These tests validate packaging/runtime/API wiring only. They are not clinical,
diagnostic, analytical-performance, or laboratory validation.
"""

from __future__ import annotations

import uuid
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
from fastapi.testclient import TestClient

from parsel_diagnostics.api.deps import CurrentUser, get_current_user
from parsel_diagnostics.api.main import create_app
from parsel_diagnostics.api.routes import research_models
from parsel_diagnostics.core.database import get_db


ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / "data" / "models"


class _StorageRecorder:
  uploads: list[dict] = []

  def upload_bytes(self, data, object_key, content_type):
    self.uploads.append({"data": data, "object_key": object_key, "content_type": content_type})
    return f"s3://real-model-smoke/{object_key}"


class _AuditRecorder:
  events: list[tuple[str, dict]] = []

  def __init__(self, _db):
    pass

  def log(self, event, **kwargs):
    self.events.append((event, kwargs))


def _real_model_client(monkeypatch):
  settings = SimpleNamespace(
    app_env="development",
    debug=False,
    api_prefix="/api/v1",
    legacy_diagnostic_api_enabled=True,
    legacy_dss_api_enabled=True,
    model_path=str(MODEL_ROOT),
    qpcr_curve_manifest_path=str(MODEL_ROOT / "qpcr_curve" / "manifest.json"),
    hiv_standard_manifest_path=str(MODEL_ROOT / "hiv_standard" / "manifest.json"),
    qpcr_max_upload_bytes=10 * 1024 * 1024,
  )

  import parsel_diagnostics.api.main as main_module

  monkeypatch.setattr(main_module, "get_settings", lambda: settings)
  monkeypatch.setattr(research_models, "get_settings", lambda: settings)
  monkeypatch.setattr(research_models, "StorageService", _StorageRecorder)
  monkeypatch.setattr(research_models, "AuditTrailService", _AuditRecorder)
  _StorageRecorder.uploads = []
  _AuditRecorder.events = []

  user = CurrentUser(
    id=uuid.uuid4(),
    email="real-model-smoke@example.test",
    role="admin",
    full_name="Real Model Smoke Test",
    tenant_id="real-model-smoke",
    is_platform_admin=False,
  )
  app = create_app()
  app.dependency_overrides[get_current_user] = lambda: user
  app.dependency_overrides[get_db] = lambda: None
  return TestClient(app)


def test_committed_public_qpcr_data_runs_through_real_model_and_http_api(
  monkeypatch,
):
  source_path = ROOT / "data" / "real" / "qpcr_amp_call" / "niger_final.csv"
  source = pd.read_csv(source_path, nrows=20)
  source = source.rename(
    columns={
      "Target Name": "card",
      "Reporter": "dye",
      "Well Position": "position",
    }
  )
  source = source[["card", "dye", "position", *[f"Cyc{i}" for i in range(1, 41)]]]
  source_bytes = source.to_csv(index=False).encode("utf-8")

  with _real_model_client(monkeypatch) as client:
    response = client.post(
      "/api/v1/research-models/qpcr-curve",
      files={"file": ("public-qPCR-curves.csv", source_bytes, "text/csv")},
    )

  assert response.status_code == 200, response.text
  payload = response.json()
  assert payload["module"] == "QPCR-CURVE"
  assert payload["research_only"] is True
  assert payload["diagnostic_use_permitted"] is False
  assert payload["ct_use_permitted"] is False
  assert len(payload["rows"]) == 20
  assert all(row["amplification_probability"] is not None for row in payload["rows"])
  assert len(_StorageRecorder.uploads) == 1
  assert _StorageRecorder.uploads[0]["data"] == source_bytes
  assert len(_AuditRecorder.events) == 1
  assert _AuditRecorder.events[0][0] == "research.qpcr_curve_inferred"


def test_real_public_hiv_standard_dilutions_run_through_model_and_http_api(
  monkeypatch,
):
  archive_path = ROOT / "data" / "real" / "dataverse_files.zip"
  with zipfile.ZipFile(archive_path) as archive:
    source = pd.read_csv(archive.open("viralLoads.csv"), sep="\t")

  source = source.loc[source["type"].eq("std")]
  model_input_columns = [
    "type",
    "serial",
    "run",
    "cq_HIV",
    "mr_HIV",
    "fcna_HIV",
    "cq_IC",
    "mr_IC",
    "fcna_IC",
  ]
  source = source[model_input_columns]
  assert len(source) == 480
  source_bytes = source.to_csv(index=False).encode("utf-8")

  with _real_model_client(monkeypatch) as client:
    response = client.post(
      "/api/v1/research-models/hiv-dilution",
      files={"file": ("public-standard-dilutions.csv", source_bytes, "text/csv")},
    )

  assert response.status_code == 200, response.text
  payload = response.json()
  assert payload["module"] == "HIV-DILUTION"
  assert payload["research_only"] is True
  assert payload["diagnostic_use_permitted"] is False
  assert len(payload["rows"]) == 480
  assert all(row["predicted_log10_conc"] is not None for row in payload["rows"])
  assert len(_StorageRecorder.uploads) == 1
  assert _StorageRecorder.uploads[0]["data"] == source_bytes
  assert len(_AuditRecorder.events) == 1
  assert _AuditRecorder.events[0][0] == "research.hiv_standard_inferred"
