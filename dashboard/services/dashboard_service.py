"""
===============================================================================
UNIVERSIDADE VIRTUAL DO ESTADO DE SÃO PAULO - UNIVESP

Curso...........: Bacharelado em Ciência de Dados
Disciplina......: Trabalho de Conclusão de Curso (TCC)
Projeto.........: AgroClima Café
Módulo..........: Dashboard
Arquivo.........: dashboard_service.py

Autor...........: Walter Junio Pontes Teixeira
Polo............: São João da Boa Vista - SP
Ano.............: 2026

Descrição.......:
Serviço responsável por consolidar todos os dados estruturados
da Dashboard Principal.

Responsabilidades:
    • Consolidar KPIs, gráficos, ranking, eventos e mapa.
    • Enriquecer os pontos geográficos com dados meteorológicos.
    • Disponibilizar ocorrências históricas reais de geada.
    • Disponibilizar indicadores históricos estruturados para a
      camada de Inteligência.
    • Não executar regras de Inteligência.

Versão..........: 3.12
===============================================================================
"""

from core.intelligence.hail_threshold_classification_service import HailThresholdClassificationService

from datetime import timedelta
import logging
import math

from clima.models import (
    HistoricalWeatherDaily,
    Provider,
    WeatherObservation,
)
from clima.services.weather_service import WeatherService
from clima.services.hail_meteorological_input_service import HailMeteorologicalInputService
from core.intelligence.hail_project_context_contract import HailProjectContextContract
from clima.services.history_service import HistoryService
from municipios.models import Municipio

from dashboard.services.kpi_service import KPIService
from dashboard.services.chart_service import ChartService
from dashboard.services.ranking_service import RankingService
from dashboard.services.events_service import EventsService
from dashboard.services.map_service import MapService
from dashboard.services.frost_risk_service import FrostRiskService
from dashboard.services.thermal_classification_service import (
    ThermalClassificationService,
)
from dashboard.services.agroclimate_indicator_service import (
    AgroClimateIndicatorService,
)
from dashboard.services.historical_climate_indicator_service import (
    HistoricalClimateIndicatorService,
)
from dashboard.services.hydric_pressure_regional_service import (
    HydricPressureRegionalService,
)
from dashboard.services.hydric_pressure_regional_synthesis_service import (
    HydricPressureRegionalSynthesisService,
)

logger = logging.getLogger(__name__)


