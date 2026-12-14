# Parsel Diagnostic Kits — Due Diligence Readiness

Assessment date: 2026-12-14  
Branch: `development`  
Scope: repository evidence and software controls only. This is not an external expert opinion, clinical validation report, regulatory clearance, or TRL certification.

## Executive status

- Current whole-product position: **TRL 4; TRL 5 not yet demonstrated**.
- The software and research evidence package is materially more reviewable than a prototype-only submission.
- GitHub Actions CI run [49291196007](https://github.com/Parsel-Official/Parsel-Diagnostic-Kits/actions/runs/49291196007) for exact commit `b7113af32e12bce3320a6ec8008ee34a51fec13a` completed successfully on 2026-12-14. All four jobs passed: Unit tests, Lint, Audit committed public qPCR archives, and Docker build.
- The product still lacks verified end-to-end operation in the intended laboratory environment using the intended instrument/assay and independent reference results.
- A domain expert must determine whether the evidence meets the applicable TRL framework and intended-use requirements.

## Evidence available for review

| Area | Repository evidence | What it establishes |
|---|---|---|
| Research model — qPCR amplification curves | `docs/evidence/qpcr_xgboost_tuned/` | Reproducible research performance on a grouped holdout from the source dataset; not clinical disease accuracy |
| Research model — HIV dilution standards | `docs/evidence/hiv_standard/` | Regression performance on held-out standard runs; not patient viral-load validation |
| Dataset provenance and limitations | `docs/DATASET_INVENTORY.md` | Source-level dataset inventory, intended scope and limitations |
| Data ingestion | `docs/REAL_DATA_INGESTION.md`, CSV/RDML importers and tests | Import handling, rejection of incomplete curves and avoidance of fabricated QC values |
| Raw-file traceability | `src/parsel_diagnostics/api/routes/import_qpcr.py`, `src/parsel_diagnostics/core/storage.py`, `tests/test_qpcr_raw_archive.py` | SHA-256 of uploaded bytes, content-addressed object key, audit URI and fail-closed production storage behavior |
| Software verification | GitHub Actions CI | Test/lint/archive-audit/container-build status for the specific commit shown by the run |
| Validation plan | `docs/validation/CLINICAL_PERFORMANCE_VALIDATION_PROTOCOL_FA.md` | Draft framework for future independent study; not evidence that a study has occurred |
| TRL gap analysis | `docs/evidence/TRL5_FINAL_GAP_ASSESSMENT_FA.md` | Current known blockers and evidence boundaries |

## Critical controls added during this readiness pass

### Production configuration fails closed

Production settings now reject:
- disabled authentication;
- debug mode;
- simulated pipeline mode;
- default or short JWT and edge-bundle secrets;
- bundled development database and S3 credentials;
- Redis URLs without authentication.

The checked-in `.env.example` is explicitly labelled development-only. Production still requires the operator to supply unique secrets and credentials through a secure deployment mechanism; the repository does not prove that a production environment has been configured.

### Invalid self-validation path blocked

The previous clinical-validation service fitted a new model on the same dataset it evaluated, then permitted the resulting resubstitution score to be signed. That is not independent validation and could create a misleading pass.

The endpoint now records the protocol as `blocked`, marks `passed=false`, records the reason in the audit trail, and refuses sign-off. This is intentionally fail-closed. It remains blocked until the implementation evaluates a pre-trained, checksum-verified, locked model against a provenance-verified independent holdout cohort under a pre-specified analysis plan.

## Remaining gates before a defensible TRL 5 review

### Must be completed in the relevant laboratory environment
1. Freeze the intended use: target analyte/condition, specimen type, assay/kit, instrument/export format, intended users and exact role of Parsel output.
2. Run representative real instrument exports through the deployed product from upload to QC, inference and report.
3. Preserve the independent reference-method result for each included sample and define discordance adjudication before analysis.
4. Use a locked model and a holdout cohort that was not used for training, feature selection, threshold selection or tuning.
5. Demonstrate the intended instrument, reagent lot and relevant operating conditions; document invalids, exclusions and missing data.
6. Have the protocol, acceptance criteria, statistical analysis and results reviewed by an independent qualified laboratory/statistical expert.
7. Record environment identity, software/model hashes, operator roles, timestamps, raw-file hashes and audit verification.

### Must be completed for deployment assurance
1. Deploy PostgreSQL, Redis and S3-compatible object storage in a controlled staging environment.
2. Verify authentication, role separation, tenant isolation and audit access with negative as well as positive tests.
3. Configure encryption in transit/at rest, least-privilege storage credentials, retention/versioning or object-lock controls, backups and a witnessed restore test.
4. Run integration and load tests against the actual deployment topology; Docker image build is not an integration test.
5. Measure edge performance on the target low-power hardware, not the developer workstation.
6. Verify model artifact checksums, registry state, rollback and release/change-control records.

## Expert review checklist

- [ ] Intended use and product boundary approved.
- [ ] Intended instrument, assay and sample matrix confirmed.
- [ ] Real relevant-environment workflow witnessed.
- [ ] Independent reference labels and adjudication verified.
- [ ] Model frozen before holdout evaluation.
- [ ] Statistical plan and sample-size rationale approved.
- [ ] Sensitivity/specificity and confidence intervals reviewed where applicable.
- [ ] Invalid rate, missingness, subgroup and lot/device effects reviewed.
- [ ] Raw data, hashes, audit trail and access controls verified.
- [ ] Production deployment, backup and restore evidence inspected.
- [ ] Residual risks and limitations accepted by the responsible expert.
- [ ] TRL level and scope formally signed by the authorized reviewer.

## Explicit limitations

- A successful CI run demonstrates only the checks implemented in that workflow for its exact commit.
- Public research datasets are not a substitute for an independent cohort from the intended environment.
- The qPCR amplification-curve task and HIV dilution-standard regression task are distinct; they must not be combined into one clinical intended-use claim.
- No code change, simulated dataset, public benchmark or draft protocol can stand in for a real laboratory study or an expert's formal determination.
- Until the remaining gates are evidenced, whole-product TRL 5 must not be claimed.

## Review entry

The reviewer should record name, role/qualification, organization, review date, exact commit SHA, documents inspected, deviations, decision, conditions and signature in a controlled record outside this developer-authored draft.
