"""Boundary tests for the research-model API upload and artifact-path helpers."""

from __future__ import annotations

import hashlib
from io import BytesIO
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi import HTTPException, UploadFile

from parsel_diagnostics.api.routes import research_models


@pytest.mark.asyncio
async def test_read_csv_upload_returns_frame_and_exact_input_hash(monkeypatch):
    payload = b"sample_id,value\nS-1,1.5\nS-2,2.5\n"
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(qpcr_max_upload_bytes=len(payload)),
    )
    upload = UploadFile(filename="research.csv", file=BytesIO(payload))

    frame, digest = await research_models._read_csv_upload(upload)

    assert frame.to_dict(orient="records") == [
        {"sample_id": "S-1", "value": 1.5},
        {"sample_id": "S-2", "value": 2.5},
    ]
    assert digest == hashlib.sha256(payload).hexdigest()


@pytest.mark.asyncio
async def test_read_csv_upload_rejects_oversized_content_before_parsing(monkeypatch):
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(qpcr_max_upload_bytes=8),
    )
    upload = UploadFile(filename="large.csv", file=BytesIO(b"sample_id,value\nS-1,123\n"))

    with pytest.raises(HTTPException) as exc:
        await research_models._read_csv_upload(upload)

    assert exc.value.status_code == 413


@pytest.mark.asyncio
async def test_read_csv_upload_rejects_unsafe_zero_byte_limit(monkeypatch):
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(qpcr_max_upload_bytes=0),
    )
    upload = UploadFile(filename="research.csv", file=BytesIO(b"a,b\n1,2\n"))

    with pytest.raises(HTTPException) as exc:
        await research_models._read_csv_upload(upload)

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_read_csv_upload_rejects_empty_and_non_utf8_files(monkeypatch):
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(qpcr_max_upload_bytes=128),
    )

    empty_upload = UploadFile(filename="empty.csv", file=BytesIO(b""))
    with pytest.raises(HTTPException) as empty_exc:
        await research_models._read_csv_upload(empty_upload)
    assert empty_exc.value.status_code == 400

    invalid_upload = UploadFile(filename="invalid.csv", file=BytesIO(b"\xff,\xfe\n"))
    with pytest.raises(HTTPException) as invalid_exc:
        await research_models._read_csv_upload(invalid_upload)
    assert invalid_exc.value.status_code == 400


@pytest.mark.asyncio
async def test_read_csv_upload_rejects_more_than_maximum_rows(monkeypatch):
    payload = pd.DataFrame({"sample_id": range(research_models.MAX_ROWS + 1)}).to_csv(index=False).encode()
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(qpcr_max_upload_bytes=len(payload) + 1),
    )
    upload = UploadFile(filename="too-many-rows.csv", file=BytesIO(payload))

    with pytest.raises(HTTPException) as exc:
        await research_models._read_csv_upload(upload)

    assert exc.value.status_code == 400


def test_manifest_path_fails_closed_for_missing_or_external_paths(tmp_path):
    with pytest.raises(HTTPException) as missing_exc:
        research_models._manifest_path("", "qPCR-CURVE")
    assert missing_exc.value.status_code == 503

    external_manifest = tmp_path / "manifest.json"
    external_manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(HTTPException) as external_exc:
        research_models._manifest_path(str(external_manifest), "qPCR-CURVE")
    assert external_exc.value.status_code == 503


def test_manifest_path_accepts_files_inside_configured_model_directory(tmp_path, monkeypatch):
    model_root = tmp_path / "models"
    model_root.mkdir()
    manifest = model_root / "qpcr_curve" / "manifest.json"
    manifest.parent.mkdir()
    manifest.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        research_models,
        "get_settings",
        lambda: SimpleNamespace(model_path=str(model_root)),
    )

    assert research_models._manifest_path(str(manifest), "qPCR-CURVE") == manifest.resolve()
