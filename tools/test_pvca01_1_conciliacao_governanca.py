"""Testes sintéticos independentes dos artefatos de produção PVCA-01.1."""

import hashlib
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from tools import pvca01_1_conciliacao_governanca as pvca


FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "pvca01_1"


def record(**updates):
    row = {
        "source": "test-source",
        "model": "test-model",
        "run_datetime": "2026-01-01T00:00:00+00:00",
        "forecast_datetime": "2026-01-01T00:00:00Z",
        "latitude": -21.7,
        "longitude": -46.5,
        "timezone": "GMT",
        "cell_selection": "land",
        "variable": "cape",
        "unit": "J/kg",
        "value": 100.0,
        "value_status": "NUMERIC",
    }
    row.update(updates)
    return row


def temporal_fixture(*, run="2026-04-02T00:00:00Z", timezone="UTC", forecasts=None):
    """In-memory temporary evidence fixture; never touches archived RAW/staging files."""
    return {"run_datetime": run, "timezone": timezone,
            "forecast_datetime": list(forecasts or ["2026-04-02T00:00:00Z"])}


def requirement(requirement_id, *, dependencies=None, evidence_available=None,
                evidence_sources=None, decision=None, state="PENDENTE"):
    return {
        "id": requirement_id,
        "descricao": "synthetic requirement",
        "obrigatorio": True,
        "dependencias": dependencies or [],
        "escopo_requerido": ["PVCA-01.1"],
        "evidencia_disponivel_declarada": evidence_available or [],
        "evidencia_ausente": ["synthetic evidence"],
        "origens_documentais_declaradas": [],
        "estado_solicitado": state,
        "justificativa": "Synthetic justification" if state == "NAO_APLICAVEL" else "Pending scientific evidence",
        "criterio_verificavel": "Responsible approval linked to hashed evidence",
        "evidencias_de_atendimento": evidence_sources or [],
        "decisao_responsavel": decision,
    }


class TestWP05(unittest.TestCase):
    def case(self, values=None, *, requested=True, rows=None, unit="mm", times=None):
        times = times or [f"2026-01-01T0{i}:00:00Z" for i in range(3)]
        values = [1.0, 2.0, 3.0] if values is None else values
        rows = rows if rows is not None else [record(variable="precipitation", unit=unit,
            forecast_datetime=t, value=v) for t, v in zip(times, values)]
        return pvca.wp05_variable_case(values, times, rows, "precipitation", raw_unit=unit,
            requested=requested, timezone_name="UTC")

    def test_wp05_variable_present_in_three_candidates(self):
        result = {phase: self.case() for phase in ("P9", "P10", "P11")}
        self.assertEqual(len(result), 3)
        self.assertTrue(all(item["field_present_in_raw"] for item in result.values()))

    def test_wp05_variable_present_in_only_two_candidates(self):
        present = [self.case(), self.case()]
        self.assertTrue(all(item["field_present_in_raw"] for item in present))
        self.assertFalse(pvca.wp05_variable_case(None, [], [], "x")["field_present_in_raw"])

    def test_wp05_variable_absent_in_all_candidates(self):
        self.assertEqual([pvca.wp05_variable_case(None, [], [], "x")["staging_records_found"] for _ in range(3)], [0, 0, 0])

    def test_wp05_unit_documented_and_literal_equivalent(self):
        self.assertEqual(pvca.wp05_unit_status("mm", ["mm"])["status"], "UNIDADE_LITERAL_EQUIVALENTE")

    def test_wp05_different_unit_with_conversion_documented_is_not_applied(self):
        self.assertEqual(pvca.wp05_unit_status("mm", ["cm"])["status"], "UNIDADE_CONTRADITORIA")

    def test_wp05_unit_absent(self):
        self.assertEqual(pvca.wp05_unit_status(None, [None])["status"], "UNIDADE_AUSENTE")

    def test_wp05_unit_contradictory_raw_and_staging(self):
        self.assertEqual(pvca.wp05_unit_status("mm", ["mm", "cm"])["status"], "UNIDADE_CONTRADITORIA")

    def test_wp05_existing_field_with_null(self):
        result = self.case([1.0, None, 3.0])
        self.assertEqual(result["staging_null_values"], 1)

    def test_wp05_missing_field_is_distinguished(self):
        result = pvca.wp05_variable_case(None, ["2026-01-01T00:00:00Z"], [], "x", requested=False)
        self.assertFalse(result["field_present_in_raw"])
        self.assertIsNone(result["expected_records"])

    def test_wp05_invalid_value_counted(self):
        self.assertGreater(self.case([1.0, "bad", 3.0])["invalid_values"], 0)

    def test_wp05_duplicate_timestamp_counted(self):
        rows = [record(variable="precipitation", forecast_datetime="2026-01-01T00:00:00Z") for _ in range(2)]
        self.assertEqual(self.case([1.0], rows=rows, times=["2026-01-01T00:00:00Z"])["duplicate_timestamp_variable_records"], 1)

    def test_wp05_expected_count_mismatch_is_recorded(self):
        result = self.case([1.0, 2.0], times=["2026-01-01T00:00:00Z", "2026-01-01T01:00:00Z", "2026-01-01T02:00:00Z"])
        self.assertEqual(result["expected_records"], 3)
        self.assertEqual(result["raw_records_found"], 2)

    def test_wp05_single_missing_observation_is_counted(self):
        self.assertEqual(self.case([1.0, None, 3.0])["staging_null_values"], 1)

    def test_wp05_availability_percent(self):
        self.assertAlmostEqual(self.case([1.0, None, 3.0])["availability_percent"], 200 / 3)

    def test_wp05_imputation_is_never_performed(self):
        self.assertFalse(self.case([1.0, None, 3.0])["imputation_performed"])

    def test_wp05_protocol_without_approval(self):
        self.assertEqual(pvca.wp05_protocol_status({"situacao": "PENDENTE"}), "PROTOCOLO_NAO_APROVADO")

    def test_wp05_missing_document_reference(self):
        self.assertEqual(pvca.wp05_reference_status({"path": "absent", "status": "AUSENTE"}), "REFERENCIA_NAO_LOCALIZADA")

    def test_wp05_hash_divergence(self):
        self.assertEqual(pvca.wp05_reference_status({"path": "x", "sha256": "a"*64, "declared_sha256": "b"*64}), "HASH_DIVERGENTE")

    def test_wp05_inventory_raw_staging_inconsistency(self):
        rows = [record(variable="precipitation", value=7.0)]
        result = self.case([1.0, 2.0, 3.0], rows=rows)
        self.assertEqual(result["raw_staging_value_mismatches"], 1)


class TestWP06(unittest.TestCase):
    def package(self):
        conditions = [{"id": f"COND-{i:02}", "status": "ATENDIDA" if i == 6 else "PENDENTE",
            "fundamento": "fundamento documental", "evidencias": ["WP-01"]} for i in range(1, 7)]
        impediments = [{"id": f"IMP-{i:02}", "descricao": "impedimento documentado", "situacao_atual": "PENDENTE",
            "evidencia_nova": "evidência revisada", "o_que_falta": "aprovação"} for i in range(1, 9)]
        pairs = [{"pair": pair, "decision": "NAO_APTO", "quantitative_comparison": "BLOQUEADA"}
            for pair in ("P9/P10", "P9/P11", "P10/P11")]
        return {"conditions": conditions, "conditions_by_id": {item["id"]: item for item in conditions},
            "impediments": impediments, "pairs": pairs, "scientific_approval": False,
            "quantitative_metrics_calculated": False, "governance": {
                "pair_decisions_preserved": dict(pvca.WP06_PAIR_DECISIONS),
                "global_decision_preserved": "NENHUM_PAR_APTO", "quantitative_comparison_preserved": "BLOQUEADA"}}

    def test_wp06_loads_and_audits_five_prior_packages(self):
        result = pvca.audit_wp06_prior_packages(Path(pvca.__file__).resolve().parents[1])
        self.assertEqual(set(result), {"WP-01", "WP-02", "WP-03", "WP-04", "WP-05"})

    def test_wp06_invalid_json_is_detected(self):
        self.assertEqual(pvca.wp06_json_status("{invalid"), "JSON_INVALIDO")

    def test_wp06_missing_required_artifact_is_detected(self):
        self.assertEqual(pvca.wp06_required_files_status([{"status": "AUSENTE"}]), "ARQUIVO_OBRIGATORIO_AUSENTE_OU_INVALIDO")

    def test_wp06_manifest_hash_divergence_is_detected(self):
        checks = pvca.wp06_check_manifest_entries([{"path": "a", "sha256": "expected"}], {"a": "actual"})
        self.assertEqual(checks[0]["status"], "DIVERGENTE")

    def test_wp06_inconsistent_manifest_is_rejected(self):
        entries = [{"path": "a"}, {"path": "a"}]
        self.assertFalse(pvca.wp06_manifest_consistent(entries, {"a", "b"}))

    def test_wp06_nonexistent_reference_is_detected(self):
        self.assertEqual(pvca.wp06_reference_status(False), "AUSENTE")

    def test_wp06_divergent_markdown_is_rejected(self):
        self.assertFalse(pvca.wp06_markdown_matches("edited", "derived"))

    def test_wp06_condition_without_evidence_is_rejected(self):
        package = self.package()
        package["conditions"][0]["evidencias"] = []
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_impediment_without_justification_is_rejected(self):
        package = self.package()
        package["impediments"][0]["evidencia_nova"] = ""
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_contradictory_pair_decision_is_rejected(self):
        package = self.package()
        package["governance"]["pair_decisions_preserved"]["P9/P10"] = "APTO"
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_automatic_apt_promotion_is_rejected(self):
        package = self.package()
        package["pairs"][0]["decision"] = "APTO"
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_quantitative_metrics_without_authorization_are_rejected(self):
        package = self.package()
        package["quantitative_metrics_calculated"] = True
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_cond06_must_match_condition_matrix(self):
        package = self.package()
        package["conditions_by_id"]["COND-06"]["status"] = "PENDENTE"
        with self.assertRaises(pvca.ArtifactError):
            pvca.validate_wp06_package(package)

    def test_wp06_frozen_decisions_are_preserved(self):
        self.assertTrue(pvca.wp06_validate_decisions(pvca.WP06_PAIR_DECISIONS, "NENHUM_PAR_APTO", "BLOQUEADA"))

    def test_wp06_existing_outputs_block_reexecution_overwrite(self):
        names = {"pacote_f.json", "relatorio_f.md"}
        self.assertFalse(pvca.wp06_output_names_available(names, {"pacote_f.json", "manifesto_f.json"}))