class DashboardService:
    """
    Consolida todos os dados estruturados utilizados pela
    Dashboard.

    Não executa regras de negócio inteligentes.

    A camada de Inteligência permanece responsabilidade da
    DashboardFacade.
    """

    def __init__(self):

        self.kpi_service = KPIService()

        self.chart_service = ChartService()

        self.ranking_service = RankingService()

        self.events_service = EventsService()

        self.map_service = MapService()

        # Serviço meteorológico responsável por atualizar a observação
        # atual antes da montagem dos KPIs e dos pontos do mapa.
        self.weather_service = WeatherService()

        # Avaliação oficial e única do FRI por município.
        # O resultado é incorporado ao map_point e passa a ser a
        # fonte autoritativa consumida por mapa, popup, ranking,
        # alerta e insight.
        self.frost_risk_service = FrostRiskService()

        # Serviço responsável pela classificação operacional da temperatura.
        # A classificação é derivada exclusivamente da temperatura observada
        # e materializada no map_point para consumo uniforme pelos componentes.
        # O serviço não acessa banco de dados, API, FRI ou regras de geada.
        self.thermal_classification_service = ThermalClassificationService()

        self.agroclimate_indicator_service = AgroClimateIndicatorService()

        # Histórico canônico utilizado como fonte dos indicadores derivados.
        # O HistoryService fornece a série; o serviço especializado calcula
        # somente os indicadores autorizados da Fase 5.
        self.history_service = HistoryService()
        self.historical_climate_indicator_service = (
            HistoricalClimateIndicatorService()
        )

        # Composição regional dos resultados já produzidos por
        # HYDRIC_PRESSURE_001. Este serviço não recalcula balanço nem regra.
        self.hydric_pressure_regional_service = (
            HydricPressureRegionalService()
        )
        self.hydric_pressure_regional_synthesis_service = (
            HydricPressureRegionalSynthesisService()
        )

        # Mantém os DTOs da atualização meteorológica corrente disponíveis
        # para o enriquecimento do map_point. Isso evita perder campos que
        # já existem no WeatherDTO, mas ainda não possuem persistência própria
        # em WeatherObservation, como UV e dados de nascer/pôr do sol.
        self._current_weather_dtos = {}

    # ==========================================================
    # DASHBOARD
    # ==========================================================

    def get_dashboard(self):
        """
        Consolida os dados estruturados da Dashboard.
        """

        context = {}

        # ======================================================
        # ATUALIZAÇÃO METEOROLÓGICA
        # ======================================================
        # WeatherObservation é atualizada antes dos KPIs e do mapa.
        # Uma falha isolada não interrompe os demais municípios.
        # ======================================================

        weather_refresh = self._refresh_current_weather()
        context["weather_refresh"] = weather_refresh

        # ======================================================
        # CONTEXTO CANÔNICO ÚNICO — KPIs
        # ======================================================
        #
        # O KPIService não realiza nova aquisição meteorológica.
        # Ele recebe exclusivamente o contexto já produzido pelo
        # ciclo corrente de atualização do DashboardService.
        #
        # Assim, KPI, mapa e demais consumidores partem da mesma
        # cadeia de dados, sem segunda consulta ou interpretação.
        # ======================================================

        canonical_context = self._build_canonical_weather_context()

        # ======================================================
        # KPIs
        # ======================================================

        kpis = self.kpi_service.get_kpis(
            canonical_context=canonical_context
        )

        # Compatibilidade com templates legados
        context.update(kpis)

        # Dashboard V3
        context["kpis"] = kpis

        # ======================================================
        # GRÁFICOS
        # ======================================================

        context["chart"] = (
            self.chart_service.get_chart()
        )

        # ======================================================
        # PERÍODOS DO GRÁFICO
        #
        # Disponibiliza separadamente:
        #
        #   Hoje
        #   7 dias
        #   30 dias
        #   Histórico
        #
        # O frontend apenas alterna entre os dados
        # já consolidados pelo ChartService.
        # ======================================================

        context["chart_periods"] = (
            self.chart_service.get_chart_periods(
                current_kpis=kpis
            )
        )

        # ======================================================
        # EVENTOS
        # ======================================================

        context["eventos"] = (
    self.events_service.get_events()
        )

        # ======================================================
        # MAPA
        # ======================================================

        map_points = (
            self.map_service.get_points()
        )

        # ======================================================
        # DADOS CLIMÁTICOS DOS MUNICÍPIOS
        #
        # Somente dados estruturados.
        #
        # Nenhuma regra de inteligência é executada aqui.
        # ======================================================

        map_points = self._attach_climate_data(
            map_points
        )

        # ======================================================
        # AVALIAÇÃO MUNICIPAL ÚNICA DO FRI
        #
        # Cada município é avaliado exatamente uma vez depois
        # que os dados climáticos e históricos já foram anexados.
        # O resultado completo passa a integrar o map_point.
        # Nenhum consumidor posterior deve recalcular o FRI.
        # ======================================================

        map_points = self._attach_frost_intelligence(
            map_points
        )

        # MP-01.12 — contexto global canônico da avaliação de granizo.
        # Reutiliza o resultado municipal já calculado; não reavalia a regra
        # e não mistura potencial meteorológico com evento factual observado.
        threshold_set = HailThresholdClassificationService().get_latest_provisional()
        context["hail_assessments"] = self._compose_hail_assessments(
            map_points,
            threshold_set=threshold_set,
        )

        # MP-01.6 e MP-01.7 apenas compõem resultados já calculados.
        self._attach_hydric_pressure_context(
            context=context,
            map_points=map_points,
            primary_municipio_id=kpis.get("municipio_id"),
        )

        # ======================================================
        # ALERTAS CANÔNICOS DA DASHBOARD — ESCOPO TERRITORIAL
        #
        # Cada map_point mantém a inteligência e os alertas do próprio
        # município em ``municipal_alerts`` e ``alerts``.
        #
        # Para o painel global, os alertas já materializados pela camada
        # de Inteligência são consolidados uma única vez neste ciclo.
        # Esta etapa é somente de transporte/normalização:
        # não recalcula regras, não altera severidade e não transforma
        # score meteorológico em FRI.
        #
        # O ponto principal recebe a coleção territorial somente como
        # contrato de transporte para a DashboardFacade.
        # ======================================================

        primary_municipio_id = kpis.get("municipio_id")
        primary_point = next(
            (
                point
                for point in map_points
                if point.get("id") == primary_municipio_id
            ),
            None,
        )

        if primary_point is None:
            primary_point = next(
                (
                    point
                    for point in map_points
                    if point.get("nome") == kpis.get("municipio_nome")
                ),
                None,
            )

        territorial_alerts = []
        seen_alerts = set()

        for point in map_points:
            municipal_alerts = point.get("alerts", [])
            if not isinstance(municipal_alerts, list):
                municipal_alerts = []

            # Preserva a coleção original produzida pela Intelligence
            # para rastreabilidade municipal.
            point["municipal_alerts"] = list(municipal_alerts)

            # Consolidação somente de resultados já produzidos.
            # Nenhuma regra é executada nesta etapa.
            for alert in municipal_alerts:
                if not isinstance(alert, dict):
                    continue

                identity = (
                    alert.get("municipio_id", point.get("municipio_id")),
                    alert.get("id"),
                    alert.get("engine"),
                    alert.get("title"),
                    alert.get("message"),
                    alert.get("severity"),
                    alert.get("metric"),
                    alert.get("metric_value"),
                    alert.get("score"),
                )

                if identity in seen_alerts:
                    continue

                seen_alerts.add(identity)
                territorial_alerts.append(dict(alert))

            # Cada ponto continua disponibilizando seus próprios alertas
            # para consumidores territoriais, sem substituir a origem.
            point["alerts"] = list(municipal_alerts)
            point["alert"] = (
                municipal_alerts[0]
                if municipal_alerts
                else None
            )

        # A coleção territorial é o contrato global já consolidado.
        # A Facade deve apenas distribuí-la, sem reconstruí-la.
        context["alerts"] = territorial_alerts

        # O ponto principal funciona como portador do contrato global
        # para compatibilidade com consumidores que recebem a inteligência
        # a partir do município principal.
        if primary_point is not None:
            primary_point["alerts"] = list(territorial_alerts)

        context["map_points"] = map_points

        # ======================================================
        # RANKING
        #
        # O Ranking recebe exatamente os mesmos map_points que
        # foram disponibilizados ao mapa. O FRI já está calculado
        # nesses objetos e não pode ser recalculado pelo Ranking.
        # ======================================================

        context["ranking"] = (
            self.ranking_service.get_ranking(
                map_points
            )
        )

        # ======================================================
        # CAMPOS PREENCHIDOS PELA DASHBOARDFACADE
        # ======================================================

        context["insights"] = []

        context["recommendations"] = []

        # ``alerts`` já foi publicado acima como coleção canônica
        # de cardinalidade máxima 1. A Facade deve apenas consumir
        # esse resultado, sem reconstruí-lo a partir de municípios.

        return context

    # ==========================================================
    # DADOS CLIMÁTICOS DO MAPA
    # ==========================================================


    # ==========================================================
    # ATUALIZAÇÃO METEOROLÓGICA PARA A DASHBOARD
    # ==========================================================

    def _refresh_current_weather(self):
        """
        Atualiza o clima atual de todos os municípios antes da
        consolidação dos KPIs e dos pontos consumidos pelo mapa.

        Não calcula FRI nem executa regras de Inteligência.
        Cada município é processado independentemente.
        """

        atualizados = 0
        erros = 0
        resultados = []

        # Cada execução representa um novo ciclo de atualização.
        # Remove DTOs de municípios que eventualmente falhem neste ciclo.
        self._current_weather_dtos = {}

        municipios = (
            Municipio.objects
            .all()
            .order_by("nome")
        )

        for municipio in municipios:

            try:

                dto = self.weather_service.update_current_weather(
                    municipio,
                    Provider.OPEN_METEO,
                )

                # O DTO é a fonte corrente dos campos meteorológicos
                # complementares. O map_point recebe esses valores sem
                # recalcular, inferir ou substituir dados ausentes.
                self._current_weather_dtos[municipio.nome] = dto

                atualizados += 1

                resultados.append(
                    {
                        "municipio": municipio.nome,
                        "status": "ATUALIZADO",
                    }
                )

            except Exception as exc:

                erros += 1

                resultados.append(
                    {
                        "municipio": municipio.nome,
                        "status": "ERRO",
                        "erro": str(exc),
                    }
                )

        return {
            "total": len(resultados),
            "atualizados": atualizados,
            "erros": erros,
            "municipios": resultados,
        }


    def _attach_climate_data(
        self,
        map_points,
    ):
        """
        Adiciona aos pontos geográficos os dados estruturados
        disponíveis para cada município.

        Dados meteorológicos:
            • temperatura;
            • umidade;
            • vento;
            • cobertura de nuvens;
            • chuva ocorrendo agora;
            • precipitação da última hora;
            • precipitação acumulada em 24 horas;
            • horário da observação.

        Contrato canônico:
            • chuva_agora;
            • precipitacao_1h;
            • precipitacao_24h.

        O campo legado ``precipitation`` é preservado no map_point
        para compatibilidade, mas seu valor corresponde à
        precipitação da última hora nesta etapa da migração.

        Dados históricos de geada:
            • ocorrência;
            • quantidade de ocorrências;
            • quantidade total de registros históricos;
            • frequência histórica de geada;
            • quantidade de episódios de geada;
            • última data de ocorrência;
            • temperatura mínima da última ocorrência;
            • menor temperatura registrada em ocorrência de geada.

        Critério objetivo para ocorrência histórica de geada:

            temperatura_minima <= 0 °C

        Este método NÃO:
            • calcula FRI;
            • classifica risco;
            • calcula confiança;
            • gera alertas;
            • gera recomendações;
            • executa regras de Inteligência.

        Os indicadores históricos adicionados aqui constituem
        Os indicadores históricos adicionados aqui constituem
        evidência estruturada para a etapa posterior da FrostRule.
        O cálculo é delegado ao HistoricalClimateIndicatorService.
        """

        if not map_points:

            return []

        municipality_names = [
            point.get("nome")
            for point in map_points
            if point.get("nome")
        ]

        if not municipality_names:

            return map_points

        # ======================================================
        # ÚLTIMA OBSERVAÇÃO METEOROLÓGICA
        # ======================================================

        observations = (
            WeatherObservation.objects
            .select_related(
                "station",
                "station__municipio",
            )
            .filter(
                station__municipio__nome__in=(
                    municipality_names
                )
            )
            .order_by(
                "station__municipio__nome",
                "-observation_time",
            )
        )

        latest_by_municipality = {}

        for observation in observations:

            municipality = (
                observation.station
                .municipio
                .nome
            )

            if municipality in (
                latest_by_municipality
            ):

                continue

            latest_by_municipality[
                municipality
            ] = observation

        # ======================================================
        # HISTÓRICO REAL DE GEADAS
        #
        # Fonte:
        # HistoricalWeatherDaily
        #
        # Somente registros persistidos são considerados.
        # Não utiliza previsão.
        # ======================================================

        historical_records = (
            HistoricalWeatherDaily.objects
            .select_related(
                "station",
                "station__municipio",
            )
            .filter(
                station__municipio__nome__in=(
                    municipality_names
                ),
                temperatura_minima__isnull=False,
            )
            .order_by(
                "station__municipio__nome",
                "data",
            )
        )

        historical_by_municipality = {}

        for record in historical_records:

            municipality = (
                record.station
                .municipio
                .nome
            )

            summary = historical_by_municipality.setdefault(
                municipality,
                {
                    "total_records": 0,
                    "frost_records": 0,
                    "frost_dates": [],
                    "last_date": None,
                    "last_minimum": None,
                    "minimum_temperature": None,
                },
            )

            minimum = self._to_float(
                record.temperatura_minima
            )

            if minimum is None or not math.isfinite(minimum):
                continue

            summary["total_records"] += 1

            if (
                summary["minimum_temperature"] is None
                or minimum < summary["minimum_temperature"]
            ):
                summary["minimum_temperature"] = minimum

            # Critério real de geada.
            if minimum <= 0:

                summary["frost_records"] += 1

                if record.data:
                    summary["frost_dates"].append(
                        record.data
                    )

                # O queryset está em ordem crescente; portanto,
                # o último registro de geada é o mais recente.
                summary["last_date"] = (
                    record.data.isoformat()
                    if record.data
                    else None
                )

                summary["last_minimum"] = minimum

        # ======================================================
        # ENRIQUECIMENTO DOS PONTOS
        # ======================================================

        # ======================================================
        # INDICADORES HISTÓRICOS — FASE 5
        # ======================================================
        # A série diária é obtida pelo HistoryService. O cálculo da
        # amplitude térmica permanece exclusivamente no serviço
        # especializado HistoricalClimateIndicatorService.
        #
        # O resultado é estruturado por município e será anexado ao
        # map_point sem alterar a avaliação oficial do FRI.
        # ======================================================

        historical_indicators_by_municipality = {}

        municipios = (
            Municipio.objects
            .filter(
                nome__in=municipality_names
            )
        )

        municipality_objects = {
            municipio.nome: municipio
            for municipio in municipios
        }

        for municipality in municipality_names:
            municipio = municipality_objects.get(
                municipality
            )

            if municipio is None:
                historical_indicator_service = getattr(
                    self,
                    "historical_climate_indicator_service",
                    None,
                )

                if historical_indicator_service is None:
                    historical_indicator_service = (
                        HistoricalClimateIndicatorService()
                    )
                    self.historical_climate_indicator_service = (
                        historical_indicator_service
                    )

                historical_indicators_by_municipality[
                    municipality
                ] = historical_indicator_service.calculate(
                    {}
                )
                continue

            try:
                historical_data = self.history_service.chart_data(
                    municipio=municipio,
                    days=None,
                )
            except Exception:
                historical_data = {}

            # Compatibilidade defensiva com testes e instanciações controladas
            # que utilizam __new__ e, portanto, não executam __init__.
            # Em produção, o atributo é sempre criado no __init__.
            historical_indicator_service = getattr(
                self,
                "historical_climate_indicator_service",
                None,
            )

            if historical_indicator_service is None:
                historical_indicator_service = (
                    HistoricalClimateIndicatorService()
                )
                self.historical_climate_indicator_service = (
                    historical_indicator_service
                )

            historical_indicators_by_municipality[
                municipality
            ] = historical_indicator_service.calculate(
                historical_data,
                municipality_key=municipio.pk,
            )


        enriched_points = []

        for point in map_points:

            enriched = dict(point)

            municipality = point.get(
                "nome"
            )

            observation = (
                latest_by_municipality.get(
                    municipality
                )
            )

            # ==================================================
            # PADRÃO SEM DADO
            # ==================================================

            enriched["temperature"] = None

            # Classificação térmica canônica.
            # O valor permanece ``unavailable`` até que uma temperatura
            # válida seja efetivamente disponibilizada pela observação.
            enriched["temperature_class"] = (
                ThermalClassificationService.CLASS_UNAVAILABLE
            )
            enriched["temperature_class_label"] = (
                ThermalClassificationService.LABELS[
                    ThermalClassificationService.CLASS_UNAVAILABLE
                ]
            )

            enriched["humidity"] = None

            enriched["wind_speed"] = None

            enriched["cloud_cover"] = None

            # ==================================================
            # CONTRATO METEOROL?GICO CAN?NICO ? FASE 1
            # ==================================================

            # Chuva ocorrendo agora.
            enriched["rain_now"] = None
            enriched["chuva_agora"] = None

            # Precipitação da última hora.
            enriched["precipitation_1h_mm"] = None
            enriched["precipitacao_1h"] = None

            # Precipitação acumulada em 24 horas.
            enriched["precipitation_24h_mm"] = None
            enriched["precipitacao_24h"] = None

            # ETo diária corrente recebida diretamente do WeatherDTO.
            # Ausência permanece None; não há cálculo ou estimativa aqui.
            enriched["eto_mm_day"] = None

            # Campo legado: mantido por compatibilidade.
            enriched["precipitation"] = None

            enriched["observation_time"] = None

            # Indicadores históricos derivados. A ausência permanece
            # explicitamente representada pelo contrato do serviço.
            enriched["historical_indicators"] = (
                historical_indicators_by_municipality.get(
                    municipality,
                    {},
                )
            )


            # ==================================================
            # DADOS DA OBSERVAÇÃO
            # ==================================================

            if observation:

                enriched["temperature"] = (
                    self._to_float(
                        observation.temperatura
                    )
                )

                enriched["humidity"] = (
                    self._to_float(
                        observation.umidade
                    )
                )

                enriched["wind_speed"] = (
                    self._to_float(
                        observation.velocidade_vento
                    )
                )

                enriched["cloud_cover"] = (
                    self._to_float(
                        observation.cobertura_nuvens
                    )
                )

                # --------------------------------------------------
                # CONTRATO METEOROL?GICO CAN?NICO
                # --------------------------------------------------

                rain_now = getattr(
                    observation,
                    "chuva_agora",
                    None,
                )

                precipitation_1h = self._to_float(
                    getattr(
                        observation,
                        "precipitacao_1h",
                        None,
                    )
                )

                precipitation_24h = self._to_float(
                    getattr(
                        observation,
                        "precipitacao_24h",
                        None,
                    )
                )

                # Variáveis canônicas.
                enriched["rain_now"] = rain_now
                enriched["chuva_agora"] = rain_now

                enriched["precipitation_1h_mm"] = precipitation_1h
                enriched["precipitacao_1h"] = precipitation_1h

                enriched["precipitation_24h_mm"] = precipitation_24h
                enriched["precipitacao_24h"] = precipitation_24h

                # Compatibilidade com consumidores legados.
                # O campo genérico passa a representar explicitamente
                # a precipitação da última hora.
                enriched["precipitation"] = precipitation_1h

                # Condição meteorológica canônica, quando disponível.
                enriched["weather_condition"] = getattr(
                    observation,
                    "condicao_tempo",
                    None,
                )

                if observation.observation_time:

                    enriched[
                        "observation_time"
                    ] = (
                        observation
                        .observation_time
                        .isoformat()
                    )

            # ==================================================
            # DADOS COMPLEMENTARES DO WEATHERDTO
            # ==================================================
            # Estes campos podem estar disponíveis na coleta atual mesmo
            # quando ainda não existem como colunas em WeatherObservation.
            # O serviço apenas transporta o valor recebido do Provider.

            current_dto = self._current_weather_dtos.get(municipality)

            if current_dto is not None:

                enriched["pressure"] = self._to_float(
                    getattr(current_dto, "pressure", None)
                )

                enriched["wind_direction"] = self._to_float(
                    getattr(current_dto, "wind_direction", None)
                )

                enriched["apparent_temperature"] = self._to_float(
                    getattr(current_dto, "apparent_temperature", None)
                )

                enriched["dew_point"] = self._to_float(
                    getattr(current_dto, "dew_point", None)
                )

                enriched["solar_radiation"] = self._to_float(
                    getattr(current_dto, "solar_radiation", None)
                )

                enriched["uv_index"] = self._to_float(
                    getattr(current_dto, "uv_index", None)
                )

                enriched["uv_index_max"] = self._to_float(
                    getattr(current_dto, "uv_index_max", None)
                )

                enriched["visibility"] = self._to_float(
                    getattr(current_dto, "visibility", None)
                )

                enriched["weather_condition"] = getattr(
                    current_dto,
                    "weather_condition",
                    None,
                ) or enriched["weather_condition"]

                enriched["sunrise"] = self._serialize_datetime(
                    getattr(current_dto, "sunrise", None)
                )

                enriched["sunset"] = self._serialize_datetime(
                    getattr(current_dto, "sunset", None)
                )

                enriched["daylight_duration_seconds"] = self._to_float(
                    getattr(current_dto, "daylight_duration_seconds", None)
                )

                enriched["observed_at"] = self._serialize_datetime(
                    getattr(current_dto, "observed_at", None)
                )

                enriched["retrieved_at"] = self._serialize_datetime(
                    getattr(current_dto, "retrieved_at", None)
                )

                enriched["quality_status"] = getattr(
                    current_dto,
                    "quality_status",
                    None,
                )

                enriched["confidence"] = self._to_float(
                    getattr(current_dto, "confidence", None)
                )

                enriched["source"] = getattr(
                    current_dto,
                    "source",
                    None,
                )

                enriched["source_type"] = getattr(
                    current_dto,
                    "source_type",
                    None,
                )

                # ETo diária corrente: transporte direto do WeatherDTO.
                enriched["eto_mm_day"] = self._to_float(
                    getattr(current_dto, "eto_mm_day", None)
                )

            # ==================================================
            # INDICADORES AGROCLIMÁTICOS — FASE 2
            # ==================================================
            agroclimate_indicators = (
                self.agroclimate_indicator_service.calculate(
                    enriched
                )
            )

            enriched["temperature"] = agroclimate_indicators["temperature"]
            enriched["temperature_class"] = agroclimate_indicators["temperature_class"]
            enriched["temperature_class_label"] = agroclimate_indicators["temperature_class_label"]
            enriched["precipitation_1h_mm"] = agroclimate_indicators.get(
                "precipitation_1h_mm",
                enriched["precipitation_1h_mm"],
            )
            enriched["precipitation_24h_mm"] = agroclimate_indicators.get(
                "precipitation_24h_mm",
                enriched["precipitation_24h_mm"],
            )

            # Contrato canônico da classificação pluviométrica 24h.
            # A classificação é produzida pelo AgroClimateIndicatorService;
            # este serviço apenas materializa o resultado no map_point.
            # O serviço especializado é a autoridade desses campos.
            # ``get`` mantém compatibilidade com testes/adapters que retornam
            # apenas o subconjunto de indicadores disponível no contrato.
            # Ausência permanece None e nunca é convertida em valor sintético.
            enriched["precipitation_24h_class"] = (
                agroclimate_indicators.get("precipitation_24h_class")
            )
            enriched["precipitation_24h_class_label"] = (
                agroclimate_indicators.get(
                    "precipitation_24h_class_label"
                )
            )

            enriched["precipitacao_1h"] = agroclimate_indicators["precipitation_1h_mm"]
            enriched["precipitacao_24h"] = agroclimate_indicators["precipitation_24h_mm"]
            enriched["precipitation"] = agroclimate_indicators["precipitation_1h_mm"]

            # ==================================================
            # HISTÓRICO REAL DE GEADA
            # ==================================================

            historical = (
                historical_by_municipality.get(
                    municipality
                )
            )

            if historical is None or historical["total_records"] == 0:

                enriched["frost"] = None
                enriched["frost_occurrences"] = None
                enriched["frost_last_date"] = None
                enriched["frost_temperature_minimum"] = None
                enriched["historical_frost"] = None

                # Sem mínimas válidas, o estado histórico é desconhecido;
                # zeros afirmariam ausência observada de geada.
                enriched["historical_total_days"] = None
                enriched["historical_frost_days"] = None
                enriched["historical_frost_frequency"] = None
                enriched["historical_frost_episodes"] = None
                enriched["historical_min_temperature"] = None

            else:

                frost_dates = historical["frost_dates"]
                total_days = historical["total_records"]
                frost_days = historical["frost_records"]

                enriched["frost"] = (
                    frost_days > 0
                )

                enriched["frost_occurrences"] = frost_days
                enriched["frost_last_date"] = historical["last_date"]
                enriched["frost_temperature_minimum"] = historical["last_minimum"]
                enriched["historical_frost"] = (
                    frost_days > 0
                )

                enriched["historical_total_days"] = total_days
                enriched["historical_frost_days"] = frost_days
                enriched["historical_frost_frequency"] = (
                    frost_days / total_days
                    if total_days > 0
                    else 0.0
                )
                enriched["historical_frost_episodes"] = (
                    self._count_frost_episodes(
                        frost_dates
                    )
                )
                enriched["historical_min_temperature"] = (
                    historical["minimum_temperature"]
                )

            enriched_points.append(
                enriched
            )

        # ==========================================================
        # CONTRATO TÉRMICO MATERIALIZADO
        # ==========================================================
        # Cada ponto devolvido por este método possui sempre: temperature,
        # temperature_class e temperature_class_label. Quando a temperatura
        # não está disponível, a classificação permanece explicitamente como
        # ``unavailable`` / ``Sem dado``. Assim, ausência de dado nunca é
        # convertida em uma faixa térmica válida por conveniência visual.

        return enriched_points

    # ==========================================================
    # AVALIAÇÃO MUNICIPAL ÚNICA DO FRI
    # ==========================================================

    def _attach_frost_intelligence(
        self,
        map_points,
    ):
        """
        Executa exatamente uma avaliação de Inteligência por município.

        NÚCLEO DA CORREÇÃO — ALERTAS:

        - Cada município recebe um contexto próprio e isolado.
        - O resultado de Intelligence pertence exclusivamente ao município
          avaliado e permanece dentro do respectivo map_point.
        - O DashboardService não recalcula alertas nem cruza contextos
          municipais.
        - Os alertas permanecem municipais durante a avaliação.
        - A consolidação territorial posterior é apenas de transporte.
        - FRI somente é obtido do resultado ``frost``.
        - O score de uma regra meteorológica não é apresentado como FRI.
        """

        if not map_points:
            return []

        # MP-01.12: uma chamada à interface pública do serviço coleta cada
        # município em uma solicitação Open-Meteo individual, fora do loop de
        # inteligência. Falha individual não interrompe o dashboard.
        hail_inputs_by_id = {}
        try:
            hail_inputs_by_id = HailMeteorologicalInputService().fetch_for_points(
                map_points
            )
        except Exception:
            logger.exception(
                "Falha ao adquirir variáveis meteorológicas MP-01.12 para granizo."
            )
            hail_inputs_by_id = {}

        evaluated_points = []

        for point in map_points:
            evaluated = dict(point)
            historical_indicators = (
                point.get("historical_indicators") or {}
            )

            # HailMeteorologicalInputService indexa a saída pelo id
            # original de cada map_point. Esse é o identificador primário
            # do contrato de MapService; municipio_id é apenas alias de
            # compatibilidade e não deve sombrear a chave canônica.
            point_id = point.get("id")
            municipio_id = point.get("municipio_id")
            hail_input = hail_inputs_by_id.get(point_id)
            if hail_input is None and municipio_id != point_id:
                hail_input = hail_inputs_by_id.get(municipio_id)

            # Recuperação isolada de série parcial. Ausência e falha são
            # representadas como dados ausentes após os retries do serviço;
            # a regra de granizo continua executada uma única vez pelo motor.
            required_hail_variables = (
                "cape",
                "wind_speed_925hPa",
                "wind_direction_925hPa",
                "wind_speed_500hPa",
                "wind_direction_500hPa",
            )
            hail_series = (
                hail_input.get("series")
                if isinstance(hail_input, dict)
                else None
            )
            hail_input_incomplete = (
                not isinstance(hail_series, dict)
                or not hail_series
                or any(
                    hail_series.get(variable) is None
                    for variable in required_hail_variables
                )
            )

            # A ausência indica que a aquisição individual já falhou ou que
            # não havia coordenadas utilizáveis. O serviço já aplicou seu
            # retry HTTP; repetir aqui multiplicaria as tentativas. Reconsulta
            # somente séries parciais efetivamente recebidas, que não entram
            # no cache e podem ser recuperadas nesta chamada isolada.
            has_partial_hail_input = (
                isinstance(hail_input, dict)
                and isinstance(hail_series, dict)
                and bool(hail_series)
                and hail_input_incomplete
            )
            if has_partial_hail_input:
                try:
                    individual_inputs = HailMeteorologicalInputService().fetch_for_points(
                        [point]
                    )
                    individual_input = individual_inputs.get(point_id)
                    if individual_input is None and municipio_id != point_id:
                        individual_input = individual_inputs.get(municipio_id)
                    if isinstance(individual_input, dict) and individual_input.get("series"):
                        hail_input = individual_input
                except Exception:
                    logger.exception(
                        "Falha na recuperação meteorológica individual de granizo "
                        "para município id=%s nome=%s.",
                        point_id,
                        point.get("nome") or point.get("municipio_nome"),
                    )

            if not isinstance(hail_input, dict):
                hail_input = {}

            context = {
                # MP-01.12 — variáveis meteorológicas reais da coordenada municipal.
                # A proveniência e o instante válido acompanham os valores.
                "series": hail_input.get("series") or {},
                "provenance": hail_input.get("provenance") or {},
                "valid_from": hail_input.get("valid_from"),
                "valid_to": hail_input.get("valid_to"),

                # MapService publica o PK do município como ``id``. O alias
                # ``municipio_id`` continua aceito para pontos já adaptados.
                "municipio_id": (
                    point.get("municipio_id") or point.get("id")
                ),
                "municipio_nome": (
                    point.get("municipio_nome")
                    or point.get("nome")
                ),
                "temperature": point.get("temperature"),
                "humidity": point.get("humidity"),
                "wind_speed": point.get("wind_speed"),
                "cloud_cover": point.get("cloud_cover"),
                "precipitation_24h_mm": point.get(
                    "precipitation_24h_mm"
                ),
                "altitude": point.get("altitude"),
                "historical_frost": point.get("historical_frost"),
                "historical_total_days": point.get(
                    "historical_total_days"
                ),
                "historical_frost_days": point.get(
                    "historical_frost_days"
                ),
                "historical_frost_frequency": point.get(
                    "historical_frost_frequency"
                ),
                "historical_frost_episodes": point.get(
                    "historical_frost_episodes"
                ),
                "historical_min_temperature": point.get(
                    "historical_min_temperature"
                ),
                "analysis_date": (
                    point.get("analysis_date")
                    or historical_indicators.get("analysis_date")
                ),

                # ==================================================
                # BALAN?O H?DRICO CAN?NICO ? MP-01.6
                #
                # Estes campos são somente transportados do resultado
                # já calculado por HistoricalClimateIndicatorService.
                # HydricPressureRule continua sendo a autoridade para
                # produzir hydric_state.
                # ==================================================
                "hydric_balance_method": (
                    historical_indicators.get(
                        "hydric_balance_method"
                    )
                ),
                "hydric_balance_scope": (
                    historical_indicators.get(
                        "hydric_balance_scope"
                    )
                ),
                "hydric_balance_status": (
                    historical_indicators.get(
                        "hydric_balance_status"
                    )
                ),
                "cad_mm": (
                    historical_indicators.get("cad_mm")
                ),
                "arm_final_mm": (
                    historical_indicators.get(
                        "arm_final_mm"
                    )
                ),
                "arm_final_percentual": (
                    historical_indicators.get(
                        "arm_final_percentual"
                    )
                ),
                "deficit_hidrico_acumulado": (
                    historical_indicators.get(
                        "deficit_hidrico_acumulado"
                    )
                ),
                "excedente_hidrico_acumulado": (
                    historical_indicators.get(
                        "excedente_hidrico_acumulado"
                    )
                ),
                "deficit_hidrico_mm": (
                    historical_indicators.get(
                        "deficit_hidrico_mm"
                    )
                ),
                "excedente_hidrico_mm": (
                    historical_indicators.get(
                        "excedente_hidrico_mm"
                    )
                ),
            }

            # --------------------------------------------------
            # RESULTADO INTEGRAL DA AVALIAÇÃO MUNICIPAL
            # --------------------------------------------------
            # O retorno vinculado à chamada contém o FRI e o resultado
            # integral do IntelligenceEngine desta avaliação municipal.
            #
            # Isso evita:
            #   - segunda execução do IntelligenceEngine;
            #   - divergência entre FRI e demais resultados;
            #   - leitura posterior de estado mutável compartilhado.
            intelligence = {}

            try:
                evaluate_with_result = getattr(
                    type(self.frost_risk_service),
                    "evaluate_frost_with_result",
                    None,
                )
                if callable(evaluate_with_result):
                    intelligence = self.frost_risk_service.evaluate_frost_with_result(
                        context
                    )
                else:
                    # Compatibilidade com adapters legados que só expõem
                    # evaluate_frost(): preserva o FRI sem consultar estado
                    # compartilhado ou executar o motor uma segunda vez.
                    frost = self.frost_risk_service.evaluate_frost(context)
                    intelligence = {"frost": frost}
            except Exception:
                intelligence = {}

            if not isinstance(intelligence, dict):
                intelligence = {}

            frost = intelligence.get("frost", {})
            if not isinstance(frost, dict):
                frost = {}

            rule_results = intelligence.get("rule_results", [])
            if not isinstance(rule_results, list):
                rule_results = []

            # Contrato de granizo: comparar todos os resultados da mesma
            # execução e escolher o payload com maior completude estrutural.
            # derived + drivers não bastam se complementary_values se perdeu.
            # Nenhuma regra é reexecutada e nenhum indicador é recalculado aqui.
            hail = intelligence.get("hail", {})
            if not isinstance(hail, dict):
                hail = {}

            hail_candidates = [
                result for result in rule_results
                if isinstance(result, dict)
                and (
                    result.get("rule_id") == "HAIL_POTENTIAL_001"
                    or result.get("id") == "HAIL_POTENTIAL_001"
                )
            ]

            def _hail_completeness(result):
                if not isinstance(result, dict):
                    return (0, 0, 0, 0, 0, 0)
                derived = result.get("derived")
                drivers = result.get("drivers")
                complementary = result.get("complementary_values")
                if not isinstance(complementary, dict):
                    complementary = (
                        (result.get("municipal_result") or {}).get(
                            "complementary_values"
                        )
                        if isinstance(result.get("municipal_result"), dict)
                        else {}
                    )
                provenance = result.get("provenance")
                data_quality = result.get("data_quality")
                return (
                    int(isinstance(derived, dict) and bool(derived)),
                    int(isinstance(drivers, (list, tuple)) and bool(drivers)),
                    int(isinstance(complementary, dict) and bool(complementary)),
                    int(result.get("assessment_status") == "ASSESSED"),
                    int(isinstance(provenance, dict) and bool(provenance)),
                    int(isinstance(data_quality, dict) and bool(data_quality)),
                )

            if hail_candidates:
                best_candidate = max(
                    [hail, *hail_candidates],
                    key=_hail_completeness,
                )
                if _hail_completeness(best_candidate) > _hail_completeness(hail):
                    hail = best_candidate

            if not isinstance(hail, dict):
                hail = {}
            insights = intelligence.get("insights", [])
            recommendations = intelligence.get("recommendations", [])
            alerts = intelligence.get("alerts", [])
            explainability = intelligence.get("explainability", {})

            if not isinstance(rule_results, list):
                rule_results = []
            if not isinstance(insights, list):
                insights = []
            if not isinstance(recommendations, list):
                recommendations = []
            if not isinstance(alerts, list):
                alerts = []
            if not isinstance(explainability, dict):
                explainability = {}

            # Normalização transversal: deduplicação somente dentro da
            # avaliação do município corrente. Municípios distintos nunca
            # são comparados ou fundidos.
            alerts = self._normalize_municipal_alerts(
                alerts,
                municipio_id=(
                    point.get("municipio_id") or point.get("id")
                ),
                municipio_nome=(
                    point.get("municipio_nome")
                    or point.get("nome")
                ),
            )

            # FRI canônico: somente o resultado da FrostRule.
            evaluated["fri"] = frost.get("fri")
            if evaluated["fri"] is None:
                evaluated["fri"] = frost.get("score")

            evaluated["severity"] = frost.get("severity")
            evaluated["confidence"] = frost.get("confidence")

            evaluated["frost_factors"] = frost.get(
                "frost_factors"
            )
            if evaluated["frost_factors"] is None:
                evaluated["frost_factors"] = frost.get("factors")

            # Inteligência exclusivamente deste município.
            evaluated["rule_results"] = rule_results
            evaluated["insights"] = insights
            evaluated["recommendations"] = recommendations
            evaluated["alerts"] = alerts
            evaluated["explainability"] = explainability

            # Compatibilidade com a DashboardFacade.
            evaluated["insight"] = (
                insights[0] if insights else None
            )
            evaluated["recommendation"] = (
                recommendations[0]
                if recommendations
                else None
            )
            evaluated["alert"] = (
                alerts[0] if alerts else None
            )

            # Rastreabilidade da mesma avaliação.
            evaluated["frost_evaluation"] = frost

            # MP-01.11 / MP-01.12 — transporte do resultado experimental
            # produzido na mesma execução do IntelligenceEngine. A ausência
            # de variáveis obrigatórias permanece explícita no resultado da
            # HailPotentialRule; não é convertida em potencial baixo/zero.
            evaluated["hail_potential_evaluation"] = hail
            evaluated["hail_meteorological_input"] = {
                "series": dict(hail_input.get("series") or {}),
                "valid_from": hail_input.get("valid_from"),
                "valid_to": hail_input.get("valid_to"),
                "provenance": dict(hail_input.get("provenance") or {}),
            }
            evaluated["intelligence_evaluation"] = {
                "frost": frost,
                "hail": hail,
                "rule_results": rule_results,
                "insights": insights,
                "recommendations": recommendations,
                "alerts": alerts,
                "explainability": explainability,
            }

            evaluated_points.append(evaluated)

        # Não criar, concatenar ou deduplicar alertas globais aqui.
        return evaluated_points

    @staticmethod
    def _compose_hail_assessments(map_points, threshold_set=None):
        """
        Publica o contrato global a partir das avaliações municipais já
        produzidas pela execução única de Inteligência.
        """
        assessments = []
        classification_service = HailThresholdClassificationService()

        for point in map_points or []:
            if not isinstance(point, dict):
                continue

            intelligence = point.get("intelligence_evaluation")
            if not isinstance(intelligence, dict):
                intelligence = {}

            hail = intelligence.get("hail")
            fallback_candidates = [
                point.get("hail_potential_evaluation"),
            ]
            rule_results = point.get("rule_results", [])
            if isinstance(rule_results, list):
                fallback_candidates.extend(
                    result for result in rule_results
                    if isinstance(result, dict)
                    and (
                        result.get("rule_id") == "HAIL_POTENTIAL_001"
                        or result.get("id") == "HAIL_POTENTIAL_001"
                    )
                )

            # Não aceitar um dicionário vazio/incompleto como autoridade
            # quando a mesma avaliação já contém o resultado canônico completo.
            candidates = [
                candidate
                for candidate in [hail, *fallback_candidates]
                if isinstance(candidate, dict)
                and any(
                    key in candidate
                    for key in (
                        "assessment_status",
                        "rule_id",
                        "id",
                        "derived",
                        "drivers",
                    )
                )
            ]
            if not candidates:
                continue

            def _project_hail_completeness(candidate):
                derived = candidate.get("derived")
                drivers = candidate.get("drivers")
                complementary = candidate.get("complementary_values")
                if not isinstance(complementary, dict):
                    municipal_result = candidate.get("municipal_result")
                    complementary = (
                        municipal_result.get("complementary_values", {})
                        if isinstance(municipal_result, dict)
                        else {}
                    )
                provenance = candidate.get("provenance")
                data_quality = candidate.get("data_quality")
                return (
                    int(isinstance(derived, dict) and bool(derived)),
                    int(isinstance(drivers, (list, tuple)) and bool(drivers)),
                    int(isinstance(complementary, dict) and bool(complementary)),
                    int(candidate.get("assessment_status") == "ASSESSED"),
                    int(isinstance(provenance, dict) and bool(provenance)),
                    int(isinstance(data_quality, dict) and bool(data_quality)),
                )

            hail = max(candidates, key=_project_hail_completeness)

            assessment = (
                HailProjectContextContract.from_municipal_result(
                                    hail=hail,
                                    municipio_id=point.get("id", point.get("municipio_id")),
                                    municipio_nome=point.get("nome", point.get("municipio_nome")),
                                ).as_dict()
            )
            assessment["experimental_threshold_classification"] = (
                classification_service.evaluate(
                    hail,
                    threshold_set=threshold_set,
                )
            )
            assessments.append(assessment)

        return assessments

    def _compose_hydric_pressure_regional(self, map_points):
        """
        Reúne exclusivamente os resultados municipais já produzidos por
        HYDRIC_PRESSURE_001 na mesma avaliação de Inteligência.

        Não recalcula balanço, não executa HydricPressureRule novamente e
        não cria um novo estado hídrico regional.
        """
        results = []

        for point in map_points or []:
            rule_results = point.get("rule_results", [])
            if not isinstance(rule_results, list):
                continue

            for result in rule_results:
                if not isinstance(result, dict):
                    continue

                if result.get("rule_id") != "HYDRIC_PRESSURE_001":
                    continue

                results.append(dict(result))

        service = getattr(
            self,
            "hydric_pressure_regional_service",
            None,
        )
        if service is None:
            service = HydricPressureRegionalService()
            self.hydric_pressure_regional_service = service

        return service.compose(results)

    def _attach_hydric_pressure_context(
        self,
        context,
        map_points,
        primary_municipio_id=None,
    ):
        """Transporta a coleção MP-01.6 e sua síntese MP-01.7."""
        regional_context = self._compose_hydric_pressure_regional(
            map_points
        )

        synthesis_service = getattr(
            self,
            "hydric_pressure_regional_synthesis_service",
            None,
        )
        if synthesis_service is None:
            synthesis_service = HydricPressureRegionalSynthesisService()
            self.hydric_pressure_regional_synthesis_service = (
                synthesis_service
            )

        synthesis = synthesis_service.synthesize(regional_context)

        context["hydric_pressure_regional"] = regional_context
        context["hydric_pressure_regional_synthesis"] = synthesis

        # A explicabilidade recebe a síntese pronta pela API do mesmo
        # IntelligenceEngine. Esta chamada não avalia regras nem altera FRI.
        context["hydric_pressure_regional_explainability"] = (
            self.frost_risk_service.intelligence.explain_regional_evidence(
                context
            )
        )

        primary_point = next(
            (
                point
                for point in map_points or []
                if point.get("id", point.get("municipio_id"))
                == primary_municipio_id
            ),
            None,
        )
        if primary_point is not None:
            primary_point["hydric_pressure_regional"] = regional_context
            primary_point["hydric_pressure_regional_synthesis"] = synthesis

        return context


    @staticmethod
    def _normalize_municipal_alerts(
        alerts,
        municipio_id=None,
        municipio_nome=None,
    ):
        """
        Normaliza os alertas de uma única avaliação municipal.

        A deduplicação é intra-municipal. Alertas de municípios distintos
        permanecem independentes e nunca são fundidos aqui.
        """

        if not isinstance(alerts, list):
            return []

        normalized = []
        seen = set()

        for alert in alerts:
            if not isinstance(alert, dict):
                continue

            item = dict(alert)

            # Proveniência territorial explícita.
            item["municipio_id"] = municipio_id
            item["municipio_nome"] = municipio_nome

            identity = (
                item.get("id"),
                item.get("engine"),
                item.get("title"),
                item.get("message"),
                item.get("severity"),
                item.get("score"),
            )

            if identity in seen:
                continue

            seen.add(identity)
            normalized.append(item)

        return normalized


    # EPISÓDIOS HISTÓRICOS DE GEADA
    # ==========================================================

    @staticmethod
    def _count_frost_episodes(
        frost_dates,
    ):
        """
        Conta episódios distintos de geada.

        Dias consecutivos pertencem ao mesmo episódio.
        Dias separados por pelo menos um dia sem geada
        iniciam novo episódio.

        Não calcula risco. Apenas estrutura a evidência
        histórica para a camada de Inteligência.
        """

        if not frost_dates:
            return 0

        ordered_dates = sorted(
            set(frost_dates)
        )

        episodes = 1
        previous_date = ordered_dates[0]

        for current_date in ordered_dates[1:]:

            if current_date != previous_date + timedelta(days=1):
                episodes += 1

            previous_date = current_date

        return episodes

    # ==========================================================
    # SERIALIZAÇÃO DE DATAS
    # ==========================================================

    @staticmethod
    def _serialize_datetime(value):
        """
        Converte datas recebidas pelo WeatherDTO para representação
        serializável no map_point, preservando None quando ausentes.
        """

        if value is None:
            return None

        if hasattr(value, "isoformat"):
            return value.isoformat()

        return str(value)

    # ==========================================================
    # CONVERSÃO NUMÉRICA
    # ==========================================================

    # ==========================================================
    # CONTEXTO METEOROLÓGICO CANÔNICO
    # ==========================================================

    def _build_canonical_weather_context(self):
        """
        Constrói o contexto meteorológico regional único do ciclo atual.

        Fonte exclusiva:
            self._current_weather_dtos

        O método não realiza nova aquisição e não consulta Provider.
        Os DTOs foram produzidos previamente por
        ``_refresh_current_weather()``.

        Contrato semântico:
            - ``temperature`` representa a média regional das temperaturas
              disponíveis quando todos os municípios monitorados possuem
              observação válida;
            - ``precipitation_1h_mm`` representa a média regional da chuva
              da última hora quando todos os municípios possuem valor válido;
            - ``precipitation_24h_mm`` representa a média regional do
              acumulado de 24 horas quando todos os municípios possuem
              valor válido;
            - ``eto_mm_day`` representa a média regional da ETo diária
              corrente quando todos os municípios possuem valor válido;
            - ``rain_now`` representa ocorrência de chuva no território
              quando todos os estados municipais são conhecidos;
            - ``municipio`` permanece como compatibilidade e identifica o
              município principal do ciclo. Ele não define os valores
              regionais agregados.

        Ausência de dado:
            nenhuma média regional é calculada a partir de subconjunto
            silenciosamente. Se faltar um valor obrigatório em qualquer
            município monitorado, a média correspondente permanece None.
        """

        municipios = list(
            Municipio.objects
            .all()
            .order_by("nome")
        )

        if not municipios:
            return None

        dto_by_name = {
            municipio.nome: self._current_weather_dtos.get(municipio.nome)
            for municipio in municipios
        }

        valid_dtos = [
            dto
            for dto in dto_by_name.values()
            if dto is not None
        ]

        if not valid_dtos:
            return None

        # O município principal é apenas uma referência de transporte.
        # Os indicadores regionais não dependem de sua posição na lista.
        municipio = next(
            (
                municipio
                for municipio in municipios
                if dto_by_name.get(municipio.nome) is not None
            ),
            None,
        )

        observation = (
            dto_by_name.get(municipio.nome)
            if municipio is not None
            else None
        )

        def dto_value(dto, *names):
            for name in names:
                value = getattr(dto, name, None)
                if value is not None:
                    if isinstance(value, bool):
                        return None
                    number = self._to_float(value)
                    return (
                        number
                        if number is not None and math.isfinite(number)
                        else None
                    )
            return None

        def aggregate(values):
            if len(values) != len(municipios):
                return None
            if any(value is None for value in values):
                return None
            scale = max(abs(value) for value in values)
            if scale == 0:
                return 0.0
            return (
                sum(value / scale for value in values)
                / len(values)
                * scale
            )

        def temperature_value(dto):
            for name in ("temperature", "temperatura"):
                raw_value = getattr(dto, name, None)
                if raw_value is None:
                    continue
                if isinstance(raw_value, bool):
                    return None
                value = self._to_float(raw_value)
                return value if value is not None and math.isfinite(value) else None
            return None

        temperature_values = [
            temperature_value(dto)
            for dto in dto_by_name.values()
            if dto is not None
        ]
        humidity_values = [
            dto_value(dto, "humidity", "umidade")
            for dto in dto_by_name.values()
            if dto is not None
        ]
        precipitation_1h_values = [
            dto_value(
                dto,
                "precipitation_1h_mm",
                "precipitacao_1h",
            )
            for dto in dto_by_name.values()
            if dto is not None
        ]
        precipitation_24h_values = [
            dto_value(
                dto,
                "precipitation_24h_mm",
                "precipitacao_24h",
            )
            for dto in dto_by_name.values()
            if dto is not None
        ]
        eto_values = [
            dto_value(
                dto,
                "eto_mm_day",
            )
            for dto in dto_by_name.values()
            if dto is not None
        ]
        wind_speed_values = [
            dto_value(dto, "wind_speed", "velocidade_vento")
            for dto in dto_by_name.values()
            if dto is not None
        ]
        cloud_cover_values = [
            dto_value(dto, "cloud_cover", "cobertura_nuvens")
            for dto in dto_by_name.values()
            if dto is not None
        ]

        # Acumulados históricos canônicos de precipitação.
        # A fonte é exclusivamente HistoricalWeatherDaily através do
        # HistoryService; não há substituição por precipitation_24h_mm.
        precipitation_7d_mm = (
            self.history_service.precipitation_7d_mm()
        )
        precipitation_30d_mm = (
            self.history_service.precipitation_30d_mm()
        )

        rain_states = [
            getattr(
                dto,
                "rain_now",
                getattr(dto, "chuva_agora", None),
            )
            for dto in dto_by_name.values()
            if dto is not None
        ]

        all_municipalities_available = (
            len(valid_dtos) == len(municipios)
        )

        rain_now = None
        if all_municipalities_available and all(
            state is not None for state in rain_states
        ):
            rain_now = any(bool(state) for state in rain_states)

        return {
            # Compatibilidade com KPIService atual.
            "municipio": municipio,
            "observation": observation,

            # Identidade explícita do município de referência.
            "primary_municipio": municipio,

            # Escopo regional explícito.
            "municipality_count": len(municipios),
            "municipalities_available": len(valid_dtos),
            "all_municipalities_available": all_municipalities_available,

            # Valores regionais canônicos.
            "temperature": aggregate(temperature_values),
            "temperature_mean": aggregate(temperature_values),
            "humidity": aggregate(humidity_values),
            "humidity_mean": aggregate(humidity_values),
            "precipitation_1h_mm": aggregate(
                precipitation_1h_values
            ),
            "precipitation_1h_values": precipitation_1h_values,
            "precipitation_24h_mm": aggregate(
                precipitation_24h_values
            ),
            "precipitation_24h_values": precipitation_24h_values,
            "eto_mm_day": aggregate(eto_values),
            "eto_values": eto_values,

            # Métricas temporais canônicas para consumidores derivados.
            "precipitation_7d_mm": precipitation_7d_mm,
            "precipitation_30d_mm": precipitation_30d_mm,

            "rain_now": rain_now,

            # Campos estruturados adicionais.
            "wind_speed": aggregate(wind_speed_values),
            "wind_speed_values": wind_speed_values,
            "cloud_cover": aggregate(cloud_cover_values),
            "cloud_cover_values": cloud_cover_values,
        }


    @staticmethod
    def _to_float(
        value,
    ):

        if value is None:

            return None

        try:

            return float(value)

        except (
            TypeError,
            ValueError,
        ):

            return None


