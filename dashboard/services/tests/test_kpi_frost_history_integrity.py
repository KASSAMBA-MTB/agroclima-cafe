import math
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from dashboard.services.kpi_service import KPIService


class KPIHistoricalFrostContextTests(unittest.TestCase):
    def _context(self, values):
        records = [
            SimpleNamespace(temperatura_minima=value, data=date(2026, 1, index + 1))
            for index, value in enumerate(values)
        ]
        queryset = SimpleNamespace(order_by=lambda *_args: records)
        with patch(
            "dashboard.services.kpi_service.HistoricalWeatherDaily.objects.filter",
            return_value=queryset,
        ):
            return KPIService.__new__(KPIService)._get_historical_frost_context(
                SimpleNamespace(pk=1)
            )

    def test_no_history_and_only_missing_or_non_finite_values_remain_unknown(self):
        empty = self._context([])
        invalid = self._context([None, math.nan, math.inf, -math.inf])
        for result in (empty, invalid):
            self.assertIsNone(result["historical_frost"])
            self.assertIsNone(result["historical_total_days"])
            self.assertIsNone(result["historical_frost_days"])
            self.assertIsNone(result["historical_frost_frequency"])
            self.assertIsNone(result["historical_frost_episodes"])
            self.assertIsNone(result["historical_min_temperature"])

    def test_zero_and_finite_values_produce_counts_and_frequency(self):
        result = self._context([0.0, 5.0, -2.0])
        self.assertTrue(result["historical_frost"])
        self.assertEqual(result["historical_total_days"], 3)
        self.assertEqual(result["historical_frost_days"], 2)
        self.assertAlmostEqual(result["historical_frost_frequency"], 2 / 3)
        self.assertEqual(result["historical_frost_episodes"], 2)
        self.assertEqual(result["historical_min_temperature"], -2.0)

    def test_non_finite_values_do_not_change_valid_day_or_frost_counts(self):
        result = self._context([math.nan, 0.0, math.inf, 5.0, -math.inf])
        self.assertTrue(result["historical_frost"])
        self.assertEqual(result["historical_total_days"], 2)
        self.assertEqual(result["historical_frost_days"], 1)
        self.assertEqual(result["historical_frost_frequency"], 0.5)
        self.assertEqual(result["historical_min_temperature"], 0.0)

    def test_valid_non_frost_days_are_observed_zero_not_missing(self):
        result = self._context([1.0, 8.0])
        self.assertFalse(result["historical_frost"])
        self.assertEqual(result["historical_total_days"], 2)
        self.assertEqual(result["historical_frost_days"], 0)
        self.assertEqual(result["historical_frost_frequency"], 0.0)
        self.assertEqual(result["historical_frost_episodes"], 0)

    def test_get_kpis_preserves_historical_absence_in_returned_contract(self):
        service = KPIService.__new__(KPIService)
        service.iac = MagicMock(
            return_value={
                "index": 0,
                "classification": "test",
                "color": "#000000",
                "icon": "test",
                "scores": {},
            }
        )
        service._get_historical_frost_context = MagicMock(
            return_value={
                "historical_frost": None,
                "historical_total_days": None,
                "historical_frost_days": None,
                "historical_frost_frequency": None,
                "historical_frost_episodes": None,
                "historical_min_temperature": None,
            }
        )
        municipality = SimpleNamespace(id=1, nome="A", altitude=0)
        queryset = MagicMock()
        queryset.order_by.return_value = [municipality]
        context = {
            "municipio": municipality,
            "observation": None,
            "temperature": None,
            "humidity": None,
            "precipitation_1h_mm": None,
            "precipitation_24h_mm": None,
            "precipitation_7d_mm": None,
            "precipitation_30d_mm": None,
            "eto_mm_day": None,
            "precipitation_24h_values": [],
            "rain_now": None,
            "wind_speed": None,
            "cloud_cover": None,
        }
        with patch(
            "dashboard.services.kpi_service.Municipio.objects.all",
            return_value=queryset,
        ), patch(
            "dashboard.services.kpi_service.Municipio.objects.count",
            return_value=1,
        ):
            result = service.get_kpis(canonical_context=context)

        for key in (
            "historical_frost",
            "historical_total_days",
            "historical_frost_days",
            "historical_frost_frequency",
            "historical_frost_episodes",
            "historical_min_temperature",
        ):
            self.assertIsNone(result[key], key)

    def test_invalid_source_records_do_not_create_evidence_in_kpi_payload(self):
        service = KPIService.__new__(KPIService)
        service.iac = MagicMock(
            return_value={
                "index": 0,
                "classification": "test",
                "color": "#000000",
                "icon": "test",
                "scores": {},
            }
        )
        municipality = SimpleNamespace(id=1, nome="A", altitude=0)
        municipality_queryset = MagicMock()
        municipality_queryset.order_by.return_value = [municipality]
        records = [
            SimpleNamespace(temperatura_minima=value, data=date(2026, 1, index + 1))
            for index, value in enumerate((None, math.nan, math.inf, -math.inf))
        ]
        historical_queryset = SimpleNamespace(order_by=lambda *_args: records)
        context = {
            "municipio": municipality,
            "observation": None,
            "temperature": None,
            "humidity": None,
            "precipitation_1h_mm": None,
            "precipitation_24h_mm": None,
            "precipitation_7d_mm": None,
            "precipitation_30d_mm": None,
            "eto_mm_day": None,
            "precipitation_24h_values": [],
            "rain_now": None,
            "wind_speed": None,
            "cloud_cover": None,
        }
        with patch(
            "dashboard.services.kpi_service.Municipio.objects.all",
            return_value=municipality_queryset,
        ), patch(
            "dashboard.services.kpi_service.Municipio.objects.count",
            return_value=1,
        ), patch(
            "dashboard.services.kpi_service.HistoricalWeatherDaily.objects.filter",
            return_value=historical_queryset,
        ):
            result = service.get_kpis(canonical_context=context)

        self.assertIsNone(result["historical_frost"])
        self.assertIsNone(result["historical_total_days"])
        self.assertIsNone(result["historical_frost_days"])
        self.assertIsNone(result["historical_frost_frequency"])
        self.assertIsNone(result["historical_frost_episodes"])
        self.assertIsNone(result["historical_min_temperature"])
