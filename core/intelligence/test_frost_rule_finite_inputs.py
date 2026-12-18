import unittest
from datetime import datetime

from core.intelligence.rules.frost_rule import FrostRule


class FrostRuleFiniteInputsTests(unittest.TestCase):
    def setUp(self):
        self.rule = FrostRule()

    def _evaluate(self, **overrides):
        context = {
            "analysis_date": datetime(2026, 7, 1),
            "temperature": 4.0,
            "humidity": 85.0,
            "wind_speed": 3.0,
            "cloud_cover": 10.0,
            "altitude": 900.0,
            "historical_frost": False,
        }
        context.update(overrides)
        return self.rule.evaluate(context)

    def test_non_finite_climate_values_are_unavailable_evidence(self):
        for field in ("temperature", "humidity", "wind_speed", "cloud_cover", "altitude"):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, value=value):
                    actual = self._evaluate(**{field: value})
                    expected = self._evaluate(**{field: None})
                    self.assertEqual(actual["score"], expected["score"])
                    self.assertEqual(actual["confidence"], expected["confidence"])

    def test_negative_infinite_temperature_does_not_create_frost_score(self):
        result = self._evaluate(temperature=float("-inf"))
        without_temperature = self._evaluate(temperature=None)
        self.assertEqual(result["score"], without_temperature["score"])
        self.assertEqual(result["confidence"], without_temperature["confidence"])

    def test_zero_and_finite_extreme_temperature_remain_finite_inputs(self):
        self.assertGreater(self._evaluate(temperature=0)["score"], self._evaluate(temperature=None)["score"])
        self.assertEqual(self._evaluate(temperature=1e100)["confidence"], 1.0)