# ============================================================================
# REGISTRO DE AUDITORIA — FASE 5.2 — INTEGRAÇÃO
# ============================================================================
#
# Arquivo-base:
#     dashboard_service.py v3.8
#
# Integração implementada:
#     HistoryService
#         -> HistoricalClimateIndicatorService
#         -> map_point["historical_indicators"]
#
# Indicadores integrados nesta etapa:
#     amplitude_termica_diaria
#     amplitude_termica_media
#     amplitude_termica_minima
#     amplitude_termica_maxima
#     amplitude_termica_dias_validos
#     amplitude_termica_dias_disponiveis
#
# Garantias preservadas:
#     - nenhuma regra de FRI é criada ou repetida;
#     - FrostRiskService continua sendo a única avaliação oficial do FRI;
#     - nenhum indicador é calculado no frontend;
#     - HistoryService permanece responsável apenas pela série histórica;
#     - HistoricalClimateIndicatorService permanece responsável pelo cálculo;
#     - None permanece None quando não há dado suficiente;
#     - os demais dados do map_point são preservados.
#
# A integração não altera ainda a interface visual. A apresentação dos novos
# indicadores será tratada somente na etapa correspondente do cronograma.
# ============================================================================


# ============================================================================
# REGISTRO DE AUDITORIA — FASE 5.3 — INTEGRAÇÃO
# ============================================================================
#
# Arquivo-base:
#     dashboard_service.py v3.9 — integração anterior da Fase 5.
#
# Evolução implementada:
#     HistoricalClimateIndicatorService v5.3
#         -> map_point["historical_indicators"]
#
# Indicador acrescentado nesta etapa:
#     frequencia_temperaturas_criticas
#
# Indicadores anteriores preservados:
#     tendencia_termica
#     tendencia_termica_diferenca
#     tendencia_termica_dias_validos
#     amplitude_termica_diaria
#     amplitude_termica_media
#     amplitude_termica_minima
#     amplitude_termica_maxima
#     amplitude_termica_dias_validos
#     amplitude_termica_dias_disponiveis
#
# Responsabilidades preservadas:
#     - HistoryService fornece a série histórica estruturada;
#     - HistoricalClimateIndicatorService calcula os indicadores;
#     - DashboardService somente integra e distribui os resultados;
#     - frontend não calcula indicadores;
#     - FRI continua com avaliação oficial única;
#     - nenhuma regra de severidade, confiança, alerta ou recomendação foi criada.
#
# Tratamento de ausência:
#     None permanece None quando não houver série válida suficiente.
#
# Nenhuma alteração visual foi realizada nesta etapa.
# ============================================================================


