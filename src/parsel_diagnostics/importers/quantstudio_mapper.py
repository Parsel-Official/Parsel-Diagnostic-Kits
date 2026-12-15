"""Explicit, fail-closed mapping from QuantStudio raw tables to qPCR model rows.

The mapper is a research integration boundary, not evidence that instrument
signals are equivalent to the model's training signals.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from parsel_diagnostics.importers.quantstudio import QuantStudioExport
from parsel_diagnostics.ml.qpcr_curve import QPCR_CYCLE_FEATURES, QPCR_CURVE_METADATA


class QuantStudioMappingError(ValueError):
    """Raised when QuantStudio data cannot be safely mapped to model features."""


def map_quantstudio_raw_to_qpcr_model(
    export: QuantStudioExport,
    *,
    run_id: str,
    filter_set: str,
    dye: str,
    well_position_map: Mapping[int, str],
    instrument_signal_type: str,
    training_signal_type: str,
    signal_compatibility_confirmed: bool = False,
    signal_compatibility_reference: str = "",
    source_sha256: str = "",
) -> pd.DataFrame:
    """Map one explicitly selected raw filter set to the model's 40-cycle schema.

    Callers must supply an explicit well-number-to-position mapping, a
    traceable signal-compatibility review reference, and the source-file hash.
    No automatic filter-set/dye inference or cycle padding/truncation occurs.
    """
    if not signal_compatibility_confirmed:
        raise QuantStudioMappingError(
            "Signal compatibility must be independently confirmed before model mapping"
        )
    if not instrument_signal_type.strip() or not training_signal_type.strip():
        raise QuantStudioMappingError("Both instrument and training signal types are required")
    if instrument_signal_type.strip().casefold() != training_signal_type.strip().casefold():
        raise QuantStudioMappingError(
            "QuantStudio signal type does not match the model training signal type"
        )
    if not run_id.strip() or not filter_set.strip() or not dye.strip():
        raise QuantStudioMappingError("Run ID, filter set, and dye must be explicitly provided")
    if not signal_compatibility_reference.strip():
        raise QuantStudioMappingError("A review reference for signal compatibility is required")
    if len(source_sha256) != 64 or any(
        char not in "0123456789abcdefABCDEF" for char in source_sha256
    ):
        raise QuantStudioMappingError("A full source-file SHA-256 is required for provenance")

    instrument_model = export.header.get("Instrument Type", "").strip()
    if instrument_model.casefold() != "quantstudio 5":
        raise QuantStudioMappingError(
            "Export metadata does not identify the configured QuantStudio 5 model"
        )
    if not well_position_map:
        raise QuantStudioMappingError("An explicit well-number-to-position map is required")
    if export.raw_data is None:
        raise QuantStudioMappingError("QuantStudio export does not contain Raw data")

    raw = export.raw_data.copy()
    required = {"Well", "Cycle", filter_set}
    missing = required.difference(raw.columns)
    if missing:
        raise QuantStudioMappingError(
            f"Selected QuantStudio filter set or required columns are missing: {sorted(missing)}"
        )
    if raw["Well"].isna().any() or raw["Cycle"].isna().any():
        raise QuantStudioMappingError("Well and Cycle identifiers must not be missing")

    raw["Well"] = pd.to_numeric(raw["Well"], errors="coerce")
    raw["Cycle"] = pd.to_numeric(raw["Cycle"], errors="coerce")
    if raw[["Well", "Cycle"]].isna().any().any():
        raise QuantStudioMappingError("Well and Cycle identifiers must be numeric")
    if (raw["Well"] % 1 != 0).any() or (raw["Cycle"] % 1 != 0).any():
        raise QuantStudioMappingError("Well and Cycle identifiers must be integers")

    raw["Well"] = raw["Well"].astype(int)
    raw["Cycle"] = raw["Cycle"].astype(int)
    if raw.duplicated(["Well", "Cycle"]).any():
        raise QuantStudioMappingError("Duplicate Well/Cycle measurements cannot be mapped")
    if not set(raw["Well"].unique()).issubset(set(well_position_map)):
        raise QuantStudioMappingError("A well is missing from the explicit position map")

    positions = [str(value).strip() for value in well_position_map.values()]
    if any(not value for value in positions) or len(positions) != len(set(positions)):
        raise QuantStudioMappingError("Well position map must contain unique, non-empty positions")

    expected_cycles = set(range(1, len(QPCR_CYCLE_FEATURES) + 1))
    output: list[dict[str, object]] = []
    for well, group in raw.groupby("Well", sort=True):
        cycles = set(group["Cycle"].tolist())
        if cycles != expected_cycles:
            missing_cycles = sorted(expected_cycles - cycles)
            extra_cycles = sorted(cycles - expected_cycles)
            raise QuantStudioMappingError(
                f"Well {well} must contain exactly cycles 1-40; "
                f"missing={missing_cycles}, extra={extra_cycles}"
            )

        values = pd.to_numeric(group[filter_set], errors="coerce")
        array = values.to_numpy(dtype=float)
        if not np.isfinite(array).all():
            raise QuantStudioMappingError(
                f"Well {well} contains missing or non-finite {filter_set} measurements"
            )
        ordered = group.assign(_signal=array).sort_values("Cycle")
        record: dict[str, object] = {
            "card": run_id,
            "dye": dye,
            "position": str(well_position_map[well]).strip(),
            "instrument_model": instrument_model,
            "filter_set": filter_set,
            "instrument_signal_type": instrument_signal_type.strip(),
            "signal_compatibility_reference": signal_compatibility_reference.strip(),
            "source_sha256": source_sha256.casefold(),
        }
        record.update(
            {
                feature: float(value)
                for feature, value in zip(QPCR_CYCLE_FEATURES, ordered["_signal"], strict=True)
            }
        )
        output.append(record)

    provenance_columns = [
        "instrument_model",
        "filter_set",
        "instrument_signal_type",
        "signal_compatibility_reference",
        "source_sha256",
    ]
    result = pd.DataFrame(
        output,
        columns=list(QPCR_CURVE_METADATA) + provenance_columns + list(QPCR_CYCLE_FEATURES),
    )
    if result.empty:
        raise QuantStudioMappingError("No complete QuantStudio wells are available for mapping")
    return result
