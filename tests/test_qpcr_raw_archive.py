"""Tests for content-addressed retention of original qPCR upload bytes."""

from __future__ import annotations

import hashlib

from parsel_diagnostics.api.routes import import_qpcr


def test_archive_qpcr_source_preserves_bytes_and_uses_content_addressed_key(monkeypatch):
  captured = {}

  class FakeStorage:
    def upload_bytes(self, data, object_key, content_type):
      captured.update(data=data, object_key=object_key, content_type=content_type)
      return f"s3://test-bucket/{object_key}"

  monkeypatch.setattr(import_qpcr, "StorageService", FakeStorage)
  source = b"Sample ID,Well,Ct\nS-1,A1,22.4\n"
  digest = hashlib.sha256(source).hexdigest()

  uri = import_qpcr.archive_qpcr_source(source, "csv")

  expected_key = f"qpcr-imports/{digest[:2]}/{digest}.csv"
  assert captured["data"] == source
  assert captured["object_key"] == expected_key
  assert captured["content_type"] == "text/csv"
  assert uri == f"s3://test-bucket/{expected_key}"


def test_rdml_source_uses_xml_content_type(monkeypatch):
  captured = {}

  class FakeStorage:
    def upload_bytes(self, data, object_key, content_type):
      captured.update(data=data, object_key=object_key, content_type=content_type)
      return f"s3://test-bucket/{object_key}"

  monkeypatch.setattr(import_qpcr, "StorageService", FakeStorage)
  source = b"<rdml version='1.0'/>"

  uri = import_qpcr.archive_qpcr_source(source, "rdml")

  assert captured["data"] == source
  assert captured["object_key"].endswith(".rdml")
  assert captured["content_type"] == "application/xml"
  assert uri.startswith("s3://test-bucket/qpcr-imports/")