# ============================================================================
# REGISTRO DE AUDITORIA — FASE 8 / CORREÇÃO DE CONTRATO PLUVIOMÉTRICO 24H
# ============================================================================
#
# Correção: materialização explícita de precipitation_24h_class e
# precipitation_24h_class_label no map_point após a execução do
# AgroClimateIndicatorService.
#
# A regra de classificação permanece exclusivamente no serviço especializado.
# O DashboardService não cria limiares, não recalcula a classificação e não
# altera FRI, severidade, confiança, ranking ou demais indicadores.
#
# Objetivo: impedir que o valor numérico precipitation_24h_mm chegue ao
# consumidor sem os respectivos campos de classificação já produzidos pelo
# backend.
# ============================================================================

# ============================================================================
# REGISTRO DE AUDITORIA — VERSÃO 3.10 — CONTRATO CANÔNICO
# ============================================================================
#
# Arquivo-base:
#     dashboard_service.py v3.8 — arquivo corrente anexado em 17/09/2026.
#
# Correções incorporadas nesta versão:
#
# 1. CONTEXTO REGIONAL
#    O contexto meteorológico deixou de usar silenciosamente o primeiro
#    município como origem dos valores regionais. ``municipio`` permanece
#    apenas como referência de compatibilidade.
#
# 2. TEMPERATURA REGIONAL
#    ``temperature`` e ``temperature_mean`` passam a representar a média
#    das temperaturas dos municípios monitorados quando todos possuem
#    observação válida.
#
# 3. PRECIPITAÇÃO REGIONAL
#    ``precipitation_1h_mm`` e ``precipitation_24h_mm`` são agregados
#    explicitamente no contexto regional. O acumulado de 24h mantém a
#    semântica oficial já adotada pelo projeto: média dos municípios.
#
# 4. AUSÊNCIA DE DADOS
#    Uma média regional não é produzida a partir de subconjunto semântico-
#    mente incompleto. Quando faltar dado obrigatório em qualquer município,
#    a média correspondente permanece None.
#
# 5. CHUVA AGORA
#    ``rain_now`` só é materializado no contexto regional quando todos os
#    estados municipais estão disponíveis. A ocorrência territorial é True
#    quando pelo menos um município registra chuva.
#
# 6. IDENTIDADE DO MUNICÍPIO PRINCIPAL
#    ``primary_municipio`` torna explícita a finalidade de transporte do
#    município de referência, evitando que sua posição na ordenação seja
#    confundida com uma definição regional.
#
# 7. ALERTAS
#    A implementação corrente consolida os alertas municipais já produzidos
#    pela Inteligência para o painel global. Esta operação não executa regra,
#    não recalcula score, não altera severidade e não converte score em FRI.
#
# 8. FRI
#    O FRI continua sendo obtido exclusivamente de ``intelligence["frost"]``
#    dentro de ``_attach_frost_intelligence``. O Ranking deve consumir esse
#    valor materializado e não recalculá-lo.
#
# 9. INTELLIGENCE MUNICIPAL
#    Cada município recebe uma avaliação isolada por ciclo. Os resultados
#    são mantidos no respectivo map_point.
#
# 10. FRONTEND
#     Nenhum cálculo de indicador, FRI, severidade ou classificação é
#     introduzido neste serviço para consumo pelo frontend.
#
# ============================================================================
# CRITÉRIO DE ACEITE — DASHBOARD SERVICE V3.10
# ============================================================================
#
# A versão somente deve ser considerada aceita quando todos os itens abaixo
# forem comprovados no projeto:
#
# [A] FUNCIONAL
#     - Django inicia sem erro.
#     - Dashboard principal responde normalmente.
#     - Os seis municípios monitorados continuam presentes.
#
# [B] CONTEXTO METEOROLÓGICO
#     - temperature == média dos seis municípios quando todos disponíveis.
#     - precipitation_24h_mm == média dos seis municípios.
#     - precipitation_1h_mm == média dos seis municípios.
#     - nenhum valor None é convertido em zero.
#     - municipality_count == 6 no cenário operacional completo.
#
# [C] MUNICIPAL
#     - cada map_point mantém sua própria temperatura.
#     - cada map_point mantém sua própria precipitation_1h_mm.
#     - cada map_point mantém sua própria precipitation_24h_mm.
#     - popup não recebe a média regional como temperatura municipal.
#
# [D] INTELIGÊNCIA
#     - uma avaliação por município por ciclo.
#     - FRI vem somente de FrostRule/intelligence["frost"].
#     - score meteorológico permanece score.
#     - severidade permanece a produzida pela Inteligência.
#
# [E] ALERTAS
#     - alertas mantêm municipio_id e municipio_nome.
#     - alertas de municípios distintos não são fundidos indevidamente.
#     - a coleção global contém os alertas efetivamente materializados.
#     - o painel global não recria regras.
#
# [F] REGRESSÃO
#     - testes existentes de clima permanecem aprovados.
#     - testes existentes de dashboard permanecem aprovados.
#     - testes de ranking não demonstram nova execução de FrostRiskService.
#     - nenhum contrato frontend existente perde campo canônico.
#
# [G] AUDITORIA ESTRUTURAL
#     - arquivo novo deve manter todas as responsabilidades legítimas da
#       versão-base.
#     - nenhuma função pública existente é removida.
#     - nenhuma dependência necessária é removida sem migração equivalente.
#     - a nova versão deve possuir número de linhas igual ou superior ao
#       arquivo-base auditado.
#
# REJEI??O AUTOM?TICA:
#     - temperatura regional voltar a depender do primeiro município;
#     - precipitation_24h_mm deixar de ser média regional no contexto KPI;
#     - dado ausente virar zero sem regra explícita;
#     - FRI ser recalculado em outro consumidor;
#     - score meteorológico ser apresentado como FRI;
#     - município A receber inteligência do município B;
#     - regressão em qualquer teste crítico.
#
# ============================================================================

