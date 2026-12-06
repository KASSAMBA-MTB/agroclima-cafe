"""Coletor experimental isolado para reacquirir runs arquivados do Open-Meteo.

Este módulo não importa Django, não persiste no banco e não altera os pacotes
experimentais existentes. Cada resposta HTTP é salva como bytes brutos, com um
sidecar de requisição/resposta e referência SHA-256.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


COLLECTOR_VERSION = "pvca01_1_independent_single_runs_collector.v1"
ENDPOINT = "https://single-runs-api.open-meteo.com/v1/forecast"
MODEL = "ecmwf_ifs025"
REQUEST_LATITUDE = "-21.7874"
REQUEST_LONGITUDE = "-46.5614"
CELL_SELECTION = "land"
TIMEZONE_NAME = "GMT"
FORECAST_DAYS = "2"
HOURLY_VARIABLES = (
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_direction_10m",
    "pressure_msl",
    "surface_pressure",
    "cape",
    "temperature_850hPa",
    "relative_humidity_850hPa",
    "geopotential_height_850hPa",
    "temperature_500hPa",
    "geopotential_height_500hPa",
)
EXPECTED_HOURLY_COUNT = 48

TARGETS = (
    {"id": "P9_RUN_20261003T0000", "package": "P9", "role": "run_registrado", "run": "2026-10-03T00:00"},
    {"id": "P10_RUN_20260402T0000", "package": "P10", "role": "run_registrado", "run": "2026-04-02T00:00"},
    {
        "id": "P10_SUPPLEMENTAL_RUN_20260414T0000",
        "package": "P10",
        "role": "run_suplementar_de_sobreposicao_temporal",
        "run": "2026-04-14T00:00",
    },
    {"id": "P11_RUN_20260415T0000", "package": "P11", "role": "run_registrado", "run": "2026-04-15T00:00"},
)

SOURCE_DOCUMENTS = {
    "single_runs_api": "https://open-meteo.com/en/docs/single-runs-api",
    "ecmwf_model": "https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single",
}

SAFE_RESPONSE_HEADERS = (
    "date",
    "content-type",
    "content-length",
    "content-encoding",
    "etag",
    "last-modified",
    "server",
)


@dataclass(frozen=True)
class FetchResult:
    status: int | None
    headers: dict[str, str]
    body: bytes | None
    error: dict[str, str] | None = None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def build_params(run: str) -> dict[str, str]:
    return {
        "latitude": REQUEST_LATITUDE,
        "longitude": REQUEST_LONGITUDE,
        "timezone": TIMEZONE_NAME,
        "cell_selection": CELL_SELECTION,
        "models": MODEL,
        "hourly": ",".join(HOURLY_VARIABLES),
        "forecast_days": FORECAST_DAYS,
        "run": run,
    }


def build_url(endpoint: str, params: dict[str, str]) -> str:
    forbidden = ("token", "secret", "password", "credential", "api_key", "apikey")
    if any(any(part in key.casefold() for part in forbidden) for key in params):
        raise ValueError("credential-like request parameter is prohibited")
    return f"{endpoint}?{urlencode(params)}"


def http_get(url: str, timeout: float) -> FetchResult:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "User-Agent": f"{COLLECTOR_VERSION} (experimental; no credentials)",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return FetchResult(
                status=response.status,
                headers={key.casefold(): value for key, value in response.headers.items()},
                body=response.read(),
            )
    except HTTPError as exc:
        return FetchResult(
            status=exc.code,
            headers={key.casefold(): value for key, value in (exc.headers or {}).items()},
            body=exc.read(),
            error={"type": type(exc).__name__, "message": str(exc)},
        )
    except (URLError, TimeoutError, OSError) as exc:
        return FetchResult(
            status=None,
            headers={},
            body=None,
            error={"type": type(exc).__name__, "message": str(exc)},
        )


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def inspect_payload(body: bytes, params: dict[str, str]) -> dict[str, object]:
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"status": "RESPOSTA_INVALIDA", "parse_error": str(exc)}
    if not isinstance(payload, dict):
        return {"status": "RESPOSTA_INVALIDA", "parse_error": "JSON root is not an object"}
    if payload.get("error") is True:
        return {
            "status": "RESPOSTA_COM_ERRO_DO_PROVEDOR",
            "provider_error": payload.get("reason"),
            "provider_error_code": payload.get("error_code"),
        }

    hourly = payload.get("hourly")
    hourly_units = payload.get("hourly_units")
    if not isinstance(hourly, dict):
        return {"status": "RESPOSTA_INCOMPLETA", "structural_errors": ["hourly ausente ou inválido"]}
    if not isinstance(hourly_units, dict):
        hourly_units = {}

    times_raw = hourly.get("time")
    times = times_raw if isinstance(times_raw, list) else []
    missing_variables = [name for name in HOURLY_VARIABLES if name not in hourly]
    malformed_variables = [
        name
        for name in HOURLY_VARIABLES
        if name in hourly and (not isinstance(hourly[name], list) or len(hourly[name]) != len(times))
    ]
    structural_errors: list[str] = []
    if not isinstance(times_raw, list):
        structural_errors.append("hourly.time ausente ou inválido")
    if missing_variables:
        structural_errors.append("variáveis ausentes")
    if malformed_variables:
        structural_errors.append("comprimento/tipo de série incompatível")
    if len(times) != EXPECTED_HOURLY_COUNT:
        structural_errors.append(f"quantidade de horários {len(times)} != {EXPECTED_HOURLY_COUNT}")

    parsed_times = [_parse_time(value) for value in times]
    invalid_times = [times[index] for index, value in enumerate(parsed_times) if value is None]
    valid_times = [value for value in parsed_times if value is not None]
    if invalid_times:
        structural_errors.append("timestamps inválidos")
    duplicate_count = len(valid_times) - len(set(valid_times))
    if duplicate_count:
        structural_errors.append("timestamps duplicados")
    sorted_times = sorted(set(valid_times))
    temporal_gaps = [
        {"after": iso_utc(left), "before": iso_utc(right), "gap_seconds": int((right - left).total_seconds())}
        for left, right in zip(sorted_times, sorted_times[1:])
        if right - left != timedelta(hours=1)
    ]
    if temporal_gaps:
        structural_errors.append("lacunas temporais na série horária")

    missing_value_counts: dict[str, int] = {}
    for name in HOURLY_VARIABLES:
        values = hourly.get(name)
        if isinstance(values, list):
            missing_value_counts[name] = sum(value is None for value in values)

    if structural_errors:
        status = "RESPOSTA_INCOMPLETA"
    elif any(missing_value_counts.values()):
        status = "COMPLETA_COM_VALORES_AUSENTES"
    else:
        status = "COMPLETA"

    return {
        "status": status,
        "provider_error": payload.get("reason") if payload.get("error") else None,
        "requested_run": params["run"],
        "response_model_parameter": params["models"],
        "requested_coordinates": {
            "latitude": float(params["latitude"]),
            "longitude": float(params["longitude"]),
        },
        "reported_location": {
            key: payload.get(key)
            for key in ("latitude", "longitude", "elevation", "timezone", "timezone_abbreviation", "utc_offset_seconds")
        },
        "spatial_metadata": {
            "cell_selection": params["cell_selection"],
            "reported_cell_center": {"latitude": payload.get("latitude"), "longitude": payload.get("longitude")},
            "crs": "WGS84",
            "crs_source": SOURCE_DOCUMENTS["ecmwf_model"],
            "model_grid_resolution": "0.25°",
            "resolution_source": SOURCE_DOCUMENTS["ecmwf_model"],
            "native_cell_or_pixel_id_returned": False,
            "cell_identity_note": "No native cell/pixel identifier is returned; the observable identity is model + cell_selection + reported WGS84 center.",
        },
        "temporal_metadata": {
            "requested_run": params["run"],
            "timezone_requested": params["timezone"],
            "timezone_reported": payload.get("timezone"),
            "expected_frequency": "hourly",
            "observed_timestamps": len(times),
            "coverage_start_utc": iso_utc(min(valid_times)) if valid_times else None,
            "coverage_end_utc": iso_utc(max(valid_times)) if valid_times else None,
            "invalid_timestamps": invalid_times,
            "duplicate_timestamp_count": duplicate_count,
            "gaps": temporal_gaps,
        },
        "variables": {
            "requested": list(HOURLY_VARIABLES),
            "missing": missing_variables,
            "malformed": malformed_variables,
            "units_reported": {name: hourly_units.get(name) for name in HOURLY_VARIABLES if name in hourly_units},
            "missing_value_counts": missing_value_counts,
        },
        "valid_times_utc": [iso_utc(value) for value in valid_times],
        "structural_errors": structural_errors,
    }


def pairwise_temporal_overlaps(results: Iterable[dict[str, object]]) -> list[dict[str, object]]:
    eligible = []
    for result in results:
        analysis = result.get("analysis", {})
        if analysis.get("status") not in ("COMPLETA", "COMPLETA_COM_VALORES_AUSENTES"):
            continue
        eligible.append((result["target"]["id"], set(analysis.get("valid_times_utc", []))))
    overlaps = []
    for index, (left_id, left_times) in enumerate(eligible):
        for right_id, right_times in eligible[index + 1 :]:
            common = sorted(left_times & right_times)
            overlaps.append(
                {
                    "left": left_id,
                    "right": right_id,
                    "common_instants_utc": common,
                    "common_count": len(common),
                    "status": "SOBREPOSICAO_OBSERVADA" if common else "SEM_SOBREPOSICAO_OBSERVADA",
                    "scientific_decision_changed": False,
                }
            )
    return overlaps


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_collection(
    output_dir: Path,
    targets: Iterable[dict[str, str]] = TARGETS,
    timeout: float = 45.0,
    fetcher: Callable[[str, float], FetchResult] = http_get,
    clock: Callable[[], datetime] = utc_now,
) -> dict[str, object]:
    output_dir = output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing collection directory: {output_dir}")
    target_list = list(targets)
    if not target_list:
        raise ValueError("at least one run target is required")
    output_dir.mkdir(parents=True, exist_ok=False)
    (output_dir / "raw").mkdir()
    results: list[dict[str, object]] = []

    for target in target_list:
        result, body = _capture_with_body(target, timeout, fetcher=fetcher, clock=clock)
        stem = target["id"].lower()
        raw_path = output_dir / "raw" / f"{stem}.response.json"
        metadata_path = output_dir / f"{stem}.metadata.json"
        result["raw_response_path"] = None
        if body is not None:
            # Fetcher returns the exact HTTP entity bytes; write them without JSON reserialization.
            raw_path.write_bytes(body)
            result["raw_response_path"] = raw_path.relative_to(output_dir).as_posix()
        _write_json(metadata_path, result)
        results.append(result)

    manifest = {
        "schema": "pvca01_1_independent_real_runs_collection.v1",
        "collector_version": COLLECTOR_VERSION,
        "created_at_utc": iso_utc(clock()),
        "provider": "Open-Meteo",
        "endpoint": ENDPOINT,
        "source_documents": SOURCE_DOCUMENTS,
        "acquisition_semantics": "New archive retrieval captured now; it does not rewrite or retroactively assign provenance to historical package files.",
        "credentials_sent": False,
        "preserved_scientific_decisions": {
            "P9/P10": "NAO_APTO nas janelas observadas",
            "P9/P11": "NAO_APTO nas janelas observadas",
            "P10/P11": "INDETERMINADO",
            "global": "NENHUM_PAR_APTO",
            "comparative_metrics": "BLOQUEADAS",
            "homologation_and_operational_authorization": "PENDENTES",
        },
        "runs": results,
        "temporal_overlaps_observed": pairwise_temporal_overlaps(results),
    }
    manifest_path = output_dir / "manifest.json"
    _write_json(manifest_path, manifest)
    index = {
        "schema": "pvca01_1_independent_real_runs_index.v1",
        "manifest": {"path": "manifest.json", "sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest()},
        "responses": [
            {
                "target_id": result["target"]["id"],
                "raw_path": result["raw_response_path"],
                "metadata_path": f"{result['target']['id'].lower()}.metadata.json",
                "sha256": result["raw_response_sha256"],
                "metadata_sha256": hashlib.sha256(
                    (output_dir / f"{result['target']['id'].lower()}.metadata.json").read_bytes()
                ).hexdigest(),
                "http_status": result["http_status"],
                "analysis_status": result["analysis"]["status"],
            }
            for result in results
        ],
    }
    _write_json(output_dir / "index.json", index)
    return manifest


def _capture_with_body(
    target: dict[str, str],
    timeout: float,
    fetcher: Callable[[str, float], FetchResult],
    clock: Callable[[], datetime],
) -> tuple[dict[str, object], bytes | None]:
    params = build_params(target["run"])
    url = build_url(ENDPOINT, params)
    request_started = iso_utc(clock())
    try:
        fetched = fetcher(url, timeout)
    except Exception as exc:
        fetched = FetchResult(None, {}, None, {"type": type(exc).__name__, "message": str(exc)})
    response_received = iso_utc(clock())
    if fetched.status is None:
        analysis: dict[str, object] = {"status": "FALHA_DE_TRANSPORTE"}
    elif not 200 <= fetched.status < 300:
        analysis = {"status": "ERRO_HTTP"}
    elif fetched.body is None:
        analysis = {"status": "RESPOSTA_SEM_CORPO"}
    else:
        analysis = inspect_payload(fetched.body, params)
    headers = {key: value for key, value in fetched.headers.items() if key.casefold() in SAFE_RESPONSE_HEADERS}
    result = {
        "target": dict(target),
        "collector_version": COLLECTOR_VERSION,
        "provider": "Open-Meteo",
        "http_method": "GET",
        "endpoint": ENDPOINT,
        "request_url": url,
        "request_parameters": params,
        "request_headers": {"accept": "application/json", "accept-encoding": "identity", "authorization": "not sent"},
        "request_started_at_utc": request_started,
        "response_received_at_utc": response_received,
        "http_status": fetched.status,
        "response_headers_allowlisted": headers,
        "transport_error": fetched.error,
        "raw_response_sha256": hashlib.sha256(fetched.body).hexdigest() if fetched.body is not None else None,
        "raw_response_bytes": len(fetched.body) if fetched.body is not None else None,
        "analysis": analysis,
    }
    return result, fetched.body


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="novo diretório de coleta; não pode existir")
    parser.add_argument("--timeout", type=float, default=45.0)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    safe_root = (root / "research_outputs" / "PVCA-01.1" / "EVIDENCIAS_COLETOR_INDEPENDENTE").resolve()
    output = args.output.resolve()
    if output == safe_root or safe_root not in output.parents:
        parser.error(f"--output must be a new child of {safe_root}")
    try:
        manifest = run_collection(output, timeout=args.timeout)
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"collection setup failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "output": str(output),
        "targets": len(manifest["runs"]),
        "statuses": {run["target"]["id"]: run["analysis"]["status"] for run in manifest["runs"]},
        "manifest": str(output / "manifest.json"),
        "index": str(output / "index.json"),
    }, ensure_ascii=False, indent=2))
    return 0 if all(run["analysis"]["status"] in ("COMPLETA", "COMPLETA_COM_VALORES_AUSENTES") for run in manifest["runs"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
