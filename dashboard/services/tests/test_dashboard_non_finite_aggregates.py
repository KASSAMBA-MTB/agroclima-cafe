"""Regression coverage for non-finite values in dashboard aggregates."""

import math
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

from dashboard.services.chart_service import ChartService
from dashboard.services.dashboard_service import DashboardService


class DashboardRegionalNonFiniteAggregateTests(TestCase):
    FIELDS = (
        "humidity",
        "precipitation_1h_mm",
        "precipitation_24h_mm",
        "eto_mm_day",
        "wind_speed",
        "cloud_cover",
    )

    def _build_context(self, field, value, other_values=(2.0, 4.0)):
        service = DashboardService.__new__(DashboardService)
        service._current_weather_dtos = {
            "A": SimpleNamespace(temperature=10.0, **{field: value}),
            "B": SimpleNamespace(temperature=12.0, **{field: other_values[0]}),
            "C": SimpleNamespace(temperature=14.0, **{field: other_values[1]}),
        }
        service.history_service = MagicMock()
        service.history_service.precipitation_7d_mm.return_value = None
        service.history_service.precipitation_30d_mm.return_value = None
        municipalities = [SimpleNamespace(nome=name) for name in ("A", "B", "C")]
        queryset = MagicMock()
        queryset.order_by.return_value = municipalities
        with patch(
            "dashboard.services.dashboard_service.Municipio.objects.all",
            return_value=queryset,
        ):
            return service._build_canonical_weather_context()

    def test_non_finite_values_make_corresponding_regional_indicator_unavailable(self):
        for field in self.FIELDS:
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, value=value):
                    context = self._build_context(field, value)
                    output_key = {
                        "humidity": "humidity",
                        "precipitation_1h_mm": "precipitation_1h_mm",
                        "precipitation_24h_mm": "precipitation_24h_mm",
                        "eto_mm_day": "eto_mm_day",
                        "wind_speed": "wind_speed",
                        "cloud_cover": "cloud_cover",
                    }[field]
                    self.assertIsNone(context[output_key])

    def test_boolean_is_not_accepted_as_numeric_weather_measurement(self):
        context = self._build_context("precipitation_24h_mm", True)
        self.assertIsNone(context["precipitation_24h_mm"])

    def test_finite_zero_and_extreme_values_remain_numeric(self):
        context = self._build_context("precipitation_24h_mm", 0.0)
        self.assertEqual(context["precipitation_24h_mm"], 2.0)
        extreme = self._build_context("wind_speed", 1e100)
        self.assertTrue(math.isfinite(extreme["wind_speed"]))
        largest = float.fromhex("0x1.fffffffffffffp+1023")
        extreme_mean = self._build_context(
            "precipitation_24h_mm",
            largest,
            other_values=(largest, largest),
        )
        self.assertEqual(extreme_mean["precipitation_24h_mm"], largest)


class ChartServiceFiniteNumberTests(TestCase):
    def test_valid_numbers_excludes_missing_boolean_nan_and_infinities(self):
        self.assertEqual(
            ChartService._valid_numbers(
                [1.5, 0, None, True, float("nan"), float("inf"), float("-inf"), "3"]
            ),
            [1.5, 0.0, 3.0],
        )