# ============================================================================
# REGISTRO DE AUDITORIA ? VERS?O 3.12 ? INTEGRA??O MP-01.6 ? PRESS?O H?DRICA REGIONAL
# ============================================================================
#
# Base real:
#     dashboard_service.py utilizado no projeto em 17/09/2026.
#
# Problema identificado:
#     O DashboardService utilizava FrostRiskService.process() diretamente,
#     enquanto o contrato de teste e a API de acesso específico ao FRI utilizam
#     FrostRiskService.evaluate_frost().
#
# Correção:
#     1. evaluate_frost_with_result(context) retorna o resultado completo.
#     2. evaluate_frost(context) permanece compatível e retorna somente FRI.
#     3. rule_results, insights, recommendations, alerts e explainability
#        continuam provenientes da mesma avaliação.
#     4. O transporte não usa estado compartilhado mutável.
#     5. Nenhum cálculo de FRI foi introduzido no DashboardService.
#
# Garantia arquitetural:
#     contexto municipal
#         -> FrostRiskService.evaluate_frost_with_result()
#         -> IntelligenceEngine (uma execução)
#         -> retorno vinculado à chamada
#         -> FRI + demais resultados
#         -> map_point
#
# Não permitido:
#     - chamar process() e evaluate_frost() no mesmo ciclo;
#     - executar o IntelligenceEngine duas vezes para o mesmo município;
#     - recalcular FRI no DashboardService;
#     - usar score de regra meteorológica como FRI;
#     - misturar inteligência entre municípios.
#
# Critério de aceite:
#     python manage.py check
#     python manage.py test clima dashboard core
#
# Resultado esperado:
#     28 testes OK, sem regressão.
# ============================================================================