def approved_requirement_bundle(root, requirement_id="desenho_cientifico", *, scope="PVCA-01.1",
                                evidence_type="PROTOCOLO_CIENTIFICO", decision_result="COMPROVADO",
                                decision_scope=None, associated=None, evidence_nature="EVIDENCIA_DOCUMENTAL"):
    associated = associated or [requirement_id]
    decision_scope = decision_scope or [scope]
    evidence_path = FIXTURES / "evidence_scientific_design.json"
    evidence = {"arquivo": evidence_path.name, "sha256": hashlib.sha256(evidence_path.read_bytes()).hexdigest(),
        "tipo": evidence_type, "natureza": evidence_nature, "escopo": scope,
        "requisitos_associados": associated}
    decision_path = FIXTURES / "decision_scientific_design_valid.json"
    decision_payload = json.loads(decision_path.read_text(encoding="utf-8"))
    decision = {**decision_payload,
        "resultado": decision_result, "escopo": decision_scope, "requisitos_associados": associated,
        "evidencias_referenciadas": [{"arquivo": evidence["arquivo"], "sha256": evidence["sha256"],
            "tipo": evidence["tipo"], "natureza": evidence["natureza"], "escopo": evidence["escopo"],
            "requisitos_associados": evidence["requisitos_associados"]}],
        "arquivo": decision_path.name,
        "sha256": hashlib.sha256(decision_path.read_bytes()).hexdigest()}
    return requirement(requirement_id, evidence_sources=[evidence], decision=decision)


