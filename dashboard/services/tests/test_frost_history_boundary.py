import math
import unittest
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import dashboard.services.dashboard_service as dashboard_service_module
from core.intelligence.rules.frost_rule import FrostRule
from dashboard.services.dashboard_service import DashboardService
from dashboard.services.historical_climate_indicator_service import (
    HistoricalClimateIndicatorService,
)


class HistoricalIndicatorFiniteSeriesTests(unittest.TestCase):
    def test_non_finite_temperature_samples_are_excluded_from_history_indicators(self):
        service = HistoricalClimateIndicatorService()
        result = service.calculate(
            {
                "dias": [date(2026, 1, 1)] * 4,
                "temperatura": [0.0, -1.0, math.nan, math.inf, -math.inf],
            }
        )
        self.assertEqual(result["tendencia_termica_dias_validos"], 2)
        self.assertEqual(result["frequencia_temperaturas_criticas"], 100.0)


class FrostRuleHistoryScoreBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.rule = FrostRule()

    def _score(self, **overrides):
        fields = {
            "historical": None,
            "total_days": None,
            "frost_days": None,
            "frequency": None,
            "episodes": None,
            "minimum_temperature": None,
        }
        fields.update(overrides)
        return self.rule._history_score(**fields)

    def test_absent_history_returns_no_score_or_evidence(self):
        self.assertEqual(self._score(), (0, None))
        self.assertEqual(self._score(historical=None, total_days=0, frost_days=0, frequency=0), (0, None))

    def test_finite_history_and_observed_zero_keep_their_semantics(self):
        score, detail = self._score(
            historical=True,
            total_days=8,
            frost_days=2,
            frequency=0.25,
            episodes=1,
            minimum_temperature=-1.5,
        )
        self.assertEqual(score, 2)
        self.assertIn("2 ocorrência(s) em 8 dia(s)", detail)
        self.assertIn("frequência histórica 25.0%", detail)
        self.assertEqual(
            self._score(historical=False, total_days=8, frost_days=0, frequency=0),
            (0, None),
        )

    def test_non_finite_counts_and_frequency_cannot_create_or_inflate_evidence(self):
        for invalid in (math.nan, math.inf, -math.inf):
            with self.subTest(invalid=invalid):
                self.assertEqual(
                    self._score(frost_days=invalid, total_days=8),
                    (0, None),
                )
                self.assertEqual(
                    self._score(
                        total_days=8,
                        frost_days=2,
                        frequency=invalid,
                    )[0],
                    2,
                )
                self.assertEqual(
                    self._score(
                        total_days=invalid,
                        frost_days=invalid,
                        frequency=invalid,
                    ),
                    (0, None),
                )

    def test_invalid_or_inconsistent_counts_do_not_create_a_score(self):
        self.assertEqual(self._score(total_days=8, frost_days=True), (0, None))
        self.assertEqual(self._score(total_days=8, frost_days=1.5), (0, None))
        self.assertEqual(
            self._score(total_days=2, frost_days=3, frequency=1.0),
            (0, None),
        )
        self.assertEqual(
            self._score(total_days=8, frost_days=2, frequency=1.5)[0],
            2,
        )

    def test_invalid_boolean_flag_does_not_increase_confidence(self):
        base = {
            "analysis_date": datetime(2026, 7, 1),
            "temperature": None,
            "humidity": None,
            "wind_speed": None,
            "cloud_cover": None,
            "altitude": None,
        }
        absent = self.rule.evaluate({**base, "historical_frost": None})
        invalid = self.rule.evaluate({**base, "historical_frost": math.nan})
        observed_no_frost = self.rule.evaluate({**base, "historical_frost": False})
        self.assertEqual(invalid["confidence"], absent["confidence"])
        self.assertGreater(observed_no_frost["confidence"], absent["confidence"])


class DashboardFrostHistorySourceTests(unittest.TestCase):
    def _attach(self, records):
        service = DashboardService.__new__(DashboardService)
        service._current_weather_dtos = {}
        service.historical_climate_indicator_service = MagicMock()
        service.historical_climate_indicator_service.calculate.return_value = {}
        service.agroclimate_indicator_service = MagicMock()
        service.agroclimate_indicator_service.calculate.return_value = {
            "temperature": None,
            "temperature_class": "unavailable",
            "temperature_class_label": "Sem dado",
            "precipitation_1h_mm": None,
            "precipitation_24h_mm": None,
        }

        observation_manager = MagicMock()
        observation_manager.select_related.return_value.filter.return_value.order_by.return_value = []
        historical_manager = MagicMock()
        historical_manager.select_related.return_value.filter.return_value.order_by.return_value = records

        with patch.object(dashboard_service_module, "WeatherObservation") as weather_model, patch.object(
            dashboard_service_module, "HistoricalWeatherDaily"
        ) as historical_model, patch.object(
            dashboard_service_module.Municipio.objects, "filter", return_value=[]
        ):
            weather_model.objects = observation_manager
            historical_model.objects = historical_manager
            return service._attach_climate_data([{"id": 1, "nome": "A"}])[0]

    @staticmethod
    def _record(minimum):
        municipality = SimpleNamespace(nome="A")
        return SimpleNamespace(
            station=SimpleNamespace(municipio=municipality),
            temperatura_minima=minimum,
            data=date(2026, 1, 1),
        )

    def test_non_finite_only_history_remains_unavailable(self):
        result = self._attach([self._record(math.nan), self._record(math.inf), self._record(-math.inf)])
        for key in (
            "historical_frost",
            "historical_total_days",
            "historical_frost_days",
            "historical_frost_frequency",
            "historical_frost_episodes",
            "historical_min_temperature",
        ):
            self.assertIsNone(result[key], key)

    def test_invalid_records_do_not_change_valid_frost_evidence(self):
        result = self._attach(
            [self._record(math.nan), self._record(math.inf), self._record(0.0)]
        )
        self.assertTrue(result["historical_frost"])
        self.assertEqual(result["historical_total_days"], 1)
        self.assertEqual(result["historical_frost_days"], 1)
        self.assertEqual(result["historical_frost_frequency"], 1.0)
        self.assertEqual(result["historical_min_temperature"], 0.0)
