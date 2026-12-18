from decimal import Decimal
import re
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from clima.models import HistoricalWeatherDaily, WeatherStation
from clima.services.history_service import HistoryService
from dashboard.services.chart_service import ChartService
from dashboard.services.kpi_service import KPIService
from municipios.models import Municipio


class FrostDataAvailabilityTests(TestCase):
    def test_frost_panel_preserves_zero_and_matches_primary_score(self):
        from django.template.loader import render_to_string

        for score, expected in ((0, "0"), (24, "24"), (None, "--")):
            with self.subTest(score=score):
                html = render_to_string(
                    "dashboard/components/frost_panel.html",
                    {
                        "frost": {
                            "fri": score,
                            "score": score,
                            "severity": "none" if score == 0 else None,
                            "confidence": None,
                        }
                    },
                )
                main_score = re.search(
                    r'<div class="frost-score-value">\s*(.*?)\s*</div>',
                    html,
                    re.DOTALL,
                ).group(1)
                scale_score = re.search(
                    r"FRI\s+(.*?)\s*/100",
                    html,
                    re.DOTALL,
                ).group(1)

                self.assertEqual(main_score, expected)
                self.assertEqual(scale_score, expected)

    def test_kpi_frost_history_ignores_records_without_minimum(self):
        municipio = SimpleNamespace(pk=1)
        records = [
            SimpleNamespace(temperatura_minima=None, data=timezone.localdate()),
            SimpleNamespace(temperatura_minima=Decimal("8.0"), data=timezone.localdate()),
        ]
        queryset = SimpleNamespace(order_by=lambda *_args: records)

        with patch(
            "dashboard.services.kpi_service.HistoricalWeatherDaily.objects.filter",
            return_value=queryset,
        ):
            result = KPIService()._get_historical_frost_context(municipio)

        self.assertFalse(result["historical_frost"])
        self.assertEqual(result["historical_total_days"], 1)
        self.assertEqual(result["historical_frost_days"], 0)
        self.assertEqual(result["historical_frost_frequency"], 0.0)

    def test_kpi_frost_history_without_valid_minimum_is_unavailable(self):
        municipio = SimpleNamespace(pk=1)
        records = [
            SimpleNamespace(temperatura_minima=None, data=timezone.localdate()),
        ]
        queryset = SimpleNamespace(order_by=lambda *_args: records)

        with patch(
            "dashboard.services.kpi_service.HistoricalWeatherDaily.objects.filter",
            return_value=queryset,
        ):
            result = KPIService()._get_historical_frost_context(municipio)

        self.assertIsNone(result["historical_frost"])
        self.assertIsNone(result["historical_total_days"])
        self.assertIsNone(result["historical_frost_days"])
        self.assertIsNone(result["historical_frost_frequency"])
        self.assertIsNone(result["historical_frost_episodes"])

    def test_no_history_keeps_frost_count_unavailable(self):
        today = timezone.localdate()

        result = HistoryService().chart_data(days=1)
        period = ChartService()._format(
            {
                "dias": [today.strftime("%d/%m")],
                "temperatura": [None],
                "precipitacao": [None],
                "umidade": [None],
                "vento": [None],
                "indice_agroclima": [],
                "geadas": result["geadas"],
            }
        )

        self.assertEqual(result["geadas"], None)
        self.assertIsNone(period["resumo"]["geadas"])

    def test_known_nonfrost_minimum_preserves_valid_zero(self):
        municipio = Municipio.objects.create(
            nome="Município Teste de Geada",
            estado="SP",
            latitude=Decimal("-21.90"),
            longitude=Decimal("-46.72"),
            altitude=900,
        )
        station = WeatherStation.objects.create(
            municipio=municipio,
            provider="OPEN_METEO",
        )
        HistoricalWeatherDaily.objects.create(
            station=station,
            data=timezone.localdate(),
            temperatura_media=Decimal("16.0"),
            temperatura_minima=Decimal("8.0"),
            temperatura_maxima=Decimal("22.0"),
            precipitacao=Decimal("0.0"),
        )

        result = HistoryService().chart_data(days=1)

        self.assertEqual(result["geadas"], 0)

    def test_daily_record_without_minimum_does_not_confirm_no_frost(self):
        municipio = Municipio.objects.create(
            nome="Município Teste Mínima Ausente",
            estado="SP",
            latitude=Decimal("-21.90"),
            longitude=Decimal("-46.72"),
            altitude=900,
        )
        station = WeatherStation.objects.create(
            municipio=municipio,
            provider="OPEN_METEO",
        )
        HistoricalWeatherDaily.objects.create(
            station=station,
            data=timezone.localdate(),
            temperatura_media=Decimal("16.0"),
            temperatura_minima=None,
            temperatura_maxima=Decimal("22.0"),
            precipitacao=Decimal("0.0"),
        )

        result = HistoryService().chart_data(days=1)

        self.assertIsNone(result["geadas"])