class ReconciliationTests(unittest.TestCase):
    def test_local_evidence_is_hashed_profiled_and_associated_by_requirement(self):
        protocol_path = pvca.BASE / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8-sig"))
        catalog = pvca.build_requirement_evidence_catalog(protocol, pvca.ROOT)
        by_path = {item["arquivo"]: item for item in catalog}
        p10_path = "research_outputs/PVCA-01.1/P10/staging_p10.json"
        self.assertEqual(by_path[p10_path]["integridade"], "CONFERE")
        self.assertEqual(by_path[p10_path]["tipo"], "DADOS_STAGING_OU_ORIGEM")
        self.assertEqual(by_path[p10_path]["natureza"], "OBSERVACAO")
        self.assertIn("temporalidade", by_path[p10_path]["requisitos_associados"])
        profile = by_path[p10_path]["observacoes"]["perfil_registros"]
        self.assertEqual(profile["registros"], 672)
        self.assertEqual(len(profile["variaveis_e_contagens"]), 14)
        self.assertIn("crs", profile["campos_espaciais_ausentes_no_esquema"])
        self.assertIn("timezone", profile["campos_temporais_observados"])
        self.assertIn("validity_start", profile["campos_temporais_ausentes_no_esquema"])
        contracts = pvca.requirement_contract_from_protocol(protocol, catalog)
        provenance = next(item for item in contracts if item["id"] == "proveniencia")
        self.assertTrue(any(item["arquivo"] == p10_path for item in provenance["evidencias_observadas"]))
        self.assertFalse(any(item["arquivo"] == p10_path for item in provenance["evidencias_de_atendimento"]))

    def test_observed_local_pairs_are_evaluated_without_scientific_promotion(self):
        protocol_path = pvca.BASE / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8-sig"))
        catalog = pvca.build_requirement_evidence_catalog(protocol, pvca.ROOT)
        result = pvca.evaluate_observed_pairs(catalog, pvca.ROOT)
        self.assertEqual([item["par"] for item in result["pares"]], ["P9/P10", "P9/P11", "P10/P11"])
        self.assertEqual([item["status_tecnico"] for item in result["pares"]], ["INCOMPATIVEL", "INCOMPATIVEL", "INDETERMINADO"])
        self.assertTrue(all(item["decisao_cientifica"] == "NAO_APTO" for item in result["pares"]))
        self.assertTrue(all(item["metricas_comparativas"] == "NAO_CALCULADAS" for item in result["pares"]))
        self.assertFalse(result["homologacao"])
        self.assertFalse(result["autorizacao_operacional"])

    def test_scientific_pair_evidence_reports_hashes_missing_grid_metadata_and_real_data_counts(self):
        protocol_path = pvca.BASE / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8-sig"))
        catalog = pvca.build_requirement_evidence_catalog(protocol, pvca.ROOT)
        result = pvca.evaluate_observed_pairs(catalog, pvca.ROOT)
        self.assertEqual(result["elegibilidade_global"], "NENHUM_PAR_APTO")
        self.assertEqual(result["fontes_por_fase"]["P10"]["sha256"],
                         "92db6b35d8c64b5117ebbf65182897d7950979da4cb38e46126113742d60f2fc")
        for phase in ("P9", "P10", "P11"):
            profile = result["fontes_por_fase"][phase]["perfil"]
            self.assertEqual(profile["registros"], 672)
            self.assertEqual(len(profile["variaveis"]), 14)
            self.assertEqual(profile["variaveis"]["precipitation"]["valores_numericos"], 47)
            self.assertEqual(profile["variaveis"]["precipitation"]["valores_ausentes"], 1)
            self.assertEqual(profile["variaveis"]["cape"]["valores_numericos"], 48)
            self.assertIn("crs", profile["metadados_espaciais_ausentes"])
            self.assertIn("cell_id", profile["metadados_espaciais_ausentes"])
            self.assertTrue(result["fontes_por_fase"][phase]["artefatos_de_aquisicao"])
        p10p11 = next(item for item in result["pares"] if item["par"] == "P10/P11")
        self.assertEqual(p10p11["status_tecnico"], "INDETERMINADO")
        self.assertFalse(p10p11["dimensoes_cientificas"]["temporalidade"]["janela_comum"])
        self.assertEqual(p10p11["dimensoes_cientificas"]["espacialidade"]["status"], "INDETERMINADO")
        self.assertFalse(p10p11["dimensoes_cientificas"]["espacialidade"]["coordenadas_sao_prova_de_equivalencia"])
        self.assertIn("MAPEAMENTO_DOCUMENTADO_DA_ORIGEM_PARA_P11",
                      p10p11["dimensoes_cientificas"]["provas_pendentes"])
        for pair in result["pares"]:
            self.assertEqual(pair["dimensoes_cientificas"]["espacialidade"]["status"], "INDETERMINADO")
        self.assertEqual(p10p11["decisao_cientifica"], "NAO_APTO")
        self.assertEqual(p10p11["metricas_comparativas"], "NAO_CALCULADAS")

    def test_evidence_classifier_separates_missing_divergent_and_proven_metadata(self):
        required = ("endpoint", "model")
        absent = pvca.classify_evidence_equivalence({"endpoint": "api"}, {"endpoint": "api"}, required,
            linked_to_primary_artifacts=True)
        divergent = pvca.classify_evidence_equivalence({"endpoint": "api-a", "model": "m"},
            {"endpoint": "api-b", "model": "m"}, required, linked_to_primary_artifacts=True)
        proven = pvca.classify_evidence_equivalence({"endpoint": "api", "model": "m"},
            {"endpoint": "api", "model": "m"}, required, linked_to_primary_artifacts=True)
        equal_unlinked = pvca.classify_evidence_equivalence({"endpoint": "api", "model": "m"},
            {"endpoint": "api", "model": "m"}, required, linked_to_primary_artifacts=False)
        self.assertEqual(absent["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertEqual(divergent["status"], "INCOMPATIBILIDADE_COMPROVADA")
        self.assertEqual(proven["status"], "EQUIVALENCIA_COMPROVADA")
        self.assertEqual(equal_unlinked["status"], "AUSENCIA_DE_EVIDENCIA")

    def test_primary_raw_responses_match_p10_p11_staging_but_do_not_prove_grid_identity(self):
        result = pvca.inspect_primary_acquisition_pair(pvca.ROOT)
        self.assertEqual(result["status"], "AVALIADO_COM_RAW_PRIMARIO")
        self.assertEqual(result["proveniencia"]["status"], "EQUIVALENCIA_COMPROVADA")
        self.assertEqual(result["fases"]["P10"]["conteudo_raw_versus_staging"]["correspondencias_exatas"], 672)
        self.assertEqual(result["fases"]["P11"]["conteudo_raw_versus_staging"]["correspondencias_exatas"], 672)
        self.assertEqual(result["espacialidade"]["localizacao_reportada_pela_api"]["status"], "EQUIVALENCIA_COMPROVADA")
        self.assertEqual(result["espacialidade"]["identidade_fisica_da_grade"]["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertEqual(result["temporalidade"]["status"], "INCOMPATIBILIDADE_COMPROVADA")
        self.assertEqual(result["temporalidade"]["instantes_validos_comuns"], [])
        self.assertEqual(result["elegibilidade_do_par"], "INELEGIVEL_NAS_JANELAS_REGISTRADAS")
        self.assertEqual(result["metricas_comparativas"], "NAO_CALCULADAS")

    @staticmethod
    def _manifest_phase_fixture(*, match="EQUIVALENCIA_COMPROVADA", params=None, response=None):
        return {
            "raw": {"arquivo": "raw/p.json", "sha256": "a" * 64, "source_declarada": "source",
                    "endpoint": "https://example.test/api", "parametros": params or {
                        "latitude": "1", "longitude": "2", "timezone": "GMT", "cell_selection": "land",
                        "models": "model", "hourly": "cape", "forecast_days": "2", "run": "2026-01-01T00:00"},
                    "run": "2026-01-01T00:00", "resposta": response or {
                        "latitude": 1, "longitude": 2, "elevation": 10, "timezone": "GMT",
                        "utc_offset_seconds": 0}},
            "staging": {"arquivo": "staging/p.json", "sha256": "b" * 64,
                        "origens_declaradas": ["source"], "modelos_declarados": ["model"]},
            "conteudo_raw_versus_staging": {"status": match, "registros_raw": 1,
                "registros_staging": 1, "correspondencias_exatas": 1 if match == "EQUIVALENCIA_COMPROVADA" else 0},
        }

    def test_manifest_flags_raw_or_staging_hash_divergence(self):
        evidence = self._manifest_phase_fixture()
        manifest = pvca._primary_manifest_phase("P10", evidence,
            {"raw_sha256": "0" * 64, "staging_sha256": "b" * 64})
        self.assertEqual(manifest["status"], "HASH_DIVERGENTE")
        self.assertEqual(manifest["integridade_hash"]["raw_vs_relatorio_fonte"], "DIVERGENTE")

    def test_manifest_reports_missing_raw_or_staging(self):
        for missing_path in ("raw.json", "staging.json"):
            manifest = pvca._primary_manifest_phase("P11", {"arquivos_ausentes": [missing_path]}, {})
            self.assertEqual(manifest["status"], "AUSENCIA_DE_EVIDENCIA")
            self.assertEqual(manifest["arquivos_ausentes"], [missing_path])
            self.assertEqual(manifest["integridade_hash"], "NAO_VERIFICAVEL")

    def test_manifest_preserves_raw_staging_content_divergence(self):
        raw_path = pvca.ROOT / "raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json"
        staging_path = pvca.ROOT / "research_outputs/PVCA-01.1/P10/staging_p10.json"
        raw_doc = json.loads(raw_path.read_text(encoding="utf-8-sig"))
        rows = json.loads(staging_path.read_text(encoding="utf-8-sig"))
        rows[0]["value"] = (rows[0]["value"] or 0) + 1
        evidence = {"raw": {"arquivo": "raw/p.json", "sha256": "a" * 64,
                             "parametros": {}, "resposta": {}},
                    "staging": {"arquivo": "staging/p.json", "sha256": "b" * 64,
                                "origens_declaradas": [], "modelos_declarados": []},
                    "conteudo_raw_versus_staging": pvca._raw_stage_content_match(raw_doc, rows)}
        self.assertEqual(evidence["conteudo_raw_versus_staging"]["status"], "INCOMPATIBILIDADE_COMPROVADA")
        manifest = pvca._primary_manifest_phase("P10", evidence,
            {"raw_sha256": "a" * 64, "staging_sha256": "b" * 64})
        self.assertEqual(manifest["status"], "INCOMPATIBILIDADE_COMPROVADA")

    def test_manifest_marks_incomplete_parameters_and_location_without_inventing_grid_metadata(self):
        evidence = self._manifest_phase_fixture(params={"models": "model"}, response={"latitude": 1})
        manifest = pvca._primary_manifest_phase("P11", evidence,
            {"raw_sha256": "a" * 64, "staging_sha256": "b" * 64})
        self.assertEqual(manifest["status"], "CORRESPONDENCIA_COMPROVADA")
        self.assertIn("run", manifest["parametros_ausentes"])
        self.assertEqual(manifest["localizacao_reportada_pela_api"]["status"], "INFORMACAO_INCOMPLETA")
        self.assertEqual(manifest["identidade_fisica_da_celula"]["status"], "AUSENCIA_DE_EVIDENCIA")

    def test_manifest_proves_correspondence_only_with_matching_hashes_and_content(self):
        evidence = self._manifest_phase_fixture()
        manifest = pvca._primary_manifest_phase("P10", evidence,
            {"raw_sha256": "a" * 64, "staging_sha256": "b" * 64})
        self.assertEqual(manifest["status"], "CORRESPONDENCIA_COMPROVADA")
        self.assertEqual(manifest["integridade_hash"]["status"], "CONFERE")
        self.assertEqual(manifest["quantidade_registros"], {"raw": 1, "staging": 1})

    def test_versioned_primary_manifest_keeps_scientific_gates_closed(self):
        manifest = pvca.build_primary_acquisition_manifest(pvca.ROOT,
            generated_utc="2026-11-28T00:00:00+00:00")
        self.assertEqual(manifest["pacotes"]["P10"]["status"], "CORRESPONDENCIA_COMPROVADA")
        self.assertEqual(manifest["pacotes"]["P11"]["status"], "CORRESPONDENCIA_COMPROVADA")
        self.assertEqual(manifest["dimensoes"]["validade_temporal_comum"]["status"],
                         "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS")
        self.assertEqual(manifest["dimensoes"]["elegibilidade_cientifica"], "INELEGIVEL_NAS_JANELAS_REGISTRADAS")
        self.assertEqual(manifest["metricas_comparativas"], "NAO_CALCULADAS")
        self.assertFalse(manifest["homologacao"])
        self.assertFalse(manifest["autorizacao_operacional"])

    def test_spatial_identity_contract_requires_primary_grid_metadata(self):
        absent = pvca.evaluate_spatial_identity_contract({}, {}, primary_evidence_linked=True)
        divergent = pvca.evaluate_spatial_identity_contract(
            {"crs": "EPSG:4326", "resolution": "0.25deg", "cell_id": "A"},
            {"crs": "EPSG:4326", "resolution": "0.25deg", "cell_id": "B"},
            primary_evidence_linked=True)
        proven = pvca.evaluate_spatial_identity_contract(
            {"crs": "EPSG:4326", "resolution": "0.25deg", "cell_id": "A"},
            {"crs": "EPSG:4326", "resolution": "0.25deg", "cell_id": "A"},
            primary_evidence_linked=True)
        self.assertEqual(absent["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertEqual(divergent["status"], "INCOMPATIBILIDADE_COMPROVADA")
        self.assertEqual(proven["status"], "EQUIVALENCIA_COMPROVADA")

    def test_coordinates_and_elevation_do_not_substitute_for_grid_identity(self):
        location_only = {"latitude": -21.75, "longitude": -46.5, "elevation": 1208}
        result = pvca.evaluate_spatial_identity_contract(location_only, location_only,
            primary_evidence_linked=True)
        self.assertEqual(result["status"], "AUSENCIA_DE_EVIDENCIA")

    def test_raw_origin_declaration_absence_is_independent_from_staging_label(self):
        result = pvca._source_declaration({"protocol": {"source": None}},
            [record(source="open_meteo_single_runs")])
        self.assertEqual(result["estado"], "INDETERMINADO")
        self.assertIsNone(result["raw"])
        self.assertEqual(result["staging"], ["open_meteo_single_runs"])
        self.assertEqual(result["motivo"], "ORIGEM_NAO_DECLARADA_NO_RAW")

    def test_common_validity_contract_distinguishes_no_overlap_and_partial_overlap(self):
        absent_overlap = pvca.evaluate_common_validity(
            ["2026-04-02T00:00:00Z", "2026-04-02T01:00:00Z"],
            ["2026-04-15T00:00:00Z", "2026-04-15T01:00:00Z"])
        partial = pvca.evaluate_common_validity(
            ["2026-04-02T00:00:00Z", "2026-04-02T01:00:00Z", "2026-04-02T02:00:00Z"],
            ["2026-04-02T02:00:00+00:00", "2026-04-02T03:00:00Z"])
        self.assertEqual(absent_overlap["status"], "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS")
        self.assertIn("não indica incompatibilidade permanente", absent_overlap["escopo"])
        self.assertEqual(partial["status"], "SOBREPOSICAO_PARCIAL")
        self.assertEqual(partial["instantes_comuns"], ["2026-04-02T02:00:00+00:00"])

    def test_pair_eligibility_is_denied_when_any_mandatory_state_is_indeterminate(self):
        dimensions = {key: "COMPROVADO" for key in (
            "integridade_correspondencia", "origem_declarada", "origem_vinculada_externamente",
            "localizacao_reportada", "identidade_fisica_celula", "validade_temporal_comum")}
        dimensions["identidade_fisica_celula"] = "AUSENCIA_DE_EVIDENCIA"
        result = pvca.evaluate_pair_scientific_eligibility(dimensions)
        self.assertEqual(result["status"], "INELEGIVEL")
        self.assertEqual(result["requisitos_pendentes_ou_nao_comprovados"], ["identidade_fisica_celula"])
        self.assertFalse(result["metricas_permitidas"])

    def test_spatial_temporal_report_is_hash_linked_and_does_not_promote_pairs(self):
        report = pvca.build_spatial_temporal_contract_report(pvca.ROOT,
            generated_utc="2026-11-28T00:00:00+00:00")
        self.assertEqual(report["metadados_execucao"]["sha256_manifesto_fonte"],
                         pvca.PRIMARY_LINK_MANIFEST_SHA256)
        self.assertEqual([item["par"] for item in report["conclusao_por_par"]],
                         ["P9/P10", "P9/P11", "P10/P11"])
        for pair in report["conclusao_por_par"]:
            self.assertEqual(pair["identidade_fisica_da_celula"]["status"], "AUSENCIA_DE_EVIDENCIA")
            self.assertEqual(pair["localizacao_reportada"]["status"], "EQUIVALENCIA_COMPROVADA")
            self.assertEqual(pair["elegibilidade_cientifica"]["status"], "INELEGIVEL")
            self.assertEqual(pair["metricas_comparativas"], "NAO_CALCULADAS")
        p10p11 = report["conclusao_por_par"][2]
        self.assertEqual(p10p11["origem_declarada"]["status"], "INDETERMINADO")
        self.assertEqual(p10p11["origem_vinculada_por_evidencia_externa"]["status"], "EQUIVALENCIA_COMPROVADA")
        self.assertEqual(p10p11["validade_temporal_comum"]["status"],
                         "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS")
        self.assertFalse(report["homologacao"])
        self.assertFalse(report["autorizacao_operacional"])

    def test_supplemental_p10_run_proves_partial_validity_overlap_but_not_eligibility(self):
        evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        self.assertEqual(evidence["status"], "EVIDENCIA_SUPLEMENTAR_CONFERIDA")
        self.assertEqual(evidence["integridade_raw_staging"]["comparacao"]["correspondencias_exatas"], 672)
        self.assertIsNone(evidence["origem_declarada_no_raw"]["valor"])
        self.assertIsNone(evidence["origem_declarada_no_raw"]["valores_por_fase"]["P11"])
        self.assertEqual(evidence["origem_declarada_no_raw"]["status"], "INDETERMINADO")
        self.assertEqual(evidence["origem_vinculada_por_evidencia_externa"]["status"],
                         "EQUIVALENCIA_COMPROVADA")
        common = evidence["execucoes_e_validade"]["validade_comum"]
        self.assertEqual(common["status"], "SOBREPOSICAO_PARCIAL")
        self.assertEqual(len(common["instantes_comuns"]), 24)
        self.assertEqual(common["instantes_comuns"][0], "2026-04-15T00:00:00+00:00")
        self.assertEqual(common["instantes_comuns"][-1], "2026-04-15T23:00:00+00:00")
        self.assertEqual(evidence["elegibilidade_cientifica"]["status"], "INELEGIVEL")
        self.assertEqual(evidence["metricas_comparativas"], "NAO_CALCULADAS")

    def test_supplemental_evidence_hash_divergence_is_rejected(self):
        with patch.object(pvca, "TEMPORAL_OVERLAP_RAW_SHA256", "0" * 64):
            evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        self.assertEqual(evidence["status"], "HASH_DIVERGENTE")
        self.assertEqual(evidence["elegibilidade_cientifica"], "INELEGIVEL")
        self.assertEqual(evidence["metricas_comparativas"], "NAO_CALCULADAS")

    def test_supplemental_eligibility_keeps_external_provenance_and_raw_declaration_separate(self):
        evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        eligibility = evidence["elegibilidade_cientifica"]
        self.assertEqual(evidence["origem_declarada_no_raw"]["status"], "INDETERMINADO")
        self.assertEqual(evidence["origem_vinculada_por_evidencia_externa"]["status"],
                         "EQUIVALENCIA_COMPROVADA")
        self.assertTrue(eligibility["requisitos_tecnicos"]["origem_externa_vinculada"])
        self.assertIn("identidade_espacial", eligibility["motivos_bloqueio"])
        self.assertIn("decisao_cientifica_responsavel", eligibility["motivos_bloqueio"])
        self.assertEqual(evidence["decisao_cientifica_responsavel"]["status"],
                         "PENDENTE_DECISAO_CIENTIFICA")
        self.assertEqual(evidence["decisao_cientifica_responsavel"]["arquivo"],
                         pvca.SUPPLEMENTAL_DECISION_PATH)
        self.assertEqual(evidence["execucoes_e_validade"]["validade_comum"]["status"],
                         "SOBREPOSICAO_PARCIAL")
        self.assertEqual(eligibility["status"], "INELEGIVEL")
        self.assertFalse(eligibility["metricas_permitidas"])
        self.assertEqual(evidence["metricas_comparativas"], "NAO_CALCULADAS")

    def test_decision_document_state_machine_covers_all_governance_states(self):
        evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        path = pvca.ROOT / pvca.SUPPLEMENTAL_DECISION_PATH
        document = json.loads(path.read_text(encoding="utf-8"))
        digest = pvca.sha256_file(path)
        classify = pvca.classify_supplemental_decision_document
        self.assertEqual(classify(None, evidence, digest, digest)["status"], "DOCUMENTO_AUSENTE")
        self.assertEqual(classify(document, evidence, "0" * 64, digest)["status"], "DOCUMENTO_ADULTERADO")
        self.assertEqual(classify({"schema": document["schema"]}, evidence, digest, digest)["status"],
                         "DOCUMENTO_INCOMPLETO")
        self.assertEqual(classify(document, evidence, digest, digest)["status"],
                         "PENDENTE_DECISAO_CIENTIFICA")

        rejected = dict(document)
        rejected.update({"resultado": "NAO_APTO", "responsavel": {"nome": "TESTE", "funcao": "TESTE"},
                         "justificativa": "Registro sintético de teste, não é decisão real."})
        self.assertEqual(classify(rejected, evidence, digest, digest)["status"],
                         "DECISAO_REJEITADA_VERIFICADA")
        approved = dict(rejected)
        approved["resultado"] = "APTO_PARA_METRICAS"
        approved_state = classify(approved, evidence, digest, digest)
        self.assertEqual(approved_state["status"], "DECISAO_APROVADA_VERIFICADA")
        eligibility = pvca.evaluate_supplemental_scientific_eligibility(evidence, approved_state)
        self.assertEqual(eligibility["status"], "INELEGIVEL")
        self.assertIn("identidade_espacial", eligibility["motivos_bloqueio"])
        self.assertFalse(eligibility["metricas_permitidas"])
        self.assertEqual(eligibility["metricas_comparativas"], "NAO_CALCULADAS")

        divergent = dict(approved)
        divergent["artefatos_vinculados"] = dict(approved["artefatos_vinculados"])
        divergent["artefatos_vinculados"]["raw"] = dict(divergent["artefatos_vinculados"]["raw"])
        divergent["artefatos_vinculados"]["raw"]["sha256"] = "0" * 64
        self.assertEqual(classify(divergent, evidence, digest, digest)["status"],
                         "ARTEFATOS_VINCULADOS_DIVERGENTES")

    def test_decision_document_sidecar_detects_post_template_edit(self):
        evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        path = pvca.ROOT / pvca.SUPPLEMENTAL_DECISION_PATH
        real_hash = pvca.sha256_file(path)
        with patch.object(pvca, "sha256_file", side_effect=lambda target: "0" * 64 if target == path else real_hash):
            decision = pvca.inspect_supplemental_scientific_decision(pvca.ROOT, evidence)
        self.assertEqual(decision["status"], "DOCUMENTO_ADULTERADO")

    def test_indeterminate_external_origin_remains_a_blocker(self):
        evidence = pvca.inspect_supplemental_common_validity(pvca.ROOT)
        evidence["origem_vinculada_por_evidencia_externa"]["status"] = "INDETERMINADO"
        eligibility = pvca.evaluate_supplemental_scientific_eligibility(
            evidence, {"status": "PENDENTE_DECISAO_CIENTIFICA"})
        self.assertIn("origem_externa_vinculada", eligibility["motivos_bloqueio"])
        self.assertIn("decisao_cientifica_responsavel", eligibility["motivos_bloqueio"])
        self.assertFalse(eligibility["metricas_permitidas"])

    def test_p9_primary_http_raw_is_linked_to_canonical_staging_exactly(self):
        report = pvca.build_spatial_temporal_contract_report(pvca.ROOT,
            generated_utc="2026-11-28T00:00:00+00:00")
        integrity = report["fases"]["P9"]["integridade_correspondencia_raw_staging"]
        self.assertEqual(integrity["status"], "COMPROVADO")
        self.assertEqual(integrity["http_status"], 200)
        self.assertEqual(integrity["resposta_versus_staging"]["correspondencias_exatas"], 672)
        self.assertTrue(integrity["resposta_primaria_vinculada"])
        self.assertIsNone(report["fases"]["P9"]["origem_declarada"]["raw"])
        self.assertEqual(report["fases"]["P9"]["origem_vinculada_por_evidencia_externa"]["status"],
                         "COMPROVADO")

    def test_provider_cell_center_is_not_a_physical_cell_identifier(self):
        raw = json.loads((pvca.ROOT / pvca.P9_PRIMARY_RAW).read_text(encoding="utf-8-sig"))
        evidence, authority = pvca._authoritative_open_meteo_cell_reference(raw, {"status": "COMPROVADO"})
        self.assertEqual(evidence["crs"], "WGS84")
        self.assertTrue(evidence["resolution"])
        self.assertEqual(evidence["api_reported_cell_center_wgs84"], [-21.75, -46.5])
        self.assertIsNone(evidence["physical_cell_id"])
        self.assertIsNone(authority["identificador_fisico_da_celula"])
        self.assertTrue(authority["centro_reportado_nao_e_identificador_de_celula"])
        self.assertTrue(authority["fontes"])
        raw["request"]["params"]["models"] = "ecmwf_ifs"
        rejected, rejected_authority = pvca._authoritative_open_meteo_cell_reference(
            raw, {"status": "COMPROVADO"})
        self.assertEqual(rejected, {})
        self.assertIsNone(rejected_authority)

    def test_identical_coordinates_without_crs_do_not_prove_cell_identity(self):
        left = {"latitude": -21.75, "longitude": -46.5, "cell_selection": "land"}
        result = pvca.evaluate_spatial_identity_contract(left, dict(left), primary_evidence_linked=True)
        self.assertEqual(result["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertIn("crs", result["campos_ausentes"])
        self.assertIn("cell_identity", result["campos_ausentes"])

    def test_different_coordinates_without_resolution_are_not_proven_incompatible(self):
        result = pvca.evaluate_spatial_identity_contract(
            {"latitude": -21.75, "longitude": -46.5},
            {"latitude": -21.5, "longitude": -46.25}, primary_evidence_linked=True)
        self.assertEqual(result["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertEqual(result["campos_divergentes"], [])

    def test_documented_crs_and_resolution_without_cell_id_remain_incomplete(self):
        left = {"crs": "WGS84", "resolution": "0.25 degree"}
        result = pvca.evaluate_spatial_identity_contract(left, dict(left), primary_evidence_linked=True)
        self.assertEqual(result["status"], "AUSENCIA_DE_EVIDENCIA")
        self.assertEqual(result["campos_ausentes"], ["cell_identity"])

    def test_explicit_cell_identity_with_documented_crs_and_resolution_is_sufficient(self):
        left = {"crs": "WGS84", "resolution": "0.25 degree", "cell_id": "grid:123"}
        result = pvca.evaluate_spatial_identity_contract(left, dict(left), primary_evidence_linked=True)
        self.assertEqual(result["status"], "EQUIVALENCIA_COMPROVADA")

    def test_explicit_different_cell_ids_are_incompatible(self):
        left = {"crs": "WGS84", "resolution": "0.25 degree", "cell_id": "grid:123"}
        right = {"crs": "WGS84", "resolution": "0.25 degree", "cell_id": "grid:124"}
        result = pvca.evaluate_spatial_identity_contract(left, right, primary_evidence_linked=True)
        self.assertEqual(result["status"], "INCOMPATIBILIDADE_COMPROVADA")

    def test_raw_staging_spatial_divergence_is_contradictory(self):
        result = pvca.classify_spatial_source_match(
            {"latitude": -21.75, "longitude": -46.5, "model": "ifs025", "cell_selection": "land"},
            {"latitude": -21.5, "longitude": -46.5, "model": "ifs025", "cell_selection": "land"},
            primary_evidence_linked=True)
        self.assertEqual(result["status"], "CONTRADITORIO")
        self.assertEqual(result["divergencias"][0]["field"], "latitude")

    def test_primary_link_absence_keeps_spatial_metadata_unverified(self):
        result = pvca.classify_spatial_item("crs", "WGS84", primary_evidence_linked=False,
                                             evidence_kind="DECLARATION")
        self.assertEqual(result["status"], "DECLARADO_NAO_VERIFICADO")

    def test_wp04_utc_timestamps_with_different_offsets_are_equivalent(self):
        left = pvca.timestamp_info("2026-04-02T00:00:00Z", None)
        right = pvca.timestamp_info("2026-04-02T03:00:00+03:00", None)
        self.assertEqual(left["utc"], right["utc"])

    def test_wp04_naive_timestamp_without_declared_timezone_is_indeterminate(self):
        value = pvca._wp04_timestamp("2026-04-02T00:00:00", None, field="forecast_datetime")
        self.assertEqual(value["state"], "INDETERMINADO")
        self.assertIsNone(value["parse"]["utc"])

    def test_wp04_missing_run_and_forecast_are_not_inferred(self):
        self.assertEqual(pvca._wp04_timestamp(None, "GMT", field="run_datetime")["state"], "NAO_LOCALIZADO")
        self.assertEqual(pvca._wp04_timestamp(None, "GMT", field="forecast_datetime")["state"], "NAO_LOCALIZADO")

    def test_wp04_run_datetime_is_distinct_from_forecast_horizon(self):
        run = pvca._wp04_run_timestamp("2026-04-02T00:00")
        self.assertIsNone(run["timezone_declared"])
        self.assertEqual(run["state"], "COMPROVADO")
        horizon = pvca._wp04_horizon(run["parse"]["utc"], ["2026-04-02T00:00:00+00:00",
                                                              "2026-04-03T12:00:00+00:00"])
        different = pvca._wp04_horizon(run["parse"]["utc"], ["2026-04-02T06:00:00+00:00",
                                                                "2026-04-04T00:00:00+00:00"])
        self.assertEqual(horizon["last"], 36)
        self.assertNotEqual(horizon["last"], different["last"])

    def test_wp04_documented_windows_without_intersection(self):
        result = pvca.evaluate_wp04_window(["2026-04-02T00:00:00+00:00"],
            ["2026-04-15T00:00:00+00:00"], both_primary_linked=True)
        self.assertEqual(result["classification"], "SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA")

    def test_wp04_partial_overlap_uses_only_observed_instants(self):
        left = temporal_fixture(forecasts=["2026-04-02T00:00:00+00:00", "2026-04-02T01:00:00+00:00"])
        right = temporal_fixture(forecasts=["2026-04-02T01:00:00+00:00", "2026-04-02T02:00:00+00:00"])
        result = pvca.evaluate_wp04_window(left["forecast_datetime"], right["forecast_datetime"],
                                           both_primary_linked=True)
        self.assertEqual(result["classification"], "SOBREPOSICAO_PARCIAL")
        self.assertEqual(result["common_instants_utc"], ["2026-04-02T01:00:00+00:00"])

    def test_wp04_duplicate_forecast_instants_are_counted(self):
        self.assertEqual(pvca._wp04_duplicate_count(["a", "b", "a"]), 1)

    def test_wp04_missing_cadence_step_is_reported_as_gap(self):
        result = pvca._wp04_cadence(["2026-04-02T00:00:00+00:00", "2026-04-02T01:00:00+00:00",
                                    "2026-04-02T03:00:00+00:00"])
        self.assertEqual(result["frequency_seconds"], 3600)
        self.assertEqual(result["gaps"][0]["missing_steps"], 1)

    def test_wp04_raw_staging_divergence_is_contradictory(self):
        result = pvca.evaluate_wp04_source_match("2026-04-02T00:00:00+00:00",
            "2026-04-02T01:00:00+00:00", ["2026-04-02T00:00:00+00:00"],
            ["2026-04-02T00:00:00+00:00"], primary_linked=True)
        self.assertEqual(result, "CONTRADITORIO")

    def test_wp04_hash_mismatch_is_contradictory(self):
        self.assertEqual(pvca.evaluate_wp04_hash("a" * 64, "b" * 64), "CONTRADITORIO")

    def test_wp04_temporal_eligibility_stays_denied_when_indeterminate(self):
        requirements = {key: "COMPROVADO" for key in (
            "integridade_correspondencia", "origem_declarada", "origem_vinculada_externamente",
            "localizacao_reportada", "identidade_fisica_celula")}
        requirements["validade_temporal_comum"] = "INDETERMINADA"
        result = pvca.evaluate_pair_scientific_eligibility(requirements)
        self.assertEqual(result["status"], "INELEGIVEL")
        self.assertFalse(result["metricas_permitidas"])

    def test_wp04_primary_candidate_windows_are_hash_linked_and_frozen(self):
        package = pvca.build_wp04_temporal_package(pvca.ROOT, generated_utc="2026-12-01T00:00:00+00:00")
        self.assertEqual(set(package["candidates"]), {"P9", "P10", "P11"})
        self.assertTrue(all(item["primary_link_status"] == "COMPROVADO" for item in package["candidates"].values()))
        self.assertTrue(all(item["window_utc"]["instants"] for item in package["candidates"].values()))
        self.assertTrue(all(pair["classification"] == "SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA" for pair in package["pairs"]))
        self.assertEqual(package["governance"]["global_decision_preserved"], "NENHUM_PAR_APTO")
        self.assertEqual(package["governance"]["quantitative_comparison_preserved"], "BLOQUEADA")

    def test_returned_center_coordinates_alone_never_prove_grid_equivalence(self):
        left = {"crs": "WGS84", "resolution": "0.25 degree",
                "api_reported_cell_center_wgs84": [-21.75, -46.5], "cell_selection": "land"}
        result = pvca.evaluate_spatial_identity_contract(left, dict(left), primary_evidence_linked=True)
        self.assertEqual(result["status"], "AUSENCIA_DE_EVIDENCIA")

    def test_inventory_keeps_initialization_separate_and_finds_no_common_validity(self):
        inventory = pvca._archived_run_inventory(pvca.ROOT)
        p10 = next(item for item in inventory if item["arquivo"] == pvca.PRIMARY_PAIR_ARTIFACTS["P10"][0])
        p11 = next(item for item in inventory if item["arquivo"] == pvca.PRIMARY_PAIR_ARTIFACTS["P11"][0])
        self.assertEqual(p10["run_utc"], "2026-04-02T00:00")
        self.assertEqual(p10["validade_utc"]["inicio"], "2026-04-02T00:00:00+00:00")
        self.assertTrue(p10["run_e_validade_sao_campos_distintos"])
        self.assertEqual(pvca.evaluate_common_validity(
            [p10["validade_utc"]["inicio"], p10["validade_utc"]["fim"]],
            [p11["validade_utc"]["inicio"], p11["validade_utc"]["fim"]])["status"],
            "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS")

    def test_evidence_without_explicit_requirement_association_is_not_attached(self):
        protocol_path = pvca.BASE / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8-sig"))
        catalog = [{"arquivo": "unassociated.json", "sha256_declarado": "a" * 64,
                    "requisitos_associados": [], "integridade": "CONFERE", "observacoes": {}}]
        contracts = pvca.requirement_contract_from_protocol(protocol, catalog)
        self.assertTrue(all(item["evidencias_observadas"] == [] for item in contracts))

    def test_requirement_contract_from_frozen_protocol_starts_pending(self):
        protocol_path = pvca.BASE / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8-sig"))
        contract = pvca.requirement_contract_from_protocol(protocol)
        result = pvca.evaluate_requirement_contract(contract, pvca.ROOT)
        self.assertEqual(len(result["requisitos"]), 6)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "PENDENTE")
        self.assertTrue(any(item["estado"] == "BLOQUEADO" for item in result["requisitos"].values()))
        self.assertFalse(result["requisitos_obrigatorios_satisfeitos"])
        self.assertEqual(result["elegibilidade_cientifica"], "NENHUM_PAR_APTO")
        self.assertEqual(result["metricas_comparativas"], "NAO_CALCULADAS")
        self.assertFalse(result["homologacao"])
        self.assertFalse(result["autorizacao_operacional"])

    def test_requirement_is_not_proven_by_populated_metadata_claim(self):
        req = requirement("r1", evidence_available=["coordinates populated", "unit populated"])
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["r1"]["estado"], "PENDENTE")

    def test_coincident_stored_coordinates_do_not_prove_physical_equivalence(self):
        req = requirement("spatial_equivalence", evidence_available=["same latitude/longitude literals"])
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["spatial_equivalence"]["estado"], "PENDENTE")
        self.assertEqual(result["elegibilidade_cientifica"], "NENHUM_PAR_APTO")

    def test_variable_without_unit_is_not_eligible(self):
        result = pvca.evaluate_pair_eligibility([record(unit=None)], [record(unit=None)])
        self.assertNotEqual(result["instante_validade"]["status"], "ELEGIVEL")

    def test_requirement_can_be_proven_only_by_responsible_decision_and_verified_source(self):
        req = approved_requirement_bundle(FIXTURES)
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "COMPROVADO")
        self.assertTrue(result["requisitos_obrigatorios_satisfeitos"])
        self.assertEqual(result["elegibilidade_cientifica"], "NENHUM_PAR_APTO")
        self.assertEqual(result["metricas_comparativas"], "NAO_CALCULADAS")
        self.assertFalse(result["homologacao"])
        self.assertFalse(result["autorizacao_operacional"])

    def test_missing_required_evidence_stays_pending_and_blocks_dependent_requirement(self):
        first = requirement("source_chain")
        second = requirement("comparison", dependencies=["source_chain"],
                             decision={"resultado": "COMPROVADO", "responsavel": "r", "justificativa": "done"},
                             evidence_sources=[{"arquivo": "p10_long_form_test_fixture.json",
                                                "sha256": hashlib.sha256((FIXTURES / "p10_long_form_test_fixture.json").read_bytes()).hexdigest()}])
        result = pvca.evaluate_requirement_contract([first, second], FIXTURES)
        self.assertEqual(result["requisitos"]["source_chain"]["estado"], "PENDENTE")
        self.assertEqual(result["requisitos"]["comparison"]["estado"], "BLOQUEADO")

    def test_divergent_evidence_hash_blocks_requirement(self):
        req = requirement("provenance", evidence_sources=[{"arquivo": "p10_long_form_test_fixture.json", "sha256": "0" * 64}],
                          decision={"resultado": "COMPROVADO", "responsavel": "r", "justificativa": "verified"})
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["provenance"]["estado"], "BLOQUEADO")
        self.assertEqual(result["requisitos"]["provenance"]["fontes_verificadas"][0]["status"], "DIVERGENTE")

    def test_missing_evidence_file_blocks_requirement(self):
        req = requirement("provenance", evidence_sources=[{"arquivo": "missing-evidence.json", "sha256": "b" * 64}],
                          decision={"resultado": "COMPROVADO", "responsavel": "r", "justificativa": "verified"})
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["provenance"]["estado"], "BLOQUEADO")
        self.assertEqual(result["requisitos"]["provenance"]["fontes_verificadas"][0]["status"], "AUSENTE")

    def test_requirement_evidence_path_cannot_escape_repository(self):
        req = requirement("provenance", evidence_sources=[{"arquivo": "../outside.json", "sha256": "0" * 64}],
                          decision={"resultado": "COMPROVADO", "responsavel": "r", "justificativa": "verified"})
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["provenance"]["estado"], "BLOQUEADO")
        self.assertEqual(result["requisitos"]["provenance"]["fontes_verificadas"][0]["status"], "CAMINHO_FORA_DO_REPOSITORIO")

    def test_not_applicable_requires_explicit_justification(self):
        req = requirement("optional", state="NAO_APLICAVEL")
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["optional"]["estado"], "PENDENTE")
        req["justificativa"] = ""
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["optional"]["estado"], "BLOQUEADO")

    def test_evidence_association_scope_type_and_decision_result_are_enforced(self):
        wrong_scope = approved_requirement_bundle(FIXTURES, scope="P10")
        wrong_scope["escopo_requerido"] = ["PVCA-01.1"]
        result = pvca.evaluate_requirement_contract([wrong_scope], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")
        wrong_type = approved_requirement_bundle(FIXTURES, evidence_type="DADOS_STAGING")
        result = pvca.evaluate_requirement_contract([wrong_type], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")
        wrong_assoc = approved_requirement_bundle(FIXTURES, associated=["another_requirement"])
        result = pvca.evaluate_requirement_contract([wrong_assoc], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")
        incompatible = approved_requirement_bundle(FIXTURES, decision_result="REJEITADO")
        result = pvca.evaluate_requirement_contract([incompatible], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")

    def test_inference_incomplete_scope_and_divergent_decision_cannot_prove(self):
        inference = approved_requirement_bundle(FIXTURES, evidence_nature="INFERENCIA")
        result = pvca.evaluate_requirement_contract([inference], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")
        incomplete_scope = approved_requirement_bundle(FIXTURES)
        incomplete_scope["escopo_requerido"] = ["PVCA-01.1", "ADDITIONAL_SCOPE"]
        result = pvca.evaluate_requirement_contract([incomplete_scope], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")
        divergent_decision = approved_requirement_bundle(FIXTURES)
        divergent_decision["decisao_responsavel"]["sha256"] = "0" * 64
        result = pvca.evaluate_requirement_contract([divergent_decision], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "BLOQUEADO")

    def test_missing_responsible_decision_does_not_promote_requirement(self):
        req = approved_requirement_bundle(FIXTURES)
        req["decisao_responsavel"] = None
        result = pvca.evaluate_requirement_contract([req], FIXTURES)
        self.assertEqual(result["requisitos"]["desenho_cientifico"]["estado"], "PENDENTE")

    def test_formal_reassessment_requires_complete_prerequisites_and_scoped_decision(self):
        incomplete = {"requisitos": {"desenho_cientifico": {"obrigatorio": True, "estado": "PENDENTE"}},
                      "sha256_estado_requisitos": "a" * 64}
        blocked = pvca.authorize_formal_reassessment(incomplete, None, FIXTURES)
        self.assertEqual(blocked["status"], "BLOQUEADA")
        self.assertEqual(blocked["elegibilidade_cientifica"], "NENHUM_PAR_APTO")

        gate = {"requisitos": {rid: {"obrigatorio": True, "estado": "PENDENTE" if rid == "reavaliacao" else "COMPROVADO"}
                    for rid in pvca.REQUIRED_REQUIREMENT_SCOPES}, "sha256_estado_requisitos": "c" * 64}
        path = FIXTURES / "decision_reassessment_valid.json"
        decision_doc = json.loads(path.read_text(encoding="utf-8"))
        decision = {**decision_doc, "arquivo": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        result = pvca.authorize_formal_reassessment(gate, decision, FIXTURES)
        self.assertEqual(result["status"], "LIBERADA_PARA_REAVALIACAO")
        self.assertEqual(result["elegibilidade_cientifica"], "NENHUM_PAR_APTO")
        self.assertEqual(result["metricas_comparativas"], "NAO_CALCULADAS")
        self.assertFalse(result["homologacao"])
        self.assertFalse(result["autorizacao_operacional"])
        decision["escopo_pares"] = ["P10/P11"]
        self.assertEqual(pvca.authorize_formal_reassessment(gate, decision, FIXTURES)["status"], "BLOQUEADA")

    def test_requirement_contract_rejects_unknown_dependency_and_cycles(self):
        with self.assertRaises(pvca.ArtifactError):
            pvca.evaluate_requirement_contract([requirement("r1", dependencies=["missing"])], FIXTURES)
        with self.assertRaises(pvca.ArtifactError):
            pvca.evaluate_requirement_contract([requirement("r1", dependencies=["r2"]), requirement("r2", dependencies=["r1"])], FIXTURES)

    def test_formal_decisions_use_only_three_states_and_nine_slots(self):
        rows = [record()]
        data = {"P9": rows, "P10": rows, "P11": rows}
        decisions = pvca.formal_decisions(data, {phase: "CONFERE" for phase in data})
        self.assertEqual(len(decisions), 9)
        self.assertEqual(len({(d["modo"], tuple(d["fases"])) for d in decisions}), 9)
        self.assertTrue({d["status"] for d in decisions} <= {"APTO", "BLOQUEADO", "INDETERMINADO"})

    def test_formal_individual_mode_does_not_require_pair_identity(self):
        decisions = pvca.formal_decisions({"P9": [record()], "P10": None, "P11": None}, {"P9": "CONFERE"})
        individual = next(item for item in decisions if item["modo"] == "C_INDIVIDUAL" and item["fases"] == ["P9"])
        self.assertEqual(individual["status"], "APTO")
        self.assertTrue(any(item["modo"] == "A_VALIDADE" and item["status"] == "INDETERMINADO" for item in decisions))

    def test_decimal_literal_is_preserved_as_text_and_execution_metadata_is_excluded_from_logical_hash(self):
        self.assertEqual(pvca.serialize_report({"value": Decimal("1.2300")}), b'{"value":"1.2300"}\n')
        first = {"metadados_execucao": {"gerado_utc": "t1"}, "valor": "1.2300"}
        second = {"metadados_execucao": {"gerado_utc": "t2"}, "valor": "1.2300"}
        self.assertEqual(pvca.logical_report_hash(first), pvca.logical_report_hash(second))

    def test_formal_validity_allows_distinct_runs_but_horizon_is_separate(self):
        first = record(run_datetime="2026-01-01T00:00:00Z", forecast_datetime="2026-01-01T06:00:00Z")
        second = record(run_datetime="2026-01-01T01:00:00Z", forecast_datetime="2026-01-01T06:00:00Z")
        result = pvca._pair_decision("P9", "P10", {"P9": [first], "P10": [second]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(result["status"], "APTO")
        self.assertEqual(result["intersecao_elegivel_contagem"], 1)
        by_horizon = pvca._pair_decision("P9", "P10", {"P9": [first], "P10": [second]}, "B_HORIZONTE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(by_horizon["status"], "BLOQUEADO")

    def test_formal_horizon_does_not_promote_different_validity(self):
        first = record(run_datetime="2026-01-01T00:00:00Z", forecast_datetime="2026-01-01T06:00:00Z")
        second = record(run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T06:00:00Z")
        by_validity = pvca._pair_decision("P9", "P10", {"P9": [first], "P10": [second]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        by_horizon = pvca._pair_decision("P9", "P10", {"P9": [first], "P10": [second]}, "B_HORIZONTE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(by_validity["status"], "BLOQUEADO")
        self.assertEqual(by_horizon["status"], "APTO")
        self.assertEqual(by_validity["intersecao_elegivel_contagem"], 0)

    def test_formal_missing_values_are_reported_without_replacing_them(self):
        left = record(value=None, value_status="MISSING")
        right = record(value=1)
        result = pvca._pair_decision("P9", "P10", {"P9": [left], "P10": [right]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(result["status"], "APTO")
        self.assertEqual(result["valores_ausentes_em_pares_correspondentes"], 1)
        self.assertTrue(result["correspondencias"][0]["valor_ausente_primeiro"])

    def test_formal_naive_timestamp_and_incomplete_provenance_are_indeterminate(self):
        naive = record(run_datetime="2026-01-01T00:00", forecast_datetime="2026-01-01T01:00", timezone="")
        result = pvca._pair_decision("P9", "P10", {"P9": [naive], "P10": [record()]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(result["status"], "INDETERMINADO")
        no_provenance = pvca._pair_decision("P9", "P10", {"P9": [record()], "P10": [record()]}, "A_VALIDADE", {"P9": "AUSENTE", "P10": "CONFERE"})
        self.assertEqual(no_provenance["status"], "INDETERMINADO")
        self.assertIn("PROVENIENCIA_NAO_CONFIRMADA", no_provenance["motivos"])

    def test_formal_exact_duplicates_deduplicate_and_conflicts_remain_indeterminate(self):
        row = record()
        exact = pvca._pair_decision("P9", "P10", {"P9": [row, record()], "P10": [record()]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(exact["status"], "APTO")
        self.assertEqual(exact["duplicatas_exatas_deduplicadas"], 1)
        conflicting = pvca._pair_decision("P9", "P10", {"P9": [row, record(value=2)], "P10": [record()]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(conflicting["status"], "INDETERMINADO")
        self.assertEqual(conflicting["identidades_conflitantes"], 1)

    def test_formal_classifies_partial_matches_and_contract_conflicts(self):
        left = [record(), record(variable="temperature_2m", unit="C")]
        right = [record()]
        partial = pvca._pair_decision("P9", "P10", {"P9": left, "P10": right}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(partial["status"], "APTO")
        self.assertEqual(partial["classificacao"], "PARCIALMENTE_ELEGIVEL")
        grid = pvca._pair_decision("P9", "P10", {"P9": [record()], "P10": [record(latitude=-22)]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(grid["status"], "BLOQUEADO")
        model = pvca._pair_decision("P9", "P10", {"P9": [record()], "P10": [record(model="other")]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(model["status"], "BLOQUEADO")
        unit = pvca._pair_decision("P9", "P10", {"P9": [record()], "P10": [record(unit="kPa")]}, "A_VALIDADE", {"P9": "CONFERE", "P10": "CONFERE"})
        self.assertEqual(unit["status"], "BLOQUEADO")

    def test_explicit_adapters_read_test_fixtures(self):
        p9 = json.loads((FIXTURES / "p9_canonical_test_fixture.json").read_text(encoding="utf-8"))
        p10 = json.loads((FIXTURES / "p10_long_form_test_fixture.json").read_text(encoding="utf-8"))
        p11 = json.loads((FIXTURES / "p11_long_form_test_fixture.json").read_text(encoding="utf-8"))
        for phase, payload in (("P9", p9), ("P10", p10), ("P11", p11)):
            rows, adapter = pvca._records(phase, payload)
            self.assertEqual(adapter["status"], "ADAPTADO")
            self.assertEqual(len(rows), 1)
            self.assertEqual(pvca.inspect_records(phase, rows)["status"], "INSPECIONADO")

    def test_unique_composite_identity_and_base_key_multiplicity(self):
        rows = [record(variable=f"var_{i}") for i in range(14)]
        result = pvca.inspect_records("P10", rows)
        self.assertEqual(result["combinacoes_chave_base"], 1)
        self.assertEqual(result["multiplicidade_chave_base_histograma"], {"14": 1})
        self.assertEqual(result["identidades_candidatas_unicas"], 14)
        self.assertEqual(result["duplicatas_conflitantes_na_chave"], 0)
        self.assertEqual(result["tipos_por_campo"]["latitude"], {"float": 14})
        self.assertEqual(result["unidades_por_variavel"]["var_0"], ["J/kg"])

    def test_exact_and_conflicting_duplicates_are_reported_not_removed(self):
        first = record()
        exact = record()
        conflicting = record(value=101.0)
        result = pvca.inspect_records("P10", [first, exact, conflicting])
        self.assertEqual(result["registros"], 3)
        self.assertEqual(result["duplicatas_exatas"], 1)
        self.assertEqual(result["duplicatas_conflitantes_na_chave"], 2)

    def test_missing_provenance_prevents_candidate_identity(self):
        result = pvca.inspect_records("P10", [record(source=None)])
        self.assertEqual(result["registros_sem_chave_candidata"], 1)
        self.assertEqual(result["identidades_candidatas_unicas"], 0)

    def test_unexpected_contract_and_aggregate_p9_are_not_guessed(self):
        self.assertEqual(pvca._records("P9", {"summary": [record()]})[1]["status"], "CONTRATO_P9_INESPERADO")
        self.assertEqual(pvca._records("P9", {"protocol": "fixture", "record_count": 5})[1]["status"], "P9_AGREGADO_SEM_REGISTROS")
        self.assertIsNone(pvca._records("P10", {"records": [record()]})[0])

    def test_timestamp_zoned_gmt_declared_and_invalid_cases(self):
        zoned = pvca.timestamp_info("2026-01-01T03:00:00+03:00", "GMT")
        naive_gmt = pvca.timestamp_info("2026-01-01T00:00", "GMT")
        naive_unknown = pvca.timestamp_info("2026-01-01T00:00", "unknown")
        invalid = pvca.timestamp_info("not-a-date", "GMT")
        self.assertEqual(zoned["utc"], "2026-01-01T00:00:00+00:00")
        self.assertEqual(naive_gmt["utc"], "2026-01-01T00:00:00+00:00")
        self.assertIsNone(naive_unknown["utc"])
        self.assertEqual(naive_unknown["status"], "INGENUO_SEM_ORIGEM_DE_FUSO")
        self.assertEqual(invalid["status"], "INVALIDO")

    def test_different_runs_same_forecast_are_distinct_identities(self):
        a = record(run_datetime="2026-01-01T00:00:00Z")
        b = record(run_datetime="2025-12-31T00:00:00Z")
        comparison = pvca.compare_phases({"P9": [a], "P10": [b], "P11": [a]}, {})
        pair = next(item for item in comparison["pares"] if item["par"] == ["P9", "P10"])
        self.assertEqual(pair["identidades_comuns"], 0)

    def test_gaps_partial_coverage_and_no_scientific_equivalence_claim(self):
        first = record()
        second = record(forecast_datetime="2026-01-01T02:00:00Z")
        comparison = pvca.compare_phases({"P9": [first, second], "P10": [first], "P11": [second]}, {})
        report = pvca.inspect_records("P9", [first, second])
        self.assertEqual(report["horizontes_horas"]["lacunas_horas"], [2.0])
        pair = next(item for item in comparison["pares"] if item["par"] == ["P9", "P10"])
        self.assertEqual(pair["identidades_comuns"], 1)
        self.assertEqual(comparison["conclusao"], "INCONCLUSIVA_QUANTO_A_EQUIVALENCIA_CIENTIFICA")

    def test_values_can_be_described_by_lead_only_when_spatial_and_unit_keys_match(self):
        a = record(run_datetime="2026-01-01T00:00:00Z", forecast_datetime="2026-01-01T00:00:00Z", value=1)
        b = record(run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T00:00:00Z", value=2)
        result = pvca.compare_phases({"P9": [a], "P10": [b], "P11": [a]}, {})
        p9p10 = next(x for x in result["pares"] if x["par"] == ["P9", "P10"])
        self.assertEqual(p9p10["identidades_comuns"], 0)
        self.assertEqual(p9p10["valores_por_horizonte"]["valores_numericos_diferentes"], 1)
        self.assertIn("DIVERGENCIA_DE_PROVENIENCIA_OU_EXECUCAO", p9p10["classificacoes_divergencia"])

    def test_replacement_character_marks_unit_as_corrupted_and_excludes_values(self):
        a = record(unit="\ufffdC", value=1)
        b = record(run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T00:00:00Z", unit="\ufffdC", value=2)
        result = pvca.compare_phases({"P9": [a], "P10": [b], "P11": [a]}, {})
        pair = next(x for x in result["pares"] if x["par"] == ["P9", "P10"])
        self.assertEqual(pair["unidades_por_variavel"]["cape"]["status"], "TEXTO_DE_UNIDADE_CORROMPIDO")
        self.assertEqual(pair["valores_por_horizonte"]["pares_numericos_comparados"], 0)
        self.assertIn("UNIDADE_COM_TEXTO_CORROMPIDO", pair["classificacoes_divergencia"])

    def test_eligibility_rejects_different_grids(self):
        other = record(latitude=-21.8, run_datetime="2025-12-31T00:00:00Z")
        result = pvca.evaluate_pair_eligibility([record()], [other])
        self.assertEqual(result["instante_validade"]["status"], "INCOMPATIVEL")
        self.assertIn("GRADE_ESPACIAL_DIVERGENTE_SEM_TRANSFORMACAO_DOCUMENTADA", result["conflitos_de_metadados"])

    def test_eligibility_rejects_different_models(self):
        other = record(model="other-model", run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T00:00:00Z")
        result = pvca.evaluate_pair_eligibility([record()], [other])
        self.assertEqual(result["horizonte"]["status"], "INCOMPATIVEL")
        self.assertIn("MODELO_DIVERGENTE", result["conflitos_de_metadados"])

    def test_eligibility_rejects_incompatible_units(self):
        other = record(unit="kPa", run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T00:00:00Z")
        result = pvca.evaluate_pair_eligibility([record(unit="J/kg")], [other])
        self.assertEqual(result["horizonte"]["status"], "INCOMPATIVEL")
        self.assertTrue(any(reason.startswith("UNIDADE_INCOMPATIVEL") for reason in result["conflitos_de_metadados"]))

    def test_distinct_runs_can_align_by_same_validity_instant(self):
        first = record(run_datetime="2026-01-01T00:00:00Z", forecast_datetime="2026-01-01T06:00:00Z")
        second = record(run_datetime="2026-01-01T01:00:00Z", forecast_datetime="2026-01-01T06:00:00+00:00")
        result = pvca.evaluate_pair_eligibility([first], [second])
        self.assertTrue(result["execucoes_distintas"])
        self.assertEqual(result["instante_validade"]["status"], "ELEGIVEL")
        self.assertEqual(result["horizonte"]["status"], "INCOMPATIVEL")

    def test_distinct_validity_instants_with_same_horizon_are_horizon_only(self):
        first = record(run_datetime="2026-01-01T00:00:00Z", forecast_datetime="2026-01-01T06:00:00Z")
        second = record(run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T06:00:00Z")
        result = pvca.evaluate_pair_eligibility([first], [second])
        self.assertEqual(result["instante_validade"]["status"], "INCOMPATIVEL")
        self.assertEqual(result["horizonte"]["status"], "ELEGIVEL")
        self.assertEqual(result["status_par"], "PARCIALMENTE_ELEGIVEL")

    def test_unmapped_source_alias_is_indeterminate(self):
        result = pvca.evaluate_pair_eligibility([record(source="api-name")], [record(source="api_name")])
        self.assertEqual(result["horizonte"]["status"], "INDETERMINADO")
        self.assertIn("ORIGEM_DIVERGENTE_SEM_MAPEAMENTO_DOCUMENTADO", result["conflitos_de_metadados"])

    def test_missing_value_makes_value_alignment_partial(self):
        first = record()
        second = record(run_datetime="2025-12-31T00:00:00Z", value=None, value_status="MISSING")
        result = pvca.evaluate_pair_eligibility([first], [second])
        self.assertEqual(result["instante_validade"]["status"], "PARCIALMENTE_ELEGIVEL")
        self.assertIn("VALORES_AUSENTES_NAS_CORRESPONDENCIAS", result["instante_validade"]["motivos"])

    def test_unresolved_naive_timestamp_blocks_alignment(self):
        first = record(run_datetime="2026-01-01T00:00", forecast_datetime="2026-01-01T00:00", timezone="")
        result = pvca.evaluate_pair_eligibility([first], [record()])
        self.assertEqual(result["instante_validade"]["status"], "INDETERMINADO")
        self.assertTrue(result["instante_validade"]["timestamps_nao_resolvidos"])

    def test_duplicate_alignment_key_is_indeterminate(self):
        first = record()
        second = record(run_datetime="2026-02-01T00:00:00Z")
        result = pvca.evaluate_pair_eligibility([first, first], [second])
        self.assertEqual(result["horizonte"]["status"], "INDETERMINADO")
        self.assertGreater(result["horizonte"]["chaves_duplicadas"], 0)

    def test_incomplete_provenance_is_indeterminate(self):
        result = pvca.evaluate_pair_eligibility([record(source=None)], [record()])
        self.assertEqual(result["horizonte"]["status"], "INDETERMINADO")
        self.assertTrue(result["horizonte"]["campos_ausentes"])

    def test_partial_variable_coverage_is_partial_not_promoted(self):
        first = [record(variable="cape"), record(variable="temperature_2m", unit="C")]
        second = [record(run_datetime="2026-02-01T00:00:00Z", forecast_datetime="2026-02-01T00:00:00Z", variable="cape")]
        result = pvca.evaluate_pair_eligibility(first, second)
        self.assertEqual(result["horizonte"]["status"], "PARCIALMENTE_ELEGIVEL")
        self.assertLess(result["horizonte"]["cobertura_sobre_maior_lado"], 1)

    def test_integration_attaches_pair_eligibility_without_claiming_scientific_equivalence(self):
        result = pvca.compare_phases({"P9": [record()], "P10": [record()], "P11": [record()]}, {})
        self.assertIn("elegibilidade", result["pares"][0])
        self.assertEqual(result["conclusao"], "INCONCLUSIVA_QUANTO_A_EQUIVALENCIA_CIENTIFICA")
        self.assertIn("BLOQUEADA", result["pares"][0]["elegibilidade"]["conclusao_cientifica"])

    def test_missing_and_hash_divergent_inputs_are_explicit(self):
        base = FIXTURES
        paths = {name: base / name for name in ("resultado_estabilidade_v2.json", "conciliacao_temporal_v3.json", "staging_p9_resultado.json", "P10_staging.json", "P11_staging.json")}

        def fake_read(path):
            if path.name == "resultado_estabilidade_v2.json":
                return {}, {"status": "LIDO", "path": str(path), "sha256": "0" * 64}
            if path.name == "conciliacao_temporal_v3.json":
                return None, {"status": "AUSENTE", "path": str(path)}
            if path.name == "staging_p9_resultado.json":
                return {"total_registros": 1, "arquivo_origem": "missing.json", "sha256_origem": "x"}, {"status": "LIDO", "path": str(path), "sha256": "1" * 64}
            if path.name == "P10_staging.json":
                return [record()], {"status": "LIDO", "path": str(path), "sha256": "2" * 64}
            if path.name == "P11_staging.json":
                return None, {"status": "AUSENTE", "path": str(path)}
            return None, {"status": "AUSENTE", "path": str(path)}

        with patch.object(pvca, "read_json", side_effect=fake_read):
            report = pvca.build_report(paths, "2026-01-01T00:00:00+00:00")
        self.assertEqual(report["entradas"]["resultado_estabilidade_v2.json"]["integridade_hash_historico"], "DIVERGENTE")
        self.assertEqual(report["entradas"]["P11_staging.json"]["status"], "AUSENTE")

    def test_deterministic_except_generation_time(self):
        rows = [record()]
        p9 = {"protocol": "test", "record_count": 1, "records": rows}
        summary = {"total_registros": 1, "arquivo_origem": "synthetic_p9.json", "sha256_origem": "f" * 64}
        payload_by_name = {
            "synthetic_p9.json": p9,
            "P10_staging.json": rows,
            "P11_staging.json": rows,
            "staging_p9_resultado.json": summary,
            "resultado_estabilidade_v2.json": {},
            "conciliacao_temporal_v3.json": {},
        }

        def fake_read(path):
            payload = payload_by_name.get(path.name)
            if payload is None:
                return None, {"status": "AUSENTE", "path": str(path)}
            encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
            return payload, {"status": "LIDO", "path": str(path), "sha256": hashlib.sha256(encoded).hexdigest(), "bytes": len(encoded)}

        paths = {name: FIXTURES / name for name in payload_by_name if name != "synthetic_p9.json"}
        fixed_time = "2026-01-01T00:00:00+00:00"
        with patch.object(pvca, "read_json", side_effect=fake_read):
            one = pvca.build_report(paths, fixed_time)
            two = pvca.build_report(paths, fixed_time)
        self.assertEqual(pvca.serialize_report(one), pvca.serialize_report(two))

    def test_existing_output_is_never_overwritten(self):
        out = FIXTURES / "p10_long_form_test_fixture.json"
        before = hashlib.sha256(out.read_bytes()).hexdigest()
        proc = subprocess.run(
            [sys.executable, str(Path(pvca.__file__)), "--base", str(FIXTURES), "--output", str(out)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), before)

    def test_inputs_are_read_only(self):
        path = FIXTURES / "p10_long_form_test_fixture.json"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        payload = json.loads(path.read_text(encoding="utf-8"))
        pvca.inspect_records("P10", payload)
        after = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
