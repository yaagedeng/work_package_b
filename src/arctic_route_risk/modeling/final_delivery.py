"""Final delivery model asset checks for Work Package B.

These helpers intentionally keep model assets separate from the formal
RiskFrame schema. Work Package C still receives the frozen BC v2 payload
fields, while B can verify and load the trained route-risk model artifacts
when an operator explicitly enables the final delivery configuration.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from arctic_route_risk.errors import RiskPipelineError


@dataclass(frozen=True, slots=True)
class FinalModelAsset:
    file: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class FinalModelManifest:
    schema_version: str
    model_version: str
    calibration_status: str
    route_models: tuple[FinalModelAsset, ...]
    c_contract_output: tuple[str, ...]
    optional_input: str
    evaluation_summary: dict[str, Any]
    notes: tuple[str, ...]


def default_final_model_dir() -> Path:
    """Return the checked-in final model asset directory."""

    return Path(__file__).resolve().parents[3] / "models" / "final_comprehensive_risk_model_v1"


def load_final_model_manifest(model_dir: str | Path | None = None) -> FinalModelManifest:
    """Load the final delivery model manifest without importing ML libraries."""

    directory = Path(model_dir) if model_dir is not None else default_final_model_dir()
    manifest_path = directory / "manifest.json"
    try:
        document = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RiskPipelineError(f"cannot load final model manifest: {manifest_path}") from exc
    try:
        assets = tuple(FinalModelAsset(**item) for item in document["route_models"])
        return FinalModelManifest(
            schema_version=str(document["schema_version"]),
            model_version=str(document["model_version"]),
            calibration_status=str(document["calibration_status"]),
            route_models=assets,
            c_contract_output=tuple(str(item) for item in document["c_contract_output"]),
            optional_input=str(document["optional_input"]),
            evaluation_summary=dict(document["evaluation_summary"]),
            notes=tuple(str(item) for item in document["notes"]),
        )
    except (KeyError, TypeError) as exc:
        raise RiskPipelineError("final model manifest has invalid shape") from exc


def verify_final_model_assets(model_dir: str | Path | None = None) -> FinalModelManifest:
    """Verify size and sha256 for every trained final model artifact."""

    directory = Path(model_dir) if model_dir is not None else default_final_model_dir()
    manifest = load_final_model_manifest(directory)
    for asset in manifest.route_models:
        path = directory / asset.file
        try:
            payload = path.read_bytes()
        except OSError as exc:
            raise RiskPipelineError(f"final model asset is missing: {path}") from exc
        actual_size = len(payload)
        actual_sha = hashlib.sha256(payload).hexdigest()
        if actual_size != asset.size_bytes or actual_sha != asset.sha256:
            raise RiskPipelineError(f"final model asset verification failed: {path}")
    return manifest


def load_final_model_assets(model_dir: str | Path | None = None) -> dict[str, Any]:
    """Load checked final model joblib artifacts keyed by route/model file stem."""

    directory = Path(model_dir) if model_dir is not None else default_final_model_dir()
    manifest = verify_final_model_assets(directory)
    try:
        import joblib
    except ImportError as exc:
        raise RiskPipelineError(
            "joblib is required to load final model assets; install the final-model extra"
        ) from exc
    loaded: dict[str, Any] = {}
    for asset in manifest.route_models:
        path = directory / asset.file
        loaded[path.stem] = joblib.load(path)
    return loaded
