import unittest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from clima.services.history_service import HistoryService


class HistoricalPrecipitationFiniteTests(unittest.TestCase):
    def _run_window(self, days, values):
        end = date(2026, 12, 17)
        records = [
            {
                "data": end - timedelta(days=days - index - 1),
                "precipitacao_media_regiao": value,
            }
            for index, value in enumerate(values)
        ]
        queryset = MagicMock()
        queryset.values.return_value.annotate.return_value.order_by.return_value = records
        with patch(
            "clima.services.history_service.HistoricalWeatherDaily.objects.filter",
            return_value=queryset,
        ):
            service = HistoryService()
            return service._precipitation_accumulated_days(
                days=days,
                reference_date=end,
            )

    def test_nan_or_infinite_daily_mean_makes_window_unavailable(self):
        for days in (7, 30):
            for invalid in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(days=days, invalid=invalid):
                    values = [1.0] * days
                    values[days // 2] = invalid
                    self.assertIsNone(self._run_window(days, values))

    def test_zero_daily_precipitation_remains_valid(self):
        self.assertEqual(self._run_window(7, [0.0] * 7), 0.0)

    def test_finite_daily_values_that_overflow_total_make_window_unavailable(self):
        self.assertIsNone(self._run_window(7, [1e308] * 7))