# REGISTRO DE AUDITORIA — VERSÃO 3.12 — INTEGRAÇÃO MP-01.6
#
# Contrato:
#     HistoricalClimateIndicatorService
#         -> historical_indicators
#         -> contexto municipal
#         -> FrostRiskService.evaluate_frost()
#         -> IntelligenceEngine (uma execução)
#         -> rule_results
#         -> HYDRIC_PRESSURE_001
#         -> _compose_hydric_pressure_regional()
#         -> hydric_pressure_regional
#
# Garantias:
#     - HydricBalanceService continua sendo a origem do balanço.
#     - HydricPressureRule continua sendo a única autoridade de hydric_state.
#     - Nenhum estado hídrico é recalculado no DashboardService.
#     - A síntese regional consome somente rule_results já produzidos.
#     - Municípios permanecem isolados durante a avaliação.
#     - FRI, FROST_001 e METEO_ALERT_001 não são alterados.
#     - A coleção regional não substitui os resultados municipais.
#
# Critério de aceite externo:
#     python manage.py check
#     python manage.py test clima dashboard core
# ============================================================================


# ============================================================================
# REGISTRO DE AUDITORIA — VERSÃO 3.12 — CONTRATO CANÔNICO ETo
# ============================================================================
#
# Base: dashboard_service.py corrente auditado em 24/09/2026.
#
# Correção aplicada:
#     1. WeatherDTO.eto_mm_day integra o contexto meteorológico canônico.
#     2. A ETo regional é agregada pela mesma regra estrutural dos demais
#        indicadores regionais: média dos seis municípios quando todos
#        possuem valor válido; ausência permanece None.
#     3. eto_values preserva a evidência municipal utilizada na agregação.
#     4. map_point transporta eto_mm_day diretamente do WeatherDTO, sem
#        cálculo, estimativa ou nova aquisição.
#
# Responsabilidades preservadas:
#     - WeatherService continua responsável pela aquisição;
#     - WeatherDTO continua sendo a origem corrente;
#     - DashboardService somente transporta e agrega o contexto canônico;
#     - KPIService será o consumidor seguinte do novo campo;
#     - ChartService permanece sem nova regra de aquisição;
#     - FRI, Inteligência, ranking, alertas e mapa-base permanecem preservados.
#
# Regra de ausência:
#     None permanece None quando qualquer município monitorado não possui
#     ETo válida. Nenhum valor é inventado ou substituído por zero.
# ============================================================================
