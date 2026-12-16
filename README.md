# Parsel-Diagnostic-Kits

Goal: develop a research-use-only (RUO) software platform for importing, quality-checking, and analyzing selected qPCR research data. Current QPCR-CURVE and HIV-DILUTION modules do not make disease diagnoses.

> **Current validation boundary — Research Use Only (RUO):** The current models are not clinically validated. Do not use them for screening, diagnosis, treatment decisions, patient reports, or patient viral-load estimation. The legacy /diagnosis/* and advanced DSS APIs are enabled only in local development. Staging and production must set LEGACY_DIAGNOSTIC_API_ENABLED=false and LEGACY_DSS_API_ENABLED=false; configuration validation rejects enabling them outside development. These routes describe legacy prototype/roadmap capabilities, not approved clinical functionality.


## Infrastructure Architecture

```
┌──────────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Lab Device /    │────▶│  FastAPI     │────▶│  PostgreSQL     │
│  Sensor Input    │     │  REST API    │     │  (Samples)      │
└──────────────────┘     └──────┬───────┘     └─────────────────┘
                                  │
                    ┌─────────────┼─────────────┐
                    ▼             ▼             ▼
             ┌──────────┐  ┌──────────┐  ┌─────────────┐
             │  Celery  │  │  MinIO Server (Chainguard container)    │  │  ML Model   │
             │  Worker  │  │  (S3)    │  │  (sklearn)  │
             └──────────┘  └──────────┘  └─────────────┘
```

### Services

| Service | Port | Role |
|--------|------|-----|
| PostgreSQL | 5432 | Stores samples and diagnosis results |
| Redis | 6379 | Celery queue |
| MinIO Server (Chainguard container) (S3-compatible) | 9000/9001 | Stores raw curves |
| API | 8000 | Research and data-management REST API |

## Inputs

Research qPCR curve files and standard-dilution datasets with provenance metadata. Patient identifiers are not required or permitted in the research-only model endpoints.

## Processing

Preprocessing and quality checks, followed by research-only amplification-pattern classification and Ct estimation for supported qPCR curves. The HIV-DILUTION module estimates log10 concentration only for standard-dilution rows explicitly marked type=std.

## Outputs

Research analysis output, model probability, estimated Ct or standard-dilution log10 concentration, and invalid-input / data-quality flags. These outputs are not disease diagnoses and must not be used for patient reporting.

## Key Constraints

Pre-specified analytical performance, reproducible processing, bounded inference latency in the intended research environment, operation on constrained hardware where required, and robustness to documented signal-quality variations. Clinical performance has not been established.

## Quick Start

```bash
cp .env.example .env
pip install -e ".[dev]"
docker compose up -d
alembic upgrade head
python scripts/generate_data.py --samples 800
python scripts/train_model.py
uvicorn parsel_diagnostics.api.main:app --reload
```

Or with the Makefile:

```bash
make setup
make infra
make migrate
make generate-data
make train
make api
```

Infrastructure documentation: [docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md)

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/import/qpcr` | Import CSV/RDML from a qPCR instrument |
| POST | `/api/v1/batches/` | Create a laboratory batch |
| POST | `/api/v1/batches/{id}/controls` | Record positive/negative controls |
| POST | `/api/v1/batches/{id}/validate` | Mandatory validation of controls |
| POST | `/api/v1/diagnosis/analyze` | Sample analysis |
| GET | `/api/v1/diagnosis/jobs` | List jobs |
| POST | `/api/v1/diagnosis/reports/{id}/approve` | Result approval by a user |
| GET | `/api/v1/audit/` | Audit log |
| GET | `/api/v1/dashboard/summary` | Operator dashboard summary |
| POST | `/api/v1/ml/evaluate-pilot` | Se/Sp + CI on pilot data |
| POST | /api/v1/research-models/qpcr-curve | Research-only qPCR amplification-pattern classification and Ct estimation |
| POST | /api/v1/research-models/hiv-dilution | Research-only log10 concentration estimates for type=std dilution rows only |
| GET | `/dashboard` | Laboratory operator UI |

## Phase 3 — Edge / Fleet / Multi-center

- Locked ONNX kiosk bundle: `python scripts/build_edge_bundle.py --version v1`
- Resilient sync (retry/backoff + conflict): `POST /edge/offline/sync`
- Model fleet: `/api/v1/fleet/releases` · `/manifest/{device_id}` · `scripts/fleet_update_device.py`
- Multi-tenant: `/api/v1/tenants/` · `/centers/{id}/aggregate`
- Latency SLA on a weak CPU: `EDGE_LATENCY_SLA_MS=100` + ORT single-thread

```bash
alembic upgrade head
pip install -e ".[edge]"
```

### Production tenant boundaries

- Migration 008 adds users.tenant_id, optional users.center_id, and the explicit users.is_platform_admin flag.
- Existing accounts are deliberately not auto-assigned. In staging/production, an account without an active tenant is denied access until it is provisioned.
- A platform administrator must be provisioned through a controlled database operation (is_platform_admin = true). Tenant administrators can create users only inside their own tenant; center assignments are validated against that tenant.
- Sample list/get/create, calibration registration/read, and persisted qPCR imports apply the authenticated tenant and optional center scope. Client-supplied tenant/center identifiers are overridden for tenant-scoped users.
- Sample ingestion validates instrument ownership and calibration-lot ownership. Tenant-scoped users cannot attach an unscoped assay batch; batch associations remain platform-admin-only until the batch model and its queries receive tenant scope.
- Operational routers that do not yet enforce row-level tenant scope (batches, research model administration, validation, change control, LIS, drift, fleet, audit, dashboard, ML and Edge) are platform-administrator-only outside development. This is a fail-closed interim restriction, not a claim that every tenant workflow is production-ready.
- Non-development login attempts are throttled through Redis: five failed attempts per email or source IP in a 15-minute window. If Redis is unavailable, authentication fails closed with HTTP 503 rather than bypassing the limit.
- New user passwords must be 12–128 characters and contain at least three of lowercase, uppercase, digits, and non-alphanumeric characters. Migration 009 marks pre-existing accounts for mandatory password rotation; protected API access remains blocked until the user uses POST /api/v1/auth/password-reset with their current credential and a new compliant password. This is credential rotation, not forgotten-password recovery; email reset tokens and administrator recovery workflow are not implemented yet.
- Outside development, PostgreSQL must use sslmode=require/verify-ca/verify-full, Redis connections must use rediss://, and S3 plus offline-sync endpoints must use HTTPS. Configuration validation rejects plaintext transports.
- The application image runs as UID/GID 10001 rather than root. Compose uses a short-lived root init service only to prepare ownership on the shared data bind mount before the API and worker start.
- PostgreSQL backups use custom-format dumps with mode 0600 and SHA-256 sidecars. Restore tooling requires explicit confirmation and restores into a separate database rather than overwriting the source. The infrastructure workflow performs a disposable backup/restore round-trip and compares the Alembic revision and public table count. Production off-site encryption, retention policy, and scheduled backup orchestration still require deployment-specific configuration.
- The infrastructure workflow verifies migration 009 against PostgreSQL: it inserts an existing account before upgrade, confirms it is marked for rotation, confirms a new account defaults to no forced rotation, then exercises downgrade/upgrade back to head.
- CI runs a strict pip-audit dependency vulnerability check and publishes an SPDX JSON software bill of materials (SBOM). Known dependency vulnerabilities block the Docker build job.
- JWT handling uses PyJWT with an explicit HS256 verification allow-list. The prior python-jose/ecdsa dependency chain was removed after the dependency audit identified advisories without upstream fixes.
- Operator backup command: BACKUP_DIR=./backups bash scripts/backup_postgres.sh. Safe restore command: BACKUP_FILE=./backups/parsel-postgres-TIMESTAMP.dump CONFIRM_RESTORE=YES bash scripts/restore_postgres.sh. Review the restored database and perform a controlled connection-string cutover; do not point a live application at it before verification.

## Phase 4 — Advanced Decision Support (Legacy Prototype / Not Clinically Validated)

- Multi-disease/marker panel: `POST /api/v1/panels/` · `POST /api/v1/panels/analyze` (default `RESP-V1`)
- Clinical explainability for the physician/biologist in the diagnosis report (`clinical_explanation`)
- Multi-kit case (qPCR + ELISA): `POST /api/v1/cases/` · `/assays` · `/fuse`
- Reassessment suggestion on suspicious QC: `GET /api/v1/reassessments/` · `POST .../accept`
- Supervised learning (HITL): `POST /api/v1/hitl/feedback` · `/export` · `/retrain`

```bash
alembic upgrade head   # includes migration 007
pytest tests/test_phase4_advanced_dss.py -q
```


## Project Structure

```
├── src/parsel_diagnostics/   # main code
│   ├── api/                     # FastAPI
│   ├── pipeline/                # QC, preprocessing, feature extraction
│   ├── ml/                      # ML models
│   └── data/                    # synthetic data generation
├── scripts/                     # helper scripts
├── data/                        # data and models
├── tests/                       # tests
└── docker-compose.yml           # Docker infrastructure
```

## Synthetic Data Generation Formula

Data generation creates synthetic signals and software-test labels only; it does not generate clinical evidence or patient results.

### Suggested Formula for qPCR Data

1. **Baseline signal modeling**: for each sample, an exponential growth curve (Sigmoid) with different parameters (slope, inflection point) is generated.
2. **Adding noise and error**: background noise (Gaussian), exponential phase fluctuations, and systematic calibration errors.
3. **Generating synthetic research labels**: simulated curves receive artificial labels for software testing only; these are not clinical ground truth.
4. **Generating the final dataset**: a database of extracted features (Ct value) with true labels.

```bash
python scripts/generate_data.py --samples 800
```


## Docker Compose development stack

The Compose stack starts PostgreSQL, Redis, MinIO Server (Chainguard-maintained container distribution), the API, and the Celery worker. A one-shot migration service applies Alembic migrations before the API and worker start. The API readiness endpoint is /api/v1/health/ready.

For a fresh development checkout, copy .env.example to .env and review every development-only credential before starting the stack. If .env already exists, do not overwrite it blindly. Start with docker compose up --build. The dedicated GitHub Actions workflow also starts this stack and verifies database migrations, Redis round trips, S3-compatible object upload/download, API readiness, and Celery worker responsiveness.

The container image is Chainguard's maintained distribution of MinIO Server, not an upstream-published MinIO image or a MinIO fork. The MinIO server software is licensed under AGPL-3.0; review license obligations before redistribution or production use. This Compose configuration is for development and CI integration only. It is not a production deployment profile. Production requires unique secrets, pinned container image digests, TLS, backups, access policies, retention controls, and an environment-specific security review. The command docker compose down -v removes persistent development volumes and their contents.


## Research model runtime bundles

Runtime model bundle packaging, checksum verification, API paths and smoke-test commands: [docs/RESEARCH_MODEL_BUNDLES_FA.md](docs/RESEARCH_MODEL_BUNDLES_FA.md).


## Research handoff software preflight

Run the software integrity preflight before creating a research handoff:

\`\`\`bash
python scripts/research_handoff_preflight.py
\`\`\`

It verifies research model checksums, Ct-use prohibition, the empty diagnostic registry's fail-closed boundary, and the non-inference QuantStudio preview. A PASS is not model validation, laboratory validation, production assurance, or TRL 5 certification.

Verify the generated handoff ZIP, internal manifest, SHA-256 sidecar, absence of .env secrets, and source commit before distribution:

\`\`\`bash
python scripts/verify_lab_handoff_package.py
\`\`\`

Rebuild the package from the latest committed HEAD before distribution; a package that records an older commit is stale.
