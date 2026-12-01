"""Testes unitários sintéticos; nenhum fixture é evidência meteorológica real."""

import hashlib
import json
import unittest
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from tools import pvca01_1_coletor_evidencias_reais as collector


def synthetic_payload(start="2026-04-14T00:00:00Z", count=48):
    """Build in-memory synthetic API-shaped data for tests only."""
    start_time = datetime.fromisoformat(start.replace("Z", "+00:00"))
    times = [
        (start_time + timedelta(hours=index)).isoformat().replace("+00:00", "Z")
        for index in range(count)
    ]
    return {
        "latitude": -21.75,
        "longitude": -46.5,
        "elevation": 1208.0,
        "timezone": "GMT",
        "timezone_abbreviation": "GMT",
        "utc_offset_seconds": 0,
        "hourly_units": {name: "synthetic-unit" for name in collector.HOURLY_VARIABLES},
        "hourly": {
            "time": times,
            **{name: [float(index) for index in range(count)] for name in collector.HOURLY_VARIABLES},
        },
    }


class SyntheticClock:
    def __init__(self):
        self.value = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)

    def __call__(self):
        result = self.value
        self.value += timedelta(seconds=1)
        return result


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.params = collector.build_params("2026-04-14T00:00")

    def test_query_uses_exact_run_parameters_without_credentials(self):
        url = collector.build_url(collector.ENDPOINT, self.params)
        parsed = parse_qs(urlparse(url).query)
        self.assertEqual(parsed["run"], ["2026-04-14T00:00"])
        self.assertEqual(parsed["models"], ["ecmwf_ifs025"])
        self.assertEqual(parsed["latitude"], ["-21.7874"])
        self.assertEqual(parsed["longitude"], ["-46.5614"])
        self.assertEqual(parsed["cell_selection"], ["land"])
        self.assertFalse(any("key" in name.casefold() or "token" in name.casefold() for name in parsed))
        with self.assertRaises(ValueError):
            collector.build_url(collector.ENDPOINT, {"api_key": "synthetic-secret"})

    def test_valid_response_reports_location_units_coverage_and_hash(self):
        body = json.dumps(synthetic_payload(), separators=(",", ":")).encode("utf-8")
        result = collector._capture_with_body(
            {"id": "TEST", "package": "TEST", "role": "synthetic_test", "run": self.params["run"]},
            2,
            fetcher=lambda url, timeout: collector.FetchResult(200, {"date": "Wed, 01 Dec 2026 12:00:00 GMT"}, body),
            clock=SyntheticClock(),
        )
        metadata, captured = result
        analysis = metadata["analysis"]
        self.assertEqual(captured, body)
        self.assertEqual(metadata["raw_response_sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(analysis["status"], "COMPLETA")
        self.assertEqual(analysis["temporal_metadata"]["observed_timestamps"], 48)
        self.assertEqual(analysis["reported_location"]["latitude"], -21.75)
        self.assertEqual(analysis["variables"]["units_reported"]["cape"], "synthetic-unit")
        self.assertFalse(analysis["spatial_metadata"]["native_cell_or_pixel_id_returned"])

    def test_null_values_are_reported_without_becoming_zero(self):
        payload = synthetic_payload()
        payload["hourly"]["precipitation"][0] = None
        body = json.dumps(payload).encode("utf-8")
        analysis = collector.inspect_payload(body, self.params)
        self.assertEqual(analysis["status"], "COMPLETA_COM_VALORES_AUSENTES")
        self.assertEqual(analysis["variables"]["missing_value_counts"]["precipitation"], 1)
        self.assertIsNone(payload["hourly"]["precipitation"][0])

    def test_missing_variable_and_short_series_are_incomplete(self):
        payload = synthetic_payload()
        del payload["hourly"]["cape"]
        payload["hourly"]["temperature_2m"] = payload["hourly"]["temperature_2m"][:-1]
        analysis = collector.inspect_payload(json.dumps(payload).encode(), self.params)
        self.assertEqual(analysis["status"], "RESPOSTA_INCOMPLETA")
        self.assertIn("cape", analysis["variables"]["missing"])
        self.assertIn("temperature_2m", analysis["variables"]["malformed"])

    def test_temporal_gaps_and_invalid_json_are_not_hidden(self):
        payload = synthetic_payload(count=3)
        payload["hourly"]["time"][2] = "2026-04-14T04:00:00Z"
        for name in collector.HOURLY_VARIABLES:
            payload["hourly"][name] = payload["hourly"][name][:3]
        gap_report = collector.inspect_payload(json.dumps(payload).encode(), self.params)
        self.assertEqual(gap_report["status"], "RESPOSTA_INCOMPLETA")
        self.assertTrue(gap_report["temporal_metadata"]["gaps"])
        invalid_report = collector.inspect_payload(b"not-json", self.params)
        self.assertEqual(invalid_report["status"], "RESPOSTA_INVALIDA")

    def test_http_error_body_and_transport_error_are_recorded(self):
        target = {"id": "TEST", "package": "TEST", "role": "synthetic_test", "run": self.params["run"]}
        http_result, http_body = collector._capture_with_body(
            target,
            2,
            fetcher=lambda url, timeout: collector.FetchResult(404, {"content-type": "text/plain"}, b"not found"),
            clock=SyntheticClock(),
        )
        self.assertEqual(http_result["analysis"]["status"], "ERRO_HTTP")
        self.assertEqual(http_body, b"not found")
        transport_result, transport_body = collector._capture_with_body(
            target,
            2,
            fetcher=lambda url, timeout: collector.FetchResult(None, {}, None, {"type": "TimeoutError", "message": "synthetic timeout"}),
            clock=SyntheticClock(),
        )
        self.assertEqual(transport_result["analysis"]["status"], "FALHA_DE_TRANSPORTE")
        self.assertIsNone(transport_body)
        self.assertEqual(transport_result["transport_error"]["type"], "TimeoutError")

    def test_pairwise_overlap_is_exact_and_does_not_change_scientific_state(self):
        results = []
        for target_id, start in (
            ("SYNTH_P10", "2026-04-14T00:00:00Z"),
            ("SYNTH_P11", "2026-04-15T00:00:00Z"),
        ):
            payload = synthetic_payload(start=start)
            analysis = collector.inspect_payload(json.dumps(payload).encode(), self.params)
            results.append({"target": {"id": target_id}, "analysis": analysis})
        overlaps = collector.pairwise_temporal_overlaps(results)
        self.assertEqual(overlaps[0]["common_count"], 24)
        self.assertEqual(overlaps[0]["common_instants_utc"][0], "2026-04-15T00:00:00.000Z")
        self.assertFalse(overlaps[0]["scientific_decision_changed"])


if __name__ == "__main__":
    unittest.main()
