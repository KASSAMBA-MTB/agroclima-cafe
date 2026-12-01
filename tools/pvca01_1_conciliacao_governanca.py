"""Auditoria experimental, somente leitura, dos pacotes PVCA-01.1 P9/P10/P11."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from numbers import Number
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research_outputs" / "PVCA-01.1"
SCHEMA = "pvca01_1_conciliacao_governanca.v8"
PRIMARY_EVIDENCE_REPORT = "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIAS_PRIMARIAS_P10_P11_20261128_190411.json"
PRIMARY_EVIDENCE_REPORT_SHA256 = "438f9ee2d6bf1cb07271d993c92389a28ff993bd15ec16169b153c42de178227"
PRIMARY_LINK_MANIFEST = "research_outputs/PVCA-01.1/MANIFESTO_VINCULACAO_RAW_STAGING_P10_P11_V1_20261128.json"
PRIMARY_LINK_MANIFEST_SHA256 = "f8ccdddb a455652f bf5148a8 2ff049d3 53445b82 9df56422 a6e4a972 742222b8".replace(" ", "")
P9_PRIMARY_RAW = "raw/g74_p0/p9_ecmwf_ifs025_20261003T0000_20261015T172716Z.json"
P9_CANONICAL_STAGING = "raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json"
OPEN_METEO_ECMWF_DOC = "https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single"
OPEN_METEO_SINGLE_RUNS_DOC = "https://open-meteo.com/en/docs/single-runs-api"
ARCHIVED_RUN_FILES = (
    "raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json",
    "raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json",
    "raw/g74_p0/p9_ecmwf_ifs025_20261003T0000_20261007T131010Z.json",
    P9_PRIMARY_RAW,
    "raw/g74_p0/p9_ecmwf_ifs_20260402T0000_20261015T172717Z.json",
    "raw/g74_p0/p9_ecmwf_ifs_20260415T0000_20261015T172718Z.json",
    "raw/g74_p0/p9_ecmwf_ifs_20261003T0000_20261015T172719Z.json",
)
TEMPORAL_OVERLAP_RAW = "raw/g74_p0/temporal_overlap_p10_ecmwf_ifs025_20260414T0000.json"
TEMPORAL_OVERLAP_RAW_SHA256 = "d288c55b2c5e939c6a4ae5b6ff240c0c2da0690111956250a1da45ddf65c5d5a"
TEMPORAL_OVERLAP_STAGING = "research_outputs/PVCA-01.1/P10/staging_temporal_overlap_20260414.json"
TEMPORAL_OVERLAP_STAGING_SHA256 = "620f018215cdb131197491b638081bc2fca9ca046b11c8d11efc8ff92f040e1f"
SUPPLEMENTAL_DECISION_PATH = "research_outputs/PVCA-01.1/decisoes_cientificas/DECISAO_ELEGIBILIDADE_P10_SUPLEMENTAR_P11.json"
SUPPLEMENTAL_DECISION_HASH_PATH = SUPPLEMENTAL_DECISION_PATH + ".sha256"
SPATIAL_TEMPORAL_V5 = "research_outputs/PVCA-01.1/RELATORIO_ELEGIBILIDADE_CIENTIFICA_P10_SUPLEMENTAR_P11_V5_20261128.json"
SPATIAL_TEMPORAL_V5_SHA256 = "320970dc4025a76f8e2147921a3cd39c5797e3212803def3ebb1c58486923239"
REQUIREMENT_STATES = {"COMPROVADO", "PENDENTE", "BLOQUEADO", "NAO_APLICAVEL"}
EVIDENCE_NATURES = {"OBSERVACAO", "INFERENCIA", "EVIDENCIA_DOCUMENTAL", "DECISAO_FORMAL"}
REQUIRED_REQUIREMENT_SCOPES = {
    "desenho_cientifico": ["PVCA-01.1"],
    "proveniencia": ["P9", "P10", "P11"],
    "espacialidade": ["P9", "P10", "P11"],
    "temporalidade": ["P9", "P10", "P11"],
    "variaveis_unidades_ausencias": ["P9", "P10", "P11"],
    "reavaliacao": ["P9/P10", "P9/P11", "P10/P11"],
}
ALLOWED_EVIDENCE_TYPES = {
    "desenho_cientifico": {"PROTOCOLO_CIENTIFICO", "DECISAO_CIENTIFICA"},
    "proveniencia": {"MANIFESTO_AQUISICAO", "RESPOSTA_ORIGEM", "REGISTRO_PROVENIENCIA", "DADOS_STAGING"},
    "espacialidade": {"METADADOS_ESPACIAIS", "GRADE_ORIGEM"},
    "temporalidade": {"METADADOS_TEMPORAIS", "DADOS_STAGING"},
    "variaveis_unidades_ausencias": {"DICIONARIO_VARIAVEIS", "DADOS_STAGING", "POLITICA_AUSENCIAS"},
    "reavaliacao": {"DECISAO_REAVALIACAO"},
}
EXPECTED = {
    "resultado_estabilidade_v2.json": "d3f552ca4e9cf98ad5a540e57be50188cbf3532f5adc69ec33878f87a84cd256",
    "conciliacao_temporal_v3.json": "2642cb3ff4a53a86db96bd660776d22250409fc08f3bf04030f9a6aa17c448ee",
    "conciliacao_governanca_v1.json": "3ee61b09dc24d569150543dcf79a635a2a1d4badea6f59e816ecd50a56e15c9c",
    "conciliacao_governanca_v2.json": "0038d33a9c437b22876f837513389f105c215bc63668a3dafab3608f5dbf4045",
    "conciliacao_governanca_v3.json": "e5ec888510fcf159e156404e0945df7a8fe164e1ebcd8dda7a06227ae92db776",
    "conciliacao_governanca_v4.json": "d8e1a48e5fc12625a2310d8298fd026339e4c4c0c0d2b18202329e15905746cc",
    "conciliacao_governanca_v5.json": "f75642bcdfcb67dac4bee97a2c1dd81313dea686aeaf81fd7c6cc6778132eeb0",
    "conciliacao_governanca_v6.json": "beaa67e3e3af737182a8b1b574e5174fc79438379e764b590b6ed5a0e8a10d7f",
    "conciliacao_governanca_v7.json": "cca7ea64833708f6d17df453a6e9be6bbac40e9b046e0373f31b5e2b72138922",
}
ROW_FIELDS = {
    "source", "model", "run_datetime", "forecast_datetime", "latitude",
    "longitude", "timezone", "cell_selection", "variable", "unit",
    "value", "value_status",
}
IDENTITY_FIELDS = (
    "source", "model", "run_datetime", "latitude", "longitude",
    "forecast_datetime", "variable",
)
COMPARABILITY_FIELDS = (
    "source", "model", "latitude", "longitude", "cell_selection",
    "variable", "unit", "run_datetime", "forecast_datetime", "timezone",
)
UTC = timezone.utc
LOCAL_ZONE = ZoneInfo("America/Sao_Paulo")


class ArtifactError(ValueError):
    pass


def requirement_contract_from_protocol(protocol: dict[str, Any], evidence_catalog: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Adapt the frozen scientific requirements to a machine-checkable gate.

    Statements in the protocol remain declarations; they are never converted to
    proof merely because a source file or a populated metadata field exists.
    """
    preserved = protocol.get("protocolo_v1_preservado", {})
    matrix = preserved.get("matriz_de_requisitos", [])
    if not isinstance(matrix, list) or not matrix:
        raise ArtifactError("Matriz de requisitos ausente ou inválida")
    dependencies = {
        "desenho_cientifico": [],
        "proveniencia": ["desenho_cientifico"],
        "espacialidade": ["desenho_cientifico", "proveniencia"],
        "temporalidade": ["desenho_cientifico", "proveniencia"],
        "variaveis_unidades_ausencias": ["desenho_cientifico"],
        "reavaliacao": ["desenho_cientifico", "proveniencia", "espacialidade", "temporalidade", "variaveis_unidades_ausencias"],
    }
    contracts = []
    for item in matrix:
        requirement_id = item.get("id")
        if not requirement_id:
            raise ArtifactError("Requisito sem identificador")
        contracts.append({
            "id": requirement_id,
            "descricao": item.get("requisito", ""),
            "obrigatorio": True,
            "dependencias": dependencies.get(requirement_id, []),
            "escopo_requerido": REQUIRED_REQUIREMENT_SCOPES.get(requirement_id, ["PVCA-01.1"]),
            "evidencia_disponivel_declarada": item.get("evidencia_comprovada", []),
            "evidencia_ausente": item.get("lacuna", []),
            "origens_documentais_declaradas": [
                {"arquivo": source["arquivo"], "sha256": source["sha256_declarado"]}
                for source in (evidence_catalog or [])
                if requirement_id in source.get("requisitos_associados", []) and source.get("sha256_declarado")
            ] if evidence_catalog is not None else preserved.get("referencias_documentais", []),
            "evidencias_observadas": [
                source for source in (evidence_catalog or [])
                if requirement_id in source.get("requisitos_associados", [])
            ],
            "estado_solicitado": "PENDENTE",
            "justificativa": "O protocolo lista evidências e lacunas; não contém prova de atendimento nem validação responsável para este requisito.",
            "criterio_verificavel": item.get("condicao_documental_de_atendimento", ""),
            "evidencias_de_atendimento": [],
            "decisao_responsavel": None,
        })
    return contracts


def build_requirement_evidence_catalog(protocol: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
    """Inventory the frozen protocol sources and their explicit requirement scope.

    Dataset profiles are observations from the local JSON files. They do not
    establish external provenance, physical grid equivalence, or approval.
    """
    preserved = protocol.get("protocolo_v1_preservado", {})
    references = preserved.get("referencias_documentais", [])
    if not isinstance(references, list):
        raise ArtifactError("Referências documentais do protocolo inválidas")
    refs_by_path = {str(item.get("caminho", "")).replace("\\", "/"): item for item in references if isinstance(item, dict)}
    extras = [
        "research_outputs/PVCA-01.1/staging_p9_resultado.json",
        "research_outputs/PVCA-01.1/P10/staging_p10_resultado.json",
        "research_outputs/PVCA-01.1/P11/staging_p11_resultado.json",
        "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json",
        "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PARECER_CONSOLIDADO_ELEGIBILIDADE_V1_20261128_172107.json",
        "research_outputs/PVCA-01.1/avaliacao_elegibilidade/MARCO_ENCERRAMENTO_SANEAMENTO_V1_20261128_172014.json",
        "research_outputs/PVCA-01.1/RELATORIO_ETAPA_ELEGIBILIDADE_20261128_172444.json",
    ]
    paths = list(refs_by_path)
    paths.extend(path for path in extras if path not in refs_by_path)
    requirement_patterns = {
        "desenho_cientifico": ("PROTOCOLO_REQUISITOS", "PARECER_ELEGIBILIDADE", "PARECER_CONSOLIDADO", "MARCO_CONGELAMENTO_PARECER"),
        "proveniencia": ("regression_ecmwf", "staging_p", "staging_p9", "conciliacao_governanca", "marco_congelamento_experimental", "MARCO_MODO_C"),
        "espacialidade": ("regression_ecmwf", "staging_p", "staging_p9", "caso_analitico", "caracterizacao_individual", "conciliacao_governanca"),
        "temporalidade": ("regression_ecmwf", "staging_p", "staging_p9", "caso_analitico", "conciliacao_governanca", "verificacao_temporal"),
        "variaveis_unidades_ausencias": ("regression_ecmwf", "staging_p", "staging_p9", "caso_analitico", "caracterizacao_individual", "matriz_qualidade"),
        "reavaliacao": ("PARECER_ELEGIBILIDADE", "PARECER_CONSOLIDADO", "conciliacao_governanca_v8", "PROTOCOLO_REQUISITOS", "RELATORIO_ETAPA"),
    }
    catalog: list[dict[str, Any]] = []
    for relative in paths:
        normalized = relative.replace("\\", "/")
        reference = refs_by_path.get(normalized, {})
        expected = reference.get("sha256")
        path = (repo_root / normalized).resolve()
        try:
            path.relative_to(repo_root.resolve())
        except ValueError:
            catalog.append({"arquivo": normalized, "sha256_declarado": expected, "sha256_observado": None,
                            "integridade": "CAMINHO_FORA_DO_REPOSITORIO", "tipo": "REFERENCIA_DOCUMENTAL",
                            "natureza": "EVIDENCIA_DOCUMENTAL",
                            "escopo": "INDETERMINADO", "requisitos_associados": [], "observacoes": {}})
            continue
        if not path.is_file():
            catalog.append({"arquivo": normalized, "sha256_declarado": expected, "sha256_observado": None,
                            "integridade": "AUSENTE", "tipo": "ARQUIVO_REFERENCIADO", "escopo": "INDETERMINADO",
                            "natureza": "EVIDENCIA_DOCUMENTAL",
                            "requisitos_associados": [], "observacoes": {}})
            continue
        observed_hash = sha256_file(path)
        integrity = "CONFERE" if expected and observed_hash.lower() == expected.lower() else (
            "DIVERGENTE" if expected else "OBSERVADO_SEM_HASH_DECLARADO")
        lower = normalized.lower()
        phase = "P9" if "regression_ecmwf" in lower or "staging_p9" in lower or "caso_analitico_p9" in lower else (
            "P10" if "/p10/" in lower else "P11" if "/p11/" in lower else None)
        associated = [rid for rid, patterns in requirement_patterns.items()
                      if any(pattern.lower() in lower for pattern in patterns)]
        if not associated and "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2" in normalized:
            associated = list(requirement_patterns)
        if "conciliacao_governanca_v8" in lower:
            kind = "RECONCILIACAO_PAREADA"
        elif "staging" in lower or "regression_ecmwf" in lower:
            kind = "DADOS_STAGING_OU_ORIGEM"
        elif "caso_analitico" in lower:
            kind = "CASO_ANALITICO_DERIVADO"
        elif "caracterizacao" in lower or "matriz_qualidade" in lower:
            kind = "CARACTERIZACAO_ESTRUTURAL"
        elif "parecer" in lower:
            kind = "DECISAO_DOCUMENTAL_OU_CIENTIFICA"
        elif "protocolo" in lower:
            kind = "PROTOCOLO_DE_REQUISITOS"
        elif "marco" in lower:
            kind = "MARCO_DE_GOVERNANCA"
        else:
            kind = "ARTEFATO_DOCUMENTAL"
        nature = {
            "DADOS_STAGING_OU_ORIGEM": "OBSERVACAO",
            "CARACTERIZACAO_ESTRUTURAL": "OBSERVACAO",
            "CASO_ANALITICO_DERIVADO": "INFERENCIA",
            "RECONCILIACAO_PAREADA": "INFERENCIA",
            "DECISAO_DOCUMENTAL_OU_CIENTIFICA": "DECISAO_FORMAL",
        }.get(kind, "EVIDENCIA_DOCUMENTAL")
        observed: dict[str, Any] = {"raiz_json": None, "campos_topo": [], "perfil_registros": None}
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            observed["raiz_json"] = "lista" if isinstance(payload, list) else "objeto" if isinstance(payload, dict) else type(payload).__name__
            observed["campos_topo"] = sorted(payload.keys()) if isinstance(payload, dict) else []
            if phase:
                rows, adapter = _records(phase, payload)
                if rows is not None:
                    profile = inspect_records(phase, rows)
                    valid_rows = [row for row in rows if isinstance(row, dict)]
                    observed["perfil_registros"] = {
                        "adaptador": adapter.get("status"),
                        "status_inspecao": profile.get("status"),
                        "registros": profile.get("registros"),
                        "campos_observados": profile.get("campos_observados"),
                        "variaveis_e_contagens": profile.get("variaveis"),
                        "unidades_declaradas_por_variavel": profile.get("unidades_por_variavel"),
                        "unidades_com_texto_corrompido": profile.get("unidades_com_texto_corrompido"),
                        "horizontes_observados": profile.get("horizontes_horas"),
                        "timestamps_observados": profile.get("timestamps"),
                        "coordenadas_armazenadas": sorted({(row.get("latitude"), row.get("longitude")) for row in valid_rows}, key=str),
                        "fontes_declaradas": sorted({str(row.get("source")) for row in valid_rows if row.get("source") is not None}),
                        "modelos_declarados": sorted({str(row.get("model")) for row in valid_rows if row.get("model") is not None}),
                        "selecoes_celula_declaradas": sorted({str(row.get("cell_selection")) for row in valid_rows if row.get("cell_selection") is not None}),
                        "metadados_espaciais_observados": {
                            field: sorted({str(row[field]) for row in valid_rows if row.get(field) is not None})
                            for field in ("crs", "coordinate_reference_system", "resolution", "grid_resolution", "cell_id", "cell_index", "coordinate_transform")
                        },
                        "campos_espaciais_ausentes_no_esquema": [field for field in ("crs", "resolution", "cell_id", "cell_index", "coordinate_transform")
                            if field not in set(profile.get("campos_observados", []))],
                        "campos_temporais_observados": [field for field in ("run_datetime", "forecast_datetime", "timezone", "validity_start", "validity_end")
                            if field in set(profile.get("campos_observados", []))],
                        "campos_temporais_ausentes_no_esquema": [field for field in ("timezone", "validity_start", "validity_end")
                            if field not in set(profile.get("campos_observados", []))],
                        "valores_ausentes_por_variavel": dict(Counter(str(row.get("variable")) for row in valid_rows
                            if row.get("value") is None or str(row.get("value_status", "")).upper() == "MISSING")),
                    }
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            observed["erro_leitura"] = type(exc).__name__
        catalog.append({"arquivo": normalized, "sha256_declarado": expected, "sha256_observado": observed_hash,
                        "integridade": integrity, "tipo": kind, "natureza": nature,
                        "escopo": phase or "P9_P10_P11_OU_GOVERNANCA",
                        "requisitos_associados": associated, "observacoes": observed})
    return catalog


def evaluate_observed_pairs(catalog: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:
    """Evaluate frozen pairs and expose the scientific dimensions behind each gate."""
    inputs = {
        "P9": "raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json",
        "P10": "research_outputs/PVCA-01.1/P10/staging_p10.json",
        "P11": "research_outputs/PVCA-01.1/P11/staging_p11.json",
    }
    acquisition_artifacts = {
        "P9": ["research_outputs/PVCA-01.1/staging_p9_resultado.json", "tools/g74_p0_probe.py"],
        "P10": ["research_outputs/PVCA-01.1/P10/staging_p10_resultado.json", "tools/pvca01_1_gerar_p10.py"],
        "P11": ["research_outputs/PVCA-01.1/P11/staging_p11_resultado.json"],
    }
    by_path = {item["arquivo"]: item for item in catalog}
    rows_by_phase: dict[str, list[dict[str, Any]] | None] = {}
    phase_evidence: dict[str, dict[str, Any]] = {}
    for phase, relative in inputs.items():
        inventory = by_path.get(relative)
        if not inventory or inventory["integridade"] != "CONFERE":
            rows_by_phase[phase] = None
            phase_evidence[phase] = {"arquivo": relative, "sha256": None,
                "integridade": inventory.get("integridade") if inventory else "NAO_CATALOGADO",
                "perfil": None}
            continue
        payload, _ = read_json(repo_root / relative)
        rows, _ = _records(phase, payload)
        rows_by_phase[phase] = rows
        source_record = next((item for item in catalog if item.get("arquivo") == relative), {})
        valid_rows = [row for row in rows or [] if isinstance(row, dict)]
        variables: dict[str, dict[str, Any]] = {}
        for row in valid_rows:
            variable = str(row.get("variable"))
            item = variables.setdefault(variable, {"registros": 0, "valores_numericos": 0,
                "valores_ausentes": 0, "unidades": set()})
            item["registros"] += 1
            item["valores_numericos"] += int(_is_number(row.get("value")))
            item["valores_ausentes"] += int(row.get("value") is None or str(row.get("value_status", "")).upper() == "MISSING")
            if row.get("unit") is not None:
                item["unidades"].add(str(row["unit"]))
        for item in variables.values():
            item["unidades"] = sorted(item["unidades"])
        utc_validities = sorted({info["utc"] for row in valid_rows
            if (info := timestamp_info(row.get("forecast_datetime"), row.get("timezone"))).get("utc")})
        spatial_fields = ("crs", "coordinate_reference_system", "resolution", "grid_resolution",
                          "cell_id", "cell_index", "coordinate_transform")
        spatial_metadata = {field: sorted({str(row[field]) for row in valid_rows if row.get(field) is not None})
                            for field in spatial_fields}
        phase_evidence[phase] = {
            "arquivo": relative, "sha256": source_record.get("sha256_observado"),
            "integridade": source_record.get("integridade"),
            "artefatos_de_aquisicao": [{"arquivo": path.as_posix(),
                "sha256": sha256_file(repo_root / path) if (repo_root / path).is_file() else None,
                "disponibilidade": "PRESENTE" if (repo_root / path).is_file() else "AUSENTE"}
                for path in map(Path, acquisition_artifacts[phase])],
            "perfil": {
                "registros": len(valid_rows), "variaveis": variables,
                "execucoes_utc": sorted({info["utc"] for row in valid_rows
                    if (info := timestamp_info(row.get("run_datetime"), row.get("timezone"))).get("utc")}),
                "validade_utc": {"inicio": utc_validities[0] if utc_validities else None,
                                 "fim": utc_validities[-1] if utc_validities else None,
                                 "instantes_distintos": len(utc_validities)},
                "coordenadas_observadas": sorted({(row.get("latitude"), row.get("longitude")) for row in valid_rows}, key=str),
                "cell_selection_observadas": sorted({str(row.get("cell_selection")) for row in valid_rows if row.get("cell_selection") is not None}),
                "metadados_espaciais_observados": spatial_metadata,
                "metadados_espaciais_ausentes": [field for field, values in spatial_metadata.items() if not values],
                "origens_declaradas": sorted({str(row.get("source")) for row in valid_rows if row.get("source") is not None}),
                "modelos_declarados": sorted({str(row.get("model")) for row in valid_rows if row.get("model") is not None}),
            },
        }
    pairs = []
    for left, right in (("P9", "P10"), ("P9", "P11"), ("P10", "P11")):
        result = evaluate_pair_eligibility(rows_by_phase[left], rows_by_phase[right])
        left_profile, right_profile = (phase_evidence[phase].get("perfil") or {} for phase in (left, right))
        left_coords, right_coords = set(left_profile.get("coordenadas_observadas", [])), set(right_profile.get("coordenadas_observadas", []))
        spatial_missing = sorted(set(left_profile.get("metadados_espaciais_ausentes", []))
                                 | set(right_profile.get("metadados_espaciais_ausentes", [])))
        # Coordinate literals alone cannot establish a common CRS/grid or a physical
        # mismatch; when georeferencing metadata is absent, physical equivalence stays unknown.
        spatial_status = "INDETERMINADO" if spatial_missing else (
            "INCOMPATIVEL" if left_coords and right_coords and left_coords.isdisjoint(right_coords)
            else "COMPATIVEL_COMPROVADO")
        left_window, right_window = left_profile.get("validade_utc", {}), right_profile.get("validade_utc", {})
        try:
            overlaps = (datetime.fromisoformat(left_window["inicio"]) <= datetime.fromisoformat(right_window["fim"])
                and datetime.fromisoformat(right_window["inicio"]) <= datetime.fromisoformat(left_window["fim"]))
        except (KeyError, TypeError, ValueError):
            overlaps = None
        temporal_status = "INDETERMINADO" if overlaps is None else "SEM_JANELA_COMUM" if not overlaps else "SOBREPOSICAO_A_VALIDAR_POR_INSTANTE"
        missing_scientific_proofs = []
        if spatial_missing:
            missing_scientific_proofs.append("CRS_RESOLUCAO_IDENTIDADE_CELULA_E_TRANSFORMACAO_ESPACIAL")
        if overlaps is False:
            missing_scientific_proofs.append("JANELA_DE_VALIDADE_COMUM")
        if set(left_profile.get("origens_declaradas", [])) != set(right_profile.get("origens_declaradas", [])):
            missing_scientific_proofs.append("MAPEAMENTO_DOCUMENTADO_DA_ORIGEM_PARA_P11")
        if not left_profile or not right_profile:
            missing_scientific_proofs.append("ARTEFATO_DE_DADOS_INTEGRO_PARA_AMBOS_OS_LADOS")
        pairs.append({"par": f"{left}/{right}", "status_tecnico": result.get("status_par"),
                      "detalhes": result, "decisao_cientifica": "NAO_APTO",
                      "dimensoes_cientificas": {"espacialidade": {"status": spatial_status,
                          "coordenadas_observadas_iguais": bool(left_coords & right_coords),
                          "coordenadas_sao_prova_de_equivalencia": False,
                          "metadados_ausentes": spatial_missing},
                          "temporalidade": {"status": temporal_status, "janela_comum": overlaps,
                              "janela_primeiro": left_window, "janela_segundo": right_window},
                          "provas_pendentes": missing_scientific_proofs},
                      "fontes": [phase_evidence[left], phase_evidence[right]],
                      "metricas_comparativas": "NAO_CALCULADAS"})
    return {"fontes_por_fase": phase_evidence, "pares": pairs, "elegibilidade_global": "NENHUM_PAR_APTO",
            "homologacao": False, "autorizacao_operacional": False,
            "aquisicao_primaria_P10_P11": inspect_primary_acquisition_pair(repo_root)}


def classify_evidence_equivalence(left: dict[str, Any], right: dict[str, Any],
                                  required_fields: tuple[str, ...] | list[str], *,
                                  linked_to_primary_artifacts: bool) -> dict[str, Any]:
    """Distinguish absent proof, observed contradiction, and linked equivalence.

    Equal strings or coordinates are not proof on their own: equivalence also
    requires an explicit link to primary artifacts. A confirmed difference in
    comparable, populated fields is reported as incompatibility.
    """
    missing = [field for field in required_fields
               if left.get(field) is None or right.get(field) is None
               or (isinstance(left.get(field), str) and not left[field].strip())
               or (isinstance(right.get(field), str) and not right[field].strip())]
    if missing:
        return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": missing,
                "campos_divergentes": [], "vinculo_primario": linked_to_primary_artifacts}
    differences = [{"campo": field, "primeiro": left[field], "segundo": right[field]}
                   for field in required_fields if left[field] != right[field]]
    if differences:
        return {"status": "INCOMPATIBILIDADE_COMPROVADA", "campos_ausentes": [],
                "campos_divergentes": differences, "vinculo_primario": linked_to_primary_artifacts}
    if not linked_to_primary_artifacts:
        return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": [],
                "campos_divergentes": [], "vinculo_primario": False,
                "motivo": "METADADOS_IGUAIS_SEM_VINCULO_A_ARTEFATOS_PRIMARIOS"}
    return {"status": "EQUIVALENCIA_COMPROVADA", "campos_ausentes": [],
            "campos_divergentes": [], "vinculo_primario": True}


SPATIAL_IDENTITY_CONTRACT = {
    "crs": ("crs", "coordinate_reference_system"),
    "resolution": ("resolution", "grid_resolution"),
    "cell_identity": ("cell_id", "grid_cell_id", "cell_index"),
    "authoritative_equivalent": ("authoritative_grid_cell_id", "authoritative_spatial_reference",
                                 "provider_grid_cell_id"),
}


SPATIAL_ITEM_STATES = {"COMPROVADO", "PARCIALMENTE_COMPROVADO", "DECLARADO_NAO_VERIFICADO",
                       "NAO_LOCALIZADO", "CONTRADITORIO"}


def classify_spatial_item(field: str, value: Any, *, primary_evidence_linked: bool,
                          evidence_kind: str = "PRIMARY_RECORD", contradictory: bool = False,
                          evidence: list[dict[str, Any]] | None = None,
                          justification: str | None = None) -> dict[str, Any]:
    """Classify one spatial assertion without treating a declaration as cell identity."""
    if contradictory:
        status = "CONTRADITORIO"
    elif value is None or value == "":
        status = "NAO_LOCALIZADO"
    elif not primary_evidence_linked:
        status = "DECLARADO_NAO_VERIFICADO" if evidence_kind in {"DECLARATION", "STAGING"} else "PARCIALMENTE_COMPROVADO"
    elif evidence_kind == "DOCUMENTED_SEMANTICS":
        status = "COMPROVADO"
    elif evidence_kind == "INTERPRETATION":
        status = "PARCIALMENTE_COMPROVADO"
    else:
        status = "COMPROVADO"
    return {"status": status, "value": value, "evidence_kind": evidence_kind,
            "primary_evidence_linked": primary_evidence_linked,
            "evidence": evidence or [], "justification": justification}


def classify_spatial_source_match(raw_metadata: dict[str, Any], staging_metadata: dict[str, Any], *,
                                  primary_evidence_linked: bool) -> dict[str, Any]:
    """Cross-check fields shared by a primary response and its staging rows."""
    fields = ("latitude", "longitude", "model", "cell_selection")
    missing, differences = [], []
    for field in fields:
        raw_value, staged_value = raw_metadata.get(field), staging_metadata.get(field)
        if raw_value is None or staged_value is None:
            missing.append(field)
        elif raw_value != staged_value:
            differences.append({"field": field, "raw": raw_value, "staging": staged_value})
    if differences:
        return {"status": "CONTRADITORIO", "divergencias": differences,
                "campos_ausentes": missing, "primary_evidence_linked": primary_evidence_linked}
    if missing:
        return {"status": "DECLARADO_NAO_VERIFICADO" if not primary_evidence_linked else "NAO_LOCALIZADO",
                "divergencias": [], "campos_ausentes": missing,
                "primary_evidence_linked": primary_evidence_linked}
    if not primary_evidence_linked:
        return {"status": "DECLARADO_NAO_VERIFICADO", "divergencias": [],
                "campos_ausentes": [], "primary_evidence_linked": False}
    return {"status": "COMPROVADO", "divergencias": [], "campos_ausentes": [],
            "primary_evidence_linked": True}


def evaluate_spatial_identity_contract(left: dict[str, Any], right: dict[str, Any], *,
                                       primary_evidence_linked: bool) -> dict[str, Any]:
    """Require linked CRS+resolution+cell identity or a declared authoritative equivalent."""
    def first_value(item: dict[str, Any], names: tuple[str, ...]) -> tuple[str | None, Any]:
        for name in names:
            value = item.get(name)
            if value is not None and not (isinstance(value, str) and not value.strip()):
                return name, value
        return None, None

    left_authority = first_value(left, SPATIAL_IDENTITY_CONTRACT["authoritative_equivalent"])
    right_authority = first_value(right, SPATIAL_IDENTITY_CONTRACT["authoritative_equivalent"])
    if left_authority[1] is not None or right_authority[1] is not None:
        if left_authority[1] is None or right_authority[1] is None:
            return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": ["identificador_autoritativo_equivalente"],
                    "campos_divergentes": [], "vinculo_primario": primary_evidence_linked}
        if left_authority[1] != right_authority[1]:
            return {"status": "INCOMPATIBILIDADE_COMPROVADA", "campos_ausentes": [],
                    "campos_divergentes": [{"campo": "identificador_autoritativo_equivalente",
                        "primeiro": left_authority[1], "segundo": right_authority[1]}],
                    "vinculo_primario": primary_evidence_linked}
        if not primary_evidence_linked:
            return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": [],
                    "campos_divergentes": [], "vinculo_primario": False}
        return {"status": "EQUIVALENCIA_COMPROVADA", "base": "IDENTIFICADOR_AUTORITATIVO_EQUIVALENTE",
                "campos_ausentes": [], "campos_divergentes": [], "vinculo_primario": True}

    resolved: dict[str, tuple[Any, Any]] = {}
    missing = []
    for canonical in ("crs", "resolution", "cell_identity"):
        left_value = first_value(left, SPATIAL_IDENTITY_CONTRACT[canonical])[1]
        right_value = first_value(right, SPATIAL_IDENTITY_CONTRACT[canonical])[1]
        if left_value is None or right_value is None:
            missing.append(canonical)
        else:
            resolved[canonical] = left_value, right_value
    differences = [{"campo": key, "primeiro": values[0], "segundo": values[1]}
                   for key, values in resolved.items() if values[0] != values[1]]
    if differences:
        return {"status": "INCOMPATIBILIDADE_COMPROVADA", "campos_ausentes": [],
                "campos_divergentes": differences, "vinculo_primario": primary_evidence_linked}
    if missing:
        return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": missing,
                "campos_divergentes": [], "vinculo_primario": primary_evidence_linked}
    if not primary_evidence_linked:
        return {"status": "AUSENCIA_DE_EVIDENCIA", "campos_ausentes": [],
                "campos_divergentes": [], "vinculo_primario": False}
    return {"status": "EQUIVALENCIA_COMPROVADA", "base": "CRS_RESOLUCAO_IDENTIDADE_CELULA",
            "campos_ausentes": [], "campos_divergentes": [], "vinculo_primario": True}


def evaluate_common_validity(left_instants: list[str] | None,
                             right_instants: list[str] | None) -> dict[str, Any]:
    """Classify actual common valid instants without inferring permanent model incompatibility."""
    if not left_instants or not right_instants:
        return {"status": "INDETERMINADO", "instantes_comuns": [],
                "motivo": "INSTANTES_DE_VALIDADE_AUSENTES"}
    def normalize(values: list[str]) -> set[str]:
        result = set()
        for value in values:
            info = timestamp_info(value, "UTC")
            if info.get("utc"):
                result.add(info["utc"])
        return result
    left, right = normalize(left_instants), normalize(right_instants)
    if not left or not right:
        return {"status": "INDETERMINADO", "instantes_comuns": [],
                "motivo": "INSTANTES_DE_VALIDADE_INVALIDOS"}
    common = sorted(left & right)
    if not common:
        return {"status": "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS", "instantes_comuns": [],
                "escopo": "janelas registradas; não indica incompatibilidade permanente entre modelos"}
    status = "SOBREPOSICAO_TOTAL" if left == right else "SOBREPOSICAO_PARCIAL"
    return {"status": status, "instantes_comuns": common,
            "janela_comum_utc": [common[0], common[-1]]}


def evaluate_pair_scientific_eligibility(requirements: dict[str, str]) -> dict[str, Any]:
    """Deny scientific eligibility unless every required dimension is positively proven."""
    required = ("integridade_correspondencia", "origem_declarada", "origem_vinculada_externamente",
                "localizacao_reportada", "identidade_fisica_celula", "validade_temporal_comum")
    proven_states = {"COMPROVADO", "EQUIVALENCIA_COMPROVADA", "SOBREPOSICAO_PARCIAL", "SOBREPOSICAO_TOTAL"}
    pending = [key for key in required if requirements.get(key) not in proven_states]
    return {"status": "ELEGIVEL" if not pending else "INELEGIVEL",
            "requisitos_obrigatorios": list(required), "requisitos_pendentes_ou_nao_comprovados": pending,
            "metricas_permitidas": not pending}


def _raw_validity_index(raw_document: dict[str, Any]) -> list[str]:
    payload = raw_document.get("payload", {})
    timezone_name = payload.get("timezone")
    times = payload.get("hourly", {}).get("time", [])
    resolved = [timestamp_info(value, timezone_name).get("utc") for value in times]
    return sorted(value for value in resolved if value)


def _raw_stage_content_match(raw_document: dict[str, Any], stage_rows: list[dict[str, Any]]) -> dict[str, Any]:
    payload = raw_document.get("payload", {})
    hourly, units = payload.get("hourly", {}), payload.get("hourly_units", {})
    timezone_name = payload.get("timezone")
    indexed = {}
    duplicate_keys = 0
    for row in stage_rows:
        timestamp = timestamp_info(row.get("forecast_datetime"), row.get("timezone")).get("utc")
        key = (timestamp, row.get("variable"))
        if timestamp is None or key in indexed:
            duplicate_keys += 1
        indexed[key] = row
    mismatches = []
    expected_count = 0
    for variable, values in hourly.items():
        if variable == "time" or not isinstance(values, list):
            continue
        unit = units.get(variable)
        for instant, value in zip(hourly.get("time", []), values):
            expected_count += 1
            utc = timestamp_info(instant, timezone_name).get("utc")
            row = indexed.get((utc, variable))
            expected_status = "MISSING" if value is None else "NUMERIC"
            if (row is None or row.get("value") != value or row.get("unit") != unit
                    or row.get("value_status") != expected_status):
                if len(mismatches) < 20:
                    mismatches.append({"forecast_datetime_utc": utc, "variable": variable})
    matched = expected_count - len(mismatches)
    return {"status": "EQUIVALENCIA_COMPROVADA" if expected_count == len(indexed) == matched and not duplicate_keys
            else "INCOMPATIBILIDADE_COMPROVADA" if mismatches or duplicate_keys
            else "AUSENCIA_DE_EVIDENCIA", "registros_raw": expected_count,
            "registros_staging": len(stage_rows), "correspondencias_exatas": matched,
            "divergencias_amostra": mismatches, "chaves_duplicadas_staging": duplicate_keys,
            "normalizacao_temporal": f"UTC usando fuso {timezone_name!r} declarado no RAW"}


PRIMARY_PAIR_ARTIFACTS = {
    "P10": ("raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json",
            "research_outputs/PVCA-01.1/P10/staging_p10.json"),
    "P11": ("raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json",
            "research_outputs/PVCA-01.1/P11/staging_p11.json"),
}


def inspect_primary_acquisition_pair(repo_root: Path,
                                     definitions: dict[str, tuple[str, str]] | None = None) -> dict[str, Any]:
    """Reconcile archived primary API responses with the P10/P11 staging rows.

    Reads only local files and source code. It does not query the database or
    contact the API. The result distinguishes response location equivalence
    from the still undocumented physical grid-cell identity.
    """
    definitions = definitions or PRIMARY_PAIR_ARTIFACTS
    phases: dict[str, dict[str, Any]] = {}
    for phase, (raw_relative, stage_relative) in definitions.items():
        raw_path, stage_path = repo_root / raw_relative, repo_root / stage_relative
        if not raw_path.is_file() or not stage_path.is_file():
            phases[phase] = {"status": "AUSENCIA_DE_EVIDENCIA",
                "arquivos_ausentes": [name for name, path in ((raw_relative, raw_path), (stage_relative, stage_path)) if not path.is_file()]}
            continue
        try:
            raw_document = json.loads(raw_path.read_text(encoding="utf-8-sig"))
            stage_rows = json.loads(stage_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            phases[phase] = {"status": "AUSENCIA_DE_EVIDENCIA", "erro_leitura": type(exc).__name__}
            continue
        if not isinstance(raw_document, dict) or not isinstance(stage_rows, list):
            phases[phase] = {"status": "AUSENCIA_DE_EVIDENCIA", "erro_leitura": "CONTRATO_RAW_OU_STAGING_INVALIDO"}
            continue
        payload = raw_document.get("payload", {})
        request = raw_document.get("request", {})
        params = request.get("params", {}) if isinstance(request, dict) else {}
        raw_source = raw_document.get("source")
        if raw_source is None and isinstance(raw_document.get("protocol"), dict):
            raw_source = raw_document["protocol"].get("source")
        phases[phase] = {
            "status": "PRESENTE", "raw": {"arquivo": raw_relative, "sha256": sha256_file(raw_path),
                "http_status": raw_document.get("http_status"), "erro": raw_document.get("error"),
                "source_declarada": raw_source, "endpoint": request.get("endpoint", request.get("url")),
                "parametros": params, "run": raw_document.get("run", params.get("run")),
                "resposta": {field: payload.get(field) for field in
                    ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds", "timezone_abbreviation")},
                "validade_utc": _raw_validity_index(raw_document),
                "variaveis": sorted(key for key in payload.get("hourly", {}) if key != "time"),
                "unidades": payload.get("hourly_units", {})},
            "staging": {"arquivo": stage_relative, "sha256": sha256_file(stage_path),
                "origens_declaradas": sorted({str(row.get("source")) for row in stage_rows if isinstance(row, dict)}),
                "modelos_declarados": sorted({str(row.get("model")) for row in stage_rows if isinstance(row, dict)})},
            "conteudo_raw_versus_staging": _raw_stage_content_match(raw_document, stage_rows),
        }
        phases[phase]["status"] = "EVIDENCIA_PRIMARIA_CONFERIDA" if (
            phases[phase]["raw"]["http_status"] == 200 and phases[phase]["raw"]["erro"] in (None, False)
            and phases[phase]["conteudo_raw_versus_staging"]["status"] == "EQUIVALENCIA_COMPROVADA") else "EVIDENCIA_PRIMARIA_DIVERGENTE"

    if not all(phases.get(phase, {}).get("status") == "EVIDENCIA_PRIMARIA_CONFERIDA" for phase in ("P10", "P11")):
        return {"status": "AUSENCIA_DE_EVIDENCIA", "fases": phases,
                "elegibilidade_do_par": "INELEGIVEL", "metricas_comparativas": "NAO_CALCULADAS"}
    p10, p11 = phases["P10"]["raw"], phases["P11"]["raw"]
    invariant_fields = ("endpoint", "latitude", "longitude", "timezone", "cell_selection", "models", "hourly", "forecast_days")
    p10_params = {"endpoint": p10.get("endpoint"), **{field: p10["parametros"].get(field) for field in invariant_fields if field != "endpoint"}}
    p11_params = {"endpoint": p11.get("endpoint"), **{field: p11["parametros"].get(field) for field in invariant_fields if field != "endpoint"}}
    provenance = classify_evidence_equivalence(p10_params, p11_params, invariant_fields,
        linked_to_primary_artifacts=True)
    p10_response = {**p10["resposta"], "cell_selection": p10["parametros"].get("cell_selection"),
                    "model": p10["parametros"].get("models")}
    p11_response = {**p11["resposta"], "cell_selection": p11["parametros"].get("cell_selection"),
                    "model": p11["parametros"].get("models")}
    response_fields = ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds", "cell_selection", "model")
    location_equivalence = classify_evidence_equivalence(p10_response, p11_response, response_fields,
        linked_to_primary_artifacts=True)
    common_validities = sorted(set(p10["validade_utc"]) & set(p11["validade_utc"]))
    physical_grid = {"status": "AUSENCIA_DE_EVIDENCIA",
        "campos_ausentes": ["crs", "resolucao_da_grade", "identificador_da_celula", "metodo_de_selecao_da_celula"],
        "coordenadas_elevacao_e_cell_selection_equivalentes_na_resposta": location_equivalence["status"]}
    return {"status": "AVALIADO_COM_RAW_PRIMARIO", "fases": phases,
        "proveniencia": {**provenance, "run_P10": p10.get("run"), "run_P11": p11.get("run"),
            "datas_de_execucao_distintas_sao_esperadas": True,
            "conteudo_das_respostas_vinculado_aos_stagings_por_comparacao_exata": True},
        "espacialidade": {"localizacao_reportada_pela_api": location_equivalence,
            "identidade_fisica_da_grade": physical_grid,
            "conclusao": "LOCALIZACAO_REPORTADA_EQUIVALENTE; IDENTIDADE_DA_GRADE_NAO_COMPROVADA"},
        "temporalidade": {"status": "INCOMPATIBILIDADE_COMPROVADA" if not common_validities else "JANELA_COMUM_OBSERVADA",
            "instantes_validos_comuns": common_validities,
            "janela_P10_utc": [p10["validade_utc"][0], p10["validade_utc"][-1]],
            "janela_P11_utc": [p11["validade_utc"][0], p11["validade_utc"][-1]],
            "escopo_da_conclusao": "somente as janelas registradas; não implica incompatibilidade física permanente entre modelos"},
        "elegibilidade_do_par": "INELEGIVEL_NAS_JANELAS_REGISTRADAS",
        "metricas_comparativas": "NAO_CALCULADAS", "homologacao": False, "autorizacao_operacional": False}


def _primary_manifest_phase(phase: str, evidence: dict[str, Any],
                            expected: dict[str, Any] | None) -> dict[str, Any]:
    """Bind one inspected RAW/staging pair to hashes in the verified source report."""
    if evidence.get("raw") is None or evidence.get("staging") is None:
        return {"fase": phase, "status": "AUSENCIA_DE_EVIDENCIA",
                "arquivos_ausentes": evidence.get("arquivos_ausentes", []),
                "integridade_hash": "NAO_VERIFICAVEL", "correspondencia_raw_staging": "NAO_VERIFICAVEL"}
    raw, staging = evidence["raw"], evidence["staging"]
    match = evidence.get("conteudo_raw_versus_staging", {})
    expected = expected if isinstance(expected, dict) else {}
    raw_hash_status = "CONFERE" if raw.get("sha256") == expected.get("raw_sha256") else "DIVERGENTE"
    staging_hash_status = "CONFERE" if staging.get("sha256") == expected.get("staging_sha256") else "DIVERGENTE"
    missing_params = [key for key in ("latitude", "longitude", "timezone", "cell_selection", "models", "hourly", "forecast_days", "run")
                      if raw.get("parametros", {}).get(key) in (None, "")]
    location_fields = raw.get("resposta", {})
    missing_location = [key for key in ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds")
                        if location_fields.get(key) is None]
    hashes_match = raw_hash_status == staging_hash_status == "CONFERE"
    content_match = match.get("status") == "EQUIVALENCIA_COMPROVADA"
    if not hashes_match:
        phase_status = "HASH_DIVERGENTE"
    elif not content_match:
        phase_status = match.get("status", "AUSENCIA_DE_EVIDENCIA")
    else:
        phase_status = "CORRESPONDENCIA_COMPROVADA"
    return {
        "fase": phase, "status": phase_status,
        "arquivos": {"raw": raw["arquivo"], "staging": staging["arquivo"]},
        "sha256": {"raw": raw["sha256"], "staging": staging["sha256"]},
        "integridade_hash": {"status": "CONFERE" if hashes_match else "DIVERGENTE",
                             "raw_vs_relatorio_fonte": raw_hash_status,
                             "staging_vs_relatorio_fonte": staging_hash_status},
        "origem_declarada": {"status": "INCOMPLETA_NO_RAW" if raw.get("source_declarada") is None else "DECLARADA",
                             "raw": raw.get("source_declarada"),
                             "staging": staging.get("origens_declaradas", [])},
        "endpoint": raw.get("endpoint"),
        "modelo": raw.get("parametros", {}).get("models"),
        "run": raw.get("run"),
        "perfil_parametros": raw.get("parametros", {}),
        "parametros_ausentes": missing_params,
        "localizacao_reportada_pela_api": {**location_fields,
            "status": "INFORMACAO_INCOMPLETA" if missing_location else "REPORTADA",
            "campos_ausentes": missing_location},
        "gmt": {"timezone_requisitado": raw.get("parametros", {}).get("timezone"),
                "timezone_reportado": location_fields.get("timezone"),
                "utc_offset_seconds": location_fields.get("utc_offset_seconds")},
        "quantidade_registros": {"raw": match.get("registros_raw", 0),
                                  "staging": match.get("registros_staging", 0)},
        "correspondencia_raw_staging": match,
        "identidade_fisica_da_celula": {"status": "AUSENCIA_DE_EVIDENCIA",
            "campos_nao_disponiveis": ["crs", "resolucao_da_grade", "identificador_da_celula", "transformacao_espacial"]},
    }


def build_primary_acquisition_manifest(repo_root: Path, *, source_report: Path | None = None,
                                       generated_utc: str | None = None,
                                       definitions: dict[str, tuple[str, str]] | None = None) -> dict[str, Any]:
    """Create a versioned RAW-to-staging manifest from already verified evidence."""
    source_report = source_report or (repo_root / PRIMARY_EVIDENCE_REPORT)
    if not source_report.is_file():
        raise ArtifactError("Relatorio-fonte de evidencias primarias ausente")
    source_hash = sha256_file(source_report)
    if source_hash.lower() != PRIMARY_EVIDENCE_REPORT_SHA256:
        raise ArtifactError("Hash do relatorio-fonte de evidencias primarias divergente")
    try:
        source = json.loads(source_report.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArtifactError("Relatorio-fonte de evidencias primarias invalido") from exc
    primary = source.get("artefatos_primarios_e_origem", {})
    inspected = inspect_primary_acquisition_pair(repo_root, definitions)
    phases = {}
    for phase in ("P10", "P11"):
        reference = primary.get(phase, {})
        raw_reference, stage_reference = reference.get("raw", {}), reference.get("staging", {})
        expected = {"raw_sha256": raw_reference.get("sha256"),
                    "staging_sha256": stage_reference.get("sha256")}
        phases[phase] = _primary_manifest_phase(phase, inspected.get("fases", {}).get(phase, {}), expected)
    p10, p11 = phases["P10"], phases["P11"]
    p10_validity = inspected.get("temporalidade", {}).get("janela_P10_utc", [])
    p11_validity = inspected.get("temporalidade", {}).get("janela_P11_utc", [])
    common = inspected.get("temporalidade", {}).get("instantes_validos_comuns", [])
    all_linked = all(phases[name]["status"] == "CORRESPONDENCIA_COMPROVADA" for name in ("P10", "P11"))
    return {
        "schema": "pvca01_1_manifesto_vinculacao_raw_staging.v1",
        "metadados_execucao": {"gerado_utc": generated_utc or datetime.now(UTC).isoformat(),
                               "relatorio_fonte": PRIMARY_EVIDENCE_REPORT,
                               "sha256_relatorio_fonte": source_hash},
        "pacotes": phases,
        "dimensoes": {
            "integridade_e_correspondencia_arquivada": "COMPROVADA" if all_linked else "PENDENTE_OU_DIVERGENTE",
            "localizacao_reportada_pela_api": inspected.get("espacialidade", {}).get("localizacao_reportada_pela_api", {}).get("status", "AUSENCIA_DE_EVIDENCIA"),
            "identidade_fisica_da_celula": "AUSENCIA_DE_EVIDENCIA",
            "validade_temporal_comum": {"status": "SEM_SOBREPOSICAO_NAS_JANELAS_REGISTRADAS" if not common else "SOBREPOSICAO_OBSERVADA",
                "instantes_comuns": common, "janela_P10_utc": p10_validity, "janela_P11_utc": p11_validity,
                "escopo": "somente as janelas arquivadas; ausência de sobreposição não implica incompatibilidade permanente entre modelos"},
            "elegibilidade_cientifica": "INELEGIVEL_NAS_JANELAS_REGISTRADAS",
        },
        "metricas_comparativas": "NAO_CALCULADAS", "homologacao": False, "autorizacao_operacional": False,
    }


def _contract_phase_rows(repo_root: Path) -> tuple[dict[str, list[dict[str, Any]] | None], dict[str, dict[str, Any]]]:
    paths = {
        "P9": P9_CANONICAL_STAGING,
        "P10": PRIMARY_PAIR_ARTIFACTS["P10"][1],
        "P11": PRIMARY_PAIR_ARTIFACTS["P11"][1],
    }
    rows_by_phase: dict[str, list[dict[str, Any]] | None] = {}
    raw_documents: dict[str, dict[str, Any]] = {}
    for phase, relative in paths.items():
        path = repo_root / relative
        if not path.is_file():
            rows_by_phase[phase] = None
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            rows_by_phase[phase] = None
            continue
        rows, _ = _records(phase, payload)
        rows_by_phase[phase] = rows
    primary = inspect_primary_acquisition_pair(repo_root)
    p9_raw_path = repo_root / P9_PRIMARY_RAW
    if p9_raw_path.is_file():
        try:
            raw_documents["P9"] = json.loads(p9_raw_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pass
    for phase in ("P10", "P11"):
        phase_evidence = primary.get("fases", {}).get(phase, {})
        relative = PRIMARY_PAIR_ARTIFACTS[phase][0]
        path = repo_root / relative
        if path.is_file():
            try:
                raw_documents[phase] = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                pass
    return rows_by_phase, {**raw_documents, "_primary_pair": primary}


def _source_declaration(raw_document: dict[str, Any] | None,
                        rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    declared = None
    if isinstance(raw_document, dict):
        declared = raw_document.get("source")
        if declared is None and isinstance(raw_document.get("protocol"), dict):
            declared = raw_document["protocol"].get("source")
    stage_values = sorted({str(row.get("source")) for row in rows or []
                           if isinstance(row, dict) and row.get("source") is not None})
    return {"estado": "COMPROVADO" if declared else "INDETERMINADO",
            "raw": declared, "staging": stage_values,
            "motivo": None if declared else "ORIGEM_NAO_DECLARADA_NO_RAW"}


def _phase_location(raw_document: dict[str, Any] | None,
                    rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    payload = raw_document.get("payload", {}) if isinstance(raw_document, dict) else {}
    if isinstance(payload, dict) and payload.get("latitude") is not None and payload.get("longitude") is not None:
        return {key: payload.get(key) for key in ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds")}
    valid = [row for row in rows or [] if isinstance(row, dict)]
    coords = sorted({(row.get("latitude"), row.get("longitude")) for row in valid if row.get("latitude") is not None and row.get("longitude") is not None}, key=str)
    if len(coords) == 1:
        return {"latitude": coords[0][0], "longitude": coords[0][1], "elevation": None,
                "timezone": next((row.get("timezone") for row in valid if row.get("timezone")), None),
                "utc_offset_seconds": None}
    return {"latitude": None, "longitude": None, "elevation": None, "timezone": None, "utc_offset_seconds": None}


def _phase_spatial_metadata(rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    fields = set(SPATIAL_IDENTITY_CONTRACT["crs"] + SPATIAL_IDENTITY_CONTRACT["resolution"]
                 + SPATIAL_IDENTITY_CONTRACT["cell_identity"] + SPATIAL_IDENTITY_CONTRACT["authoritative_equivalent"])
    result = {}
    for row in rows or []:
        if isinstance(row, dict):
            for field in fields:
                if row.get(field) is not None:
                    result[field] = row[field]
    return result


def _authoritative_open_meteo_cell_reference(raw_document: dict[str, Any] | None,
                                              integrity: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Attach documented CRS/resolution context without inventing a cell identifier.

    This contract applies only to a hash/content-linked successful Single Runs response
    for ecmwf_ifs025. A returned center is a location, not a physical cell ID.
    """
    if not isinstance(raw_document, dict):
        return {}, None
    request = raw_document.get("request", {})
    params = request.get("params", {}) if isinstance(request, dict) else {}
    payload = raw_document.get("payload", {})
    endpoint = request.get("endpoint") if isinstance(request, dict) else None
    model = params.get("models")
    latitude, longitude = payload.get("latitude"), payload.get("longitude")
    if (raw_document.get("http_status") != 200 or integrity.get("status") != "COMPROVADO"
            or endpoint != "https://single-runs-api.open-meteo.com/v1/forecast"
            or model != "ecmwf_ifs025" or params.get("cell_selection") != "land"
            or latitude is None or longitude is None):
        return {}, None
    identifier = {"provider": "Open-Meteo", "model": model, "crs": "WGS84",
        "resolution": "0.25°", "cell_center_wgs84": [latitude, longitude],
        "cell_selection": params["cell_selection"]}
    metadata = {"crs": identifier["crs"], "resolution": identifier["resolution"],
        "api_reported_cell_center_wgs84": [latitude, longitude],
        "cell_selection": params["cell_selection"], "physical_cell_id": None}
    source = {"provedor": "Open-Meteo", "modelo": model,
        "crs_documentado": "WGS84", "resolucao_documentada": "0.25°",
        "identificador_equivalente": "centro WGS84 da célula retornado no RAW, combinado com o identificador do modelo",
        "selecao_celula": params["cell_selection"],
        "fontes": [
            {"titulo": "ECMWF Forecast API", "url": OPEN_METEO_ECMWF_DOC,
             "afirmacao": "IFS 0.25 Open-Data tem resolução 0.25°; latitude/longitude da resposta são WGS84 do centro da célula usada."},
            {"titulo": "Single Runs API", "url": OPEN_METEO_SINGLE_RUNS_DOC,
             "afirmacao": "run identifica a inicialização UTC da execução; a API recupera cada execução arquivada separadamente."},
        ],
        "vinculo": "RAW HTTP 200 e conteúdo RAW/staging correspondentes por hash e comparação dos registros"}
    source.pop("identificador_equivalente", None)
    source["centro_reportado_api"] = [latitude, longitude]
    source["identificador_fisico_da_celula"] = None
    source["centro_reportado_nao_e_identificador_de_celula"] = True
    return metadata, source


def _phase_valid_instants(rows: list[dict[str, Any]] | None) -> list[str] | None:
    if rows is None:
        return None
    values = sorted({info["utc"] for row in rows if isinstance(row, dict)
                     if (info := timestamp_info(row.get("forecast_datetime"), row.get("timezone"))).get("utc")})
    return values or None


def _pair_artifact_integrity(repo_root: Path, phase: str, rows: list[dict[str, Any]] | None,
                             manifest: dict[str, Any]) -> dict[str, Any]:
    if rows is None:
        return {"status": "INDETERMINADO", "motivo": "DADOS_DA_FASE_AUSENTES"}
    if phase in ("P10", "P11"):
        status = manifest.get("pacotes", {}).get(phase, {}).get("status")
        return {"status": "COMPROVADO" if status == "CORRESPONDENCIA_COMPROVADA" else "INDETERMINADO",
                "status_manifesto_raw_staging": status}
    raw_relative = P9_CANONICAL_STAGING
    acquisition_relative = P9_PRIMARY_RAW
    summary_relative = "research_outputs/PVCA-01.1/staging_p9_resultado.json"
    raw_path, acquisition_path, summary_path = (repo_root / raw_relative, repo_root / acquisition_relative,
                                                 repo_root / summary_relative)
    if not raw_path.is_file() or not acquisition_path.is_file() or not summary_path.is_file():
        return {"status": "INDETERMINADO", "motivo": "RAW_PRIMARIO_CANONICO_OU_RESPOSTA_HTTP_P9_AUSENTE"}
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
        raw_doc = json.loads(raw_path.read_text(encoding="utf-8-sig"))
        acquisition = json.loads(acquisition_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "INDETERMINADO", "motivo": "ARTEFATO_P9_INVALIDO"}
    hashes_match = summary.get("sha256_origem") == sha256_file(raw_path)
    count_match = summary.get("total_registros") == raw_doc.get("record_count") == len(rows)
    raw_content_match = _raw_stage_content_match(acquisition, raw_doc.get("records", []))
    response_valid = acquisition.get("http_status") == 200 and acquisition.get("error") in (None, False)
    acquisition_linked = response_valid and raw_content_match.get("status") == "EQUIVALENCIA_COMPROVADA"
    return {"status": "COMPROVADO" if hashes_match and count_match and acquisition_linked else "DIVERGENTE",
            "raw": raw_relative, "sha256_raw": sha256_file(raw_path),
            "resposta_http": acquisition_relative, "sha256_resposta_http": sha256_file(acquisition_path),
            "resumo_vinculo": summary_relative, "sha256_resumo": sha256_file(summary_path),
            "hash_origem_confere": hashes_match, "contagem_confere": count_match,
            "http_status": acquisition.get("http_status"), "endpoint": acquisition.get("request", {}).get("endpoint"),
            "run_utc": acquisition.get("run"), "resposta_versus_staging": raw_content_match,
            "resposta_primaria_vinculada": acquisition_linked}


def _archived_run_inventory(repo_root: Path) -> list[dict[str, Any]]:
    inventory = []
    for relative in ARCHIVED_RUN_FILES:
        path = repo_root / relative
        if not path.is_file():
            inventory.append({"arquivo": relative, "status": "AUSENTE"})
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            inventory.append({"arquivo": relative, "sha256": sha256_file(path), "status": "JSON_INVALIDO"})
            continue
        request = raw.get("request", {})
        params = request.get("params", {}) if isinstance(request, dict) else {}
        hourly = raw.get("payload", {}).get("hourly", {})
        times = hourly.get("time", []) if isinstance(hourly, dict) else []
        valid_instants = sorted({info["utc"] for value in times
            if (info := timestamp_info(value, raw.get("payload", {}).get("timezone"))).get("utc")})
        model = params.get("models", raw.get("model"))
        inventory.append({"arquivo": relative, "sha256": sha256_file(path), "status": "LIDO",
            "modelo": model, "run_utc": raw.get("run", params.get("run")),
            "http_status": raw.get("http_status"), "endpoint": request.get("endpoint"),
            "localizacao_reportada": {key: raw.get("payload", {}).get(key)
                for key in ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds")},
            "validade_utc": {"inicio": valid_instants[0] if valid_instants else None,
                "fim": valid_instants[-1] if valid_instants else None, "instantes": len(valid_instants)},
            "run_e_validade_sao_campos_distintos": True,
            "integrante_dos_pacotes_contratados": model == "ecmwf_ifs025" and relative in ARCHIVED_RUN_FILES[:4]})
    return inventory


def inspect_supplemental_common_validity(repo_root: Path) -> dict[str, Any]:
    """Verify a supplemental P10 run, its staging, and valid-time overlap with registered P11."""
    raw_path, stage_path = repo_root / TEMPORAL_OVERLAP_RAW, repo_root / TEMPORAL_OVERLAP_STAGING
    p11_path = repo_root / PRIMARY_PAIR_ARTIFACTS["P11"][0]
    missing = [relative for relative, path in ((TEMPORAL_OVERLAP_RAW, raw_path),
        (TEMPORAL_OVERLAP_STAGING, stage_path), (PRIMARY_PAIR_ARTIFACTS["P11"][0], p11_path)) if not path.is_file()]
    if missing:
        return {"status": "AUSENCIA_DE_EVIDENCIA", "arquivos_ausentes": missing,
                "elegibilidade_cientifica": "INELEGIVEL", "metricas_comparativas": "NAO_CALCULADAS"}
    if (sha256_file(raw_path).lower() != TEMPORAL_OVERLAP_RAW_SHA256
            or sha256_file(stage_path).lower() != TEMPORAL_OVERLAP_STAGING_SHA256):
        return {"status": "HASH_DIVERGENTE", "elegibilidade_cientifica": "INELEGIVEL",
                "metricas_comparativas": "NAO_CALCULADAS",
                "sha256_observados": {"raw": sha256_file(raw_path), "staging": sha256_file(stage_path)}}
    try:
        raw = json.loads(raw_path.read_text(encoding="utf-8-sig"))
        staging = json.loads(stage_path.read_text(encoding="utf-8-sig"))
        p11 = json.loads(p11_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "ARTEFATO_INVALIDO", "elegibilidade_cientifica": "INELEGIVEL",
                "metricas_comparativas": "NAO_CALCULADAS"}
    content = _raw_stage_content_match(raw, staging)
    integrity = raw.get("http_status") == 200 and raw.get("error") in (None, False) and content["status"] == "EQUIVALENCIA_COMPROVADA"
    p11_raw_link = inspect_primary_acquisition_pair(repo_root).get("fases", {}).get("P11", {})
    p11_content = p11_raw_link.get("conteudo_raw_versus_staging", {})
    p11_integrity = p11_raw_link.get("status") == "EVIDENCIA_PRIMARIA_CONFERIDA" and p11_content.get("status") == "EQUIVALENCIA_COMPROVADA"
    external = bool(raw.get("request", {}).get("endpoint") == "https://single-runs-api.open-meteo.com/v1/forecast"
        and raw.get("request", {}).get("params", {}).get("models") == "ecmwf_ifs025" and integrity)
    p11_reference, _ = _authoritative_open_meteo_cell_reference(p11, {"status": "COMPROVADO" if p11_integrity else "INDETERMINADO"})
    current_reference, authority = _authoritative_open_meteo_cell_reference(raw, {"status": "COMPROVADO" if integrity else "INDETERMINADO"})
    spatial = evaluate_spatial_identity_contract(current_reference, p11_reference,
        primary_evidence_linked=integrity and p11_integrity)
    location = classify_evidence_equivalence(
        {key: raw.get("payload", {}).get(key) for key in ("latitude", "longitude", "elevation")},
        {key: p11.get("payload", {}).get(key) for key in ("latitude", "longitude", "elevation")},
        ("latitude", "longitude", "elevation"), linked_to_primary_artifacts=integrity and p11_integrity)
    temporal = evaluate_common_validity(_raw_validity_index(raw), _raw_validity_index(p11))
    source_raw = raw.get("source")
    p11_source_raw = p11.get("source")
    if source_raw and p11_source_raw:
        origin_declared = ("EQUIVALENCIA_COMPROVADA" if source_raw == p11_source_raw
                           else "INCOMPATIBILIDADE_COMPROVADA")
    else:
        origin_declared = "INDETERMINADO"
    origin_external = "EQUIVALENCIA_COMPROVADA" if external and p11_integrity else "INDETERMINADO"
    eligibility = evaluate_pair_scientific_eligibility({
        "integridade_correspondencia": "COMPROVADO" if integrity and p11_integrity else "INDETERMINADO",
        "origem_declarada": origin_declared,
        "origem_vinculada_externamente": origin_external,
        "localizacao_reportada": location["status"],
        "identidade_fisica_celula": spatial["status"],
        "validade_temporal_comum": temporal["status"],
    })
    evidence = {"status": "EVIDENCIA_SUPLEMENTAR_CONFERIDA" if integrity and p11_integrity else "EVIDENCIA_DIVERGENTE",
        "fase_suplementar": "P10-RUN-20260414T0000", "fase_comparada": "P11-RUN-20260415T0000",
        "artefatos": {"raw": TEMPORAL_OVERLAP_RAW, "sha256_raw": sha256_file(raw_path),
            "staging": TEMPORAL_OVERLAP_STAGING, "sha256_staging": sha256_file(stage_path),
            "p11_raw": PRIMARY_PAIR_ARTIFACTS["P11"][0], "sha256_p11_raw": sha256_file(p11_path)},
        "origem_declarada_no_raw": {"status": origin_declared, "valor": source_raw,
            "valores_por_fase": {"P10_suplementar": source_raw, "P11": p11_source_raw}},
        "origem_vinculada_por_evidencia_externa": {"status": origin_external,
            "endpoint": raw.get("request", {}).get("endpoint"), "status_http": raw.get("http_status")},
        "integridade_raw_staging": {"status": "COMPROVADO" if integrity else "DIVERGENTE",
            "comparacao": content, "p11_correspondencia_confirmada": p11_integrity},
        "localizacao_reportada": location,
        "identidade_fisica_da_celula": spatial,
        "base_autoritativa_espacial": authority,
        "execucoes_e_validade": {"run_suplementar_utc": raw.get("run"),
            "run_P11_utc": p11.get("run"),
            "validade_suplementar_utc": _raw_validity_index(raw),
            "validade_P11_utc": _raw_validity_index(p11),
            "validade_comum": temporal},
        "elegibilidade_cientifica": {**eligibility, "status": "INELEGIVEL",
            "motivo": "Origem não declarada no RAW; sobreposição permite avaliar temporalidade, mas não supre todos os requisitos científicos."},
        "metricas_comparativas": "NAO_CALCULADAS"}
    decision = inspect_supplemental_scientific_decision(repo_root, evidence)
    evidence["decisao_cientifica_responsavel"] = decision
    evidence["elegibilidade_cientifica"] = evaluate_supplemental_scientific_eligibility(evidence, decision)
    evidence["metricas_comparativas"] = "NAO_CALCULADAS"
    return evidence


def inspect_supplemental_scientific_decision(repo_root: Path, evidence: dict[str, Any]) -> dict[str, Any]:
    """Load a responsible decision only when it is hash-linked to these exact artifacts."""
    path = repo_root / SUPPLEMENTAL_DECISION_PATH
    hash_path = repo_root / SUPPLEMENTAL_DECISION_HASH_PATH
    if not path.is_file():
        return {"status": "DOCUMENTO_AUSENTE", "arquivo_necessario": SUPPLEMENTAL_DECISION_PATH,
                "motivo": "Não existe decisão responsável verificável para o escopo P10 suplementar/P11."}
    observed_hash = sha256_file(path)
    if not hash_path.is_file():
        return {"status": "HASH_REFERENCIA_AUSENTE", "arquivo": SUPPLEMENTAL_DECISION_PATH,
                "sha256_observado": observed_hash, "referencia_hash_necessaria": SUPPLEMENTAL_DECISION_HASH_PATH}
    try:
        expected_hash = hash_path.read_text(encoding="ascii").strip().split()[0].lower()
    except (OSError, UnicodeDecodeError, IndexError):
        return {"status": "HASH_REFERENCIA_INVALIDA", "arquivo": SUPPLEMENTAL_DECISION_HASH_PATH,
                "sha256_observado": observed_hash}
    if len(expected_hash) != 64 or any(char not in "0123456789abcdef" for char in expected_hash):
        return {"status": "HASH_REFERENCIA_INVALIDA", "arquivo": SUPPLEMENTAL_DECISION_HASH_PATH,
                "sha256_observado": observed_hash}
    if observed_hash.lower() != expected_hash:
        return {"status": "DOCUMENTO_ADULTERADO", "arquivo": SUPPLEMENTAL_DECISION_PATH,
                "sha256_observado": observed_hash, "sha256_esperado": expected_hash}
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "DOCUMENTO_ADULTERADO", "arquivo": SUPPLEMENTAL_DECISION_PATH,
                "sha256_observado": observed_hash, "sha256_esperado": expected_hash}
    expected_artifacts = {
        "raw": {"arquivo": evidence["artefatos"]["raw"], "sha256": evidence["artefatos"]["sha256_raw"]},
        "staging": {"arquivo": evidence["artefatos"]["staging"], "sha256": evidence["artefatos"]["sha256_staging"]},
        "p11_raw": {"arquivo": evidence["artefatos"]["p11_raw"], "sha256": evidence["artefatos"]["sha256_p11_raw"]},
    }
    classified = classify_supplemental_decision_document(document, evidence, observed_hash, expected_hash)
    classified.update({"arquivo": SUPPLEMENTAL_DECISION_PATH, "sha256_observado": observed_hash,
                       "sha256_referencia": expected_hash, "arquivo_hash": SUPPLEMENTAL_DECISION_HASH_PATH,
                       "sha256_arquivo_hash": sha256_file(hash_path)})
    if classified["status"] not in {"DECISAO_APROVADA_VERIFICADA", "DECISAO_REJEITADA_VERIFICADA"}:
        return classified
    expected_fields = {key: value for key, value in document.items() if key != "schema"}
    verified = verify_decision_artifact({"arquivo": SUPPLEMENTAL_DECISION_PATH,
        "sha256": expected_hash}, repo_root,
        schema="pvca01_1_decisao_elegibilidade_suplementar.v1", expected_fields=expected_fields)
    if verified["status"] != "CONFERE":
        return {"status": "DOCUMENTO_ADULTERADO", **verified}
    return {"status": "DECISAO_APROVADA_VERIFICADA" if document["resultado"] == "APTO_PARA_METRICAS"
            else "DECISAO_REJEITADA_VERIFICADA", "arquivo": SUPPLEMENTAL_DECISION_PATH,
            "sha256": verified["sha256_observado"], "responsavel": document["responsavel"],
            "resultado": document["resultado"], "artefatos_vinculados": expected_artifacts}


def classify_supplemental_decision_document(document: Any, evidence: dict[str, Any],
                                            observed_hash: str, expected_hash: str) -> dict[str, Any]:
    """Pure deterministic classification for the human decision artifact."""
    if document is None:
        return {"status": "DOCUMENTO_AUSENTE"}
    if observed_hash.lower() != expected_hash.lower():
        return {"status": "DOCUMENTO_ADULTERADO", "sha256_esperado": expected_hash,
                "sha256_observado": observed_hash}
    if not isinstance(document, dict):
        return {"status": "DOCUMENTO_INVALIDO", "motivo": "O conte?do n?o ? um objeto JSON."}
    required = {"schema", "par", "resultado", "responsavel", "justificativa", "artefatos_vinculados"}
    if set(document) != required:
        return {"status": "DOCUMENTO_INCOMPLETO", "motivo": "Campos decis?rios obrigat?rios ausentes ou extras."}
    if (document.get("schema") != "pvca01_1_decisao_elegibilidade_suplementar.v1"
            or document.get("par") != "P10_SUPLEMENTAR/P11"):
        return {"status": "DOCUMENTO_INVALIDO", "motivo": "Schema ou escopo do par divergente."}
    expected_artifacts = {
        "raw": {"arquivo": evidence["artefatos"]["raw"], "sha256": evidence["artefatos"]["sha256_raw"]},
        "staging": {"arquivo": evidence["artefatos"]["staging"], "sha256": evidence["artefatos"]["sha256_staging"]},
        "p11_raw": {"arquivo": evidence["artefatos"]["p11_raw"], "sha256": evidence["artefatos"]["sha256_p11_raw"]},
    }
    if document.get("artefatos_vinculados") != expected_artifacts:
        return {"status": "ARTEFATOS_VINCULADOS_DIVERGENTES", "artefatos_esperados": expected_artifacts,
                "artefatos_registrados": document.get("artefatos_vinculados")}
    responsible = document.get("responsavel")
    complete = (isinstance(responsible, dict) and bool(str(responsible.get("nome", "")).strip())
        and bool(str(responsible.get("funcao", "")).strip()) and bool(str(document.get("justificativa", "")).strip()))
    if document.get("resultado") == "PENDENTE" and not complete:
        return {"status": "PENDENTE_DECISAO_CIENTIFICA", "motivo": "Modelo vazio; decis?o humana n?o registrada."}
    if not complete:
        return {"status": "DOCUMENTO_INCOMPLETO", "motivo": "Respons?vel, fun??o e justificativa s?o obrigat?rios."}
    if document.get("resultado") not in {"APTO_PARA_METRICAS", "NAO_APTO"}:
        return {"status": "DOCUMENTO_INVALIDO", "motivo": "Resultado decis?rio inv?lido."}
    return {"status": "DECISAO_APROVADA_VERIFICADA" if document["resultado"] == "APTO_PARA_METRICAS"
            else "DECISAO_REJEITADA_VERIFICADA", "responsavel": responsible,
            "resultado": document["resultado"], "justificativa": document["justificativa"],
            "artefatos_vinculados": expected_artifacts}


def evaluate_supplemental_scientific_eligibility(evidence: dict[str, Any],
                                                decision: dict[str, Any]) -> dict[str, Any]:
    """Require technical evidence and a separate verified human decision before eligibility."""
    origin_declared = evidence.get("origem_declarada_no_raw", {}).get("status")
    origin_external = evidence.get("origem_vinculada_por_evidencia_externa", {}).get("status")
    declared_values = evidence.get("origem_declarada_no_raw", {}).get("valores_por_fase", {})
    origin_conflict = any(value and value != "open_meteo_single_runs" for value in declared_values.values())
    requirements = {
        "correspondencia_raw_staging": evidence.get("integridade_raw_staging", {}).get("status") == "COMPROVADO",
        "origem_externa_vinculada": origin_external == "EQUIVALENCIA_COMPROVADA" and not origin_conflict,
        "localizacao_reportada": evidence.get("localizacao_reportada", {}).get("status") == "EQUIVALENCIA_COMPROVADA",
        "identidade_espacial": evidence.get("identidade_fisica_da_celula", {}).get("status") == "EQUIVALENCIA_COMPROVADA",
        "validade_temporal_comum": evidence.get("execucoes_e_validade", {}).get("validade_comum", {}).get("status") in {"SOBREPOSICAO_PARCIAL", "SOBREPOSICAO_TOTAL"},
    }
    blocked = [key for key, passed in requirements.items() if not passed]
    decision_ok = decision.get("status") == "DECISAO_APROVADA_VERIFICADA"
    if not decision_ok:
        blocked.append("decisao_cientifica_responsavel")
    eligible = not blocked
    return {"status": "ELEGIVEL" if eligible else "INELEGIVEL",
        "estado_decisao": "APROVACAO_RESPONSAVEL_VERIFICADA" if decision_ok else "PENDENTE_OU_NEGADA",
        "origem_declarada_no_raw": origin_declared,
        "origem_externa_evidenciada_independentemente": origin_external,
        "requisitos_tecnicos": requirements, "motivos_bloqueio": blocked,
        "origem_declarada_e_observacional_nao_apaga_vinculo_externo": True,
        "metricas_permitidas": eligible, "metricas_comparativas": "NAO_CALCULADAS"}


def build_spatial_temporal_contract_report(repo_root: Path, *, generated_utc: str | None = None) -> dict[str, Any]:
    """Produce a hash-linked scientific gate report for P9/P10/P11 without metrics."""
    prior_report = repo_root / SPATIAL_TEMPORAL_V5
    if not prior_report.is_file() or sha256_file(prior_report).lower() != SPATIAL_TEMPORAL_V5_SHA256:
        raise ArtifactError("Relatório V4 ausente ou com hash divergente")
    link_path = repo_root / PRIMARY_LINK_MANIFEST
    if not link_path.is_file() or sha256_file(link_path).lower() != PRIMARY_LINK_MANIFEST_SHA256:
        raise ArtifactError("Manifesto RAW/staging ausente ou com hash divergente")
    try:
        link_manifest = json.loads(link_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArtifactError("Manifesto RAW/staging invalido") from exc
    protocol_path = repo_root / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
    if not protocol_path.is_file():
        raise ArtifactError("Protocolo cientifico congelado ausente")
    protocol, _ = read_json(protocol_path)
    catalog = build_requirement_evidence_catalog(protocol, repo_root)
    observed = evaluate_observed_pairs(catalog, repo_root)
    rows_by_phase, raw_documents = _contract_phase_rows(repo_root)
    phase_states = {}
    for phase in ("P9", "P10", "P11"):
        rows = rows_by_phase.get(phase)
        primary_raw = raw_documents.get(phase) if phase != "P9" else raw_documents.get("P9")
        declaration = _source_declaration(primary_raw, rows)
        primary_pair_phase = raw_documents.get("_primary_pair", {}).get("fases", {}).get(phase, {})
        endpoint = (primary_pair_phase.get("raw", {}).get("endpoint") if phase in ("P10", "P11")
                    else primary_raw.get("request", {}).get("endpoint") if isinstance(primary_raw, dict) else None)
        raw_integrity = _pair_artifact_integrity(repo_root, phase, rows, link_manifest)
        ext_linked = bool(endpoint and raw_integrity.get("status") == "COMPROVADO")
        spatial_reference, spatial_authority = _authoritative_open_meteo_cell_reference(primary_raw, raw_integrity)
        spatial_metadata = {**_phase_spatial_metadata(rows), **spatial_reference}
        phase_states[phase] = {
            "integridade_correspondencia_raw_staging": raw_integrity,
            "origem_declarada": declaration,
            "origem_vinculada_por_evidencia_externa": {
                "status": "COMPROVADO" if ext_linked else "INDETERMINADO",
                "endpoint": endpoint,
                "evidencia": "RAW primario com endpoint e correspondencia de conteudo/hash" if ext_linked else None,
                "origem_nao_declarada_no_raw": declaration["raw"] is None,
            },
            "localizacao_reportada": _phase_location(primary_raw, rows),
            "identidade_fisica_da_celula": spatial_metadata,
            "base_autoritativa_espacial": spatial_authority,
            "instantes_validos_utc": _phase_valid_instants(rows),
        }
    pairs = []
    for left, right in (("P9", "P10"), ("P9", "P11"), ("P10", "P11")):
        a, b = phase_states[left], phase_states[right]
        integrity_state = "COMPROVADO" if all(
            item["integridade_correspondencia_raw_staging"]["status"] == "COMPROVADO" for item in (a, b)
        ) else "INDETERMINADO"
        source_a, source_b = a["origem_declarada"]["raw"], b["origem_declarada"]["raw"]
        origin_state = "INDETERMINADO" if not source_a or not source_b else (
            "EQUIVALENCIA_COMPROVADA" if source_a == source_b else "INCOMPATIBILIDADE_COMPROVADA")
        external_state = "EQUIVALENCIA_COMPROVADA" if all(
            item["origem_vinculada_por_evidencia_externa"]["status"] == "COMPROVADO" for item in (a, b)) else "INDETERMINADO"
        location_a = {key: a["localizacao_reportada"].get(key) for key in ("latitude", "longitude", "elevation")}
        location_b = {key: b["localizacao_reportada"].get(key) for key in ("latitude", "longitude", "elevation")}
        location_status = classify_evidence_equivalence(location_a, location_b,
            ("latitude", "longitude", "elevation"), linked_to_primary_artifacts=True)
        spatial_status = evaluate_spatial_identity_contract(a["identidade_fisica_da_celula"],
            b["identidade_fisica_da_celula"], primary_evidence_linked=integrity_state == "COMPROVADO")
        temporal = evaluate_common_validity(a["instantes_validos_utc"], b["instantes_validos_utc"])
        eligibility = evaluate_pair_scientific_eligibility({
            "integridade_correspondencia": integrity_state,
            "origem_declarada": origin_state,
            "origem_vinculada_externamente": external_state,
            "localizacao_reportada": location_status["status"],
            "identidade_fisica_celula": spatial_status["status"],
            "validade_temporal_comum": temporal["status"],
        })
        prior_pair = next(item for item in observed["pares"] if item["par"] == f"{left}/{right}")
        pairs.append({"par": f"{left}/{right}",
            "integridade_correspondencia_raw_staging": {"status": integrity_state,
                "fases": {left: a["integridade_correspondencia_raw_staging"], right: b["integridade_correspondencia_raw_staging"]}},
            "origem_declarada": {"status": origin_state, "P1": source_a, "P2": source_b,
                "nota": "estado independente do vínculo por evidência externa"},
            "origem_vinculada_por_evidencia_externa": {"status": external_state,
                "P1": a["origem_vinculada_por_evidencia_externa"], "P2": b["origem_vinculada_por_evidencia_externa"]},
            "localizacao_reportada": location_status,
            "identidade_fisica_da_celula": spatial_status,
            "base_autoritativa_espacial": {left: a["base_autoritativa_espacial"], right: b["base_autoritativa_espacial"]},
            "validade_temporal_comum": temporal,
            "elegibilidade_cientifica": {**eligibility,
                "conclusao": "INELEGIVEL_NAS_JANELAS_REGISTRADAS" if eligibility["status"] != "ELEGIVEL" else "ELEGIVEL"},
            "status_tecnico_reconciliador": prior_pair["status_tecnico"],
            "metricas_comparativas": "NAO_CALCULADAS"})
    supplemental_temporal = inspect_supplemental_common_validity(repo_root)
    artifact_paths = [SPATIAL_TEMPORAL_V5, PRIMARY_LINK_MANIFEST, "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIAS_PRIMARIAS_P10_P11_20261128_190411.json",
        "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json",
        P9_CANONICAL_STAGING, P9_PRIMARY_RAW,
        TEMPORAL_OVERLAP_RAW, TEMPORAL_OVERLAP_STAGING,
        "research_outputs/PVCA-01.1/staging_p9_resultado.json",
        *[path for pair in PRIMARY_PAIR_ARTIFACTS.values() for path in pair],
        "research_outputs/PVCA-01.1/P10/staging_p10_resultado.json",
        "research_outputs/PVCA-01.1/P11/staging_p11_resultado.json"]
    for path in (SUPPLEMENTAL_DECISION_PATH, SUPPLEMENTAL_DECISION_HASH_PATH):
        if (repo_root / path).is_file():
            artifact_paths.append(path)
    if (repo_root / SUPPLEMENTAL_DECISION_HASH_PATH).is_file():
        artifact_paths.append(SUPPLEMENTAL_DECISION_HASH_PATH)
    artifacts = [{"arquivo": path, "sha256": sha256_file(repo_root / path),
                  "status": "HASH_OBSERVADO"}
                 for path in artifact_paths if (repo_root / path).is_file()]
    return {"schema": "pvca01_1_elegibilidade_cientifica_p10_suplementar_p11.v1",
        "metadados_execucao": {"gerado_utc": generated_utc or datetime.now(UTC).isoformat(),
            "relatorio_fonte": SPATIAL_TEMPORAL_V5, "sha256_relatorio_fonte": sha256_file(prior_report),
            "manifesto_fonte": PRIMARY_LINK_MANIFEST, "sha256_manifesto_fonte": sha256_file(link_path)},
        "contrato": {"identidade_fisica_celula": "CRS + resolucao + identificacao da grade/celula com vínculo primario, ou identificador espacial autoritativo equivalente com vínculo primario",
            "localizacao_reportada_nao_substitui_identidade_fisica": True,
            "elegibilidade_requer_todas_dimensoes_obrigatorias_comprovadas": True,
            "sem_sobreposicao_impede_metricas_apenas_nas_janelas_registradas": True},
        "artefatos_utilizados": artifacts, "runs_arquivados_inspecionados": _archived_run_inventory(repo_root),
        "fontes_tecnicas_autoritativas": [
            {"titulo": "ECMWF Forecast API", "url": OPEN_METEO_ECMWF_DOC,
             "afirmacoes_vinculadas": ["ecmwf_ifs025 é IFS Open-Data a 0.25° (~25 km)",
                "resposta latitude/longitude é WGS84 do centro da célula usada", "cell_selection=land seleciona célula em terra"]},
            {"titulo": "Single Runs API", "url": OPEN_METEO_SINGLE_RUNS_DOC,
             "afirmacoes_vinculadas": ["run identifica inicialização UTC; não é instante de validade",
                "execuções individuais são arquivadas e recuperáveis por run"]}],
        "fases": phase_states, "conclusao_por_par": pairs,
        "run_suplementar_com_validade_comum": supplemental_temporal,
        "decisao_cientifica_suplementar": supplemental_temporal.get("decisao_cientifica_responsavel"),
        "elegibilidade_global": "NENHUM_PAR_APTO" if any(item["elegibilidade_cientifica"]["status"] != "ELEGIVEL" for item in pairs) else "PARES_ELEGIVEIS",
        "metricas_comparativas": "NAO_CALCULADAS", "homologacao": False, "autorizacao_operacional": False,
        "pendencias_cientificas": ["Origem declarada nos RAWs P10/P11 ou mapeamento autoritativo verificável",
            "CRS, resolução e identidade física de célula, ou identificador autoritativo equivalente",
            "Run comum encontrado para P10 suplementar/P11, mas exige definição formal do protocolo de estabilidade para os runs suplementares",
            "Decisão científica responsável sobre suficiência espacial e temporal"],
        "proxima_etapa_do_cronograma": "Obter evidência autoritativa de identidade física da célula e proveniência declarada para P11; obter runs com instantes válidos comuns; então submeter suficiência espacial/temporal à decisão científica responsável. Reconciliar novamente somente após anexar essas evidências."}


WP03_REQUIRED_REFERENCES = (
    "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json",
    "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json",
    "research_outputs/MP-01.24.1/registro_pendencias_mp0124_3.json",
    "research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json",
    "research_outputs/MP-01.24.1/WP-02/pacote_b_proveniencia_auditoria_integral_v3.json",
    "research_outputs/MP-01.24.1/WP-02/relatorio_pacote_b_proveniencia_auditoria_integral_v3.md",
    "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json",
    "research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json",
    "research_outputs/PVCA-01.1/ANALISE_INTEGRADA_POS_V8.md",
    "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V4_20261128.json",
    PRIMARY_EVIDENCE_REPORT,
    "research_outputs/PVCA-01.1/P10/staging_p10.json",
    "research_outputs/PVCA-01.1/P11/staging_p11.json",
    "tools/pvca01_1_conciliacao_governanca.py",
    "tools/test_pvca01_1_conciliacao_governanca.py",
)

WP03_OUTPUTS = {
    "canonical": "pacote_c_identidade_equivalencia_espacial_v1.json",
    "report": "relatorio_pacote_c_identidade_equivalencia_espacial_v1.md",
    "manifest": "manifesto_integridade_pacote_c_v1.json",
    "index": "indice_referencias_pacote_c_v1.json",
    "execution": "evidencia_execucao_wp03_v1.json",
}


def _wp03_sha_record(repo_root: Path, relative: str, role: str) -> dict[str, Any]:
    path = repo_root / relative
    if not path.is_file():
        return {"path": relative, "status": "AUSENTE", "role": role,
                "size_bytes": None, "sha256": None}
    return {"path": relative, "status": "PRESENTE", "role": role,
            "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}


def _wp03_wp02_integrity(repo_root: Path) -> dict[str, Any]:
    manifest_path = repo_root / "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json"
    if not manifest_path.is_file():
        return {"status": "PACOTE_B_V3_AUSENTE", "manifest": str(manifest_path), "checks": []}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"status": "MANIFESTO_PACOTE_B_V3_INVALIDO", "manifest": str(manifest_path),
                "error": type(exc).__name__, "checks": []}
    checks = []
    for item in manifest.get("files", []):
        if item.get("audit_role") not in {"canonical_results", "technical_report", "reference_index", "reproducible_auditor"}:
            continue
        path = repo_root / item.get("path", "")
        actual = sha256_file(path) if path.is_file() else None
        checks.append({"path": item.get("path"), "declared_sha256": item.get("sha256"),
                       "actual_sha256": actual, "status": "AUSENTE" if actual is None else
                       "CONFERE" if actual == item.get("sha256") else "DIVERGENTE"})
    ok = len(checks) == 4 and all(item["status"] == "CONFERE" for item in checks)
    return {"status": "INTEGRIDADE_CONFIRMADA" if ok else "INTEGRIDADE_NAO_CONFIRMADA",
            "manifest": "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json",
            "manifest_sha256": sha256_file(manifest_path), "manifest_self_hash": "NAO_APLICAVEL", "checks": checks}


def _wp03_stage_values(rows: list[dict[str, Any]], field: str) -> list[Any]:
    return sorted({row.get(field) for row in rows if isinstance(row, dict) and row.get(field) is not None}, key=str)


def _wp03_candidate_spatial(repo_root: Path, phase: str, raw_relative: str, stage_relative: str,
                             rows: list[dict[str, Any]] | None, raw_document: dict[str, Any] | None,
                             linked_status: str, documentation: list[dict[str, Any]]) -> dict[str, Any]:
    raw_path, stage_path = repo_root / raw_relative, repo_root / stage_relative
    raw_hash = sha256_file(raw_path) if raw_path.is_file() else None
    stage_hash = sha256_file(stage_path) if stage_path.is_file() else None
    primary_linked = linked_status == "COMPROVADO" and raw_document is not None and rows is not None
    request = raw_document.get("request", {}) if isinstance(raw_document, dict) else {}
    params = request.get("params", {}) if isinstance(request, dict) else {}
    payload = raw_document.get("payload", {}) if isinstance(raw_document, dict) else {}
    staged = rows or []
    stage_meta = {field: (_wp03_stage_values(staged, field)[0]
                          if len(_wp03_stage_values(staged, field)) == 1 else None)
                  for field in ("latitude", "longitude", "model", "cell_selection", "elevation", "timezone")}
    raw_meta = {"latitude": payload.get("latitude"), "longitude": payload.get("longitude"),
                "model": params.get("models"), "cell_selection": params.get("cell_selection")}
    raw_stage = classify_spatial_source_match(raw_meta, stage_meta,
                                             primary_evidence_linked=primary_linked)
    raw_ref = {"path": raw_relative, "sha256": raw_hash}
    stage_ref = {"path": stage_relative, "sha256": stage_hash}
    doc_refs = [{"title": item["title"], "url": item["url"], "claim": item["claim"]}
                for item in documentation]

    def item(name: str, value: Any, *, kind: str = "PRIMARY_RECORD", justification: str,
             refs: list[dict[str, Any]] | None = None, contradiction: bool = False):
        return classify_spatial_item(name, value, primary_evidence_linked=primary_linked,
            evidence_kind=kind, contradictory=contradiction,
            evidence=refs or [raw_ref], justification=justification)

    requested = {"latitude": params.get("latitude"), "longitude": params.get("longitude")}
    returned = {"latitude": payload.get("latitude"), "longitude": payload.get("longitude")}
    coords_contradict = raw_stage["status"] == "CONTRADITORIO" and any(
        d["field"] in ("latitude", "longitude") for d in raw_stage["divergencias"])
    actual_center = {"latitude": payload.get("latitude"), "longitude": payload.get("longitude")}
    resolution = "0.25 degree (~25 km nominal)" if params.get("models") == "ecmwf_ifs025" else None
    crs_evidence = [{"path": raw_relative, "field": "request.params.models", "sha256": raw_hash},
                    *doc_refs]
    items = {
        "requested_coordinates": item("requested_coordinates", requested,
            justification="Valores recuperados dos parâmetros da requisição primária; não são o centro retornado.", refs=[{**raw_ref, "field": "request.params.latitude/longitude"}]),
        "api_returned_coordinates": item("api_returned_coordinates", returned,
            justification="Coordenadas do payload original, confrontadas com latitude/longitude no staging.",
            refs=[{**raw_ref, "field": "payload.latitude/longitude"}, {**stage_ref, "field": "latitude/longitude"}],
            contradiction=coords_contradict),
        "api_reported_cell_center": item("api_reported_cell_center", actual_center,
            kind="INTERPRETATION", justification="A documentação geral define latitude/longitude retornadas como WGS84 do centro da célula usada; isso não constitui um ID de célula.",
            refs=[{**raw_ref, "field": "payload.latitude/longitude"}, *doc_refs], contradiction=coords_contradict),
        "crs": item("crs", "WGS84" if payload.get("latitude") is not None and resolution else None,
            kind="DOCUMENTED_SEMANTICS", justification="Semântica geral documentada da resposta Open-Meteo; o CRS não está gravado no JSON da execução.", refs=crs_evidence),
        "datum": item("datum", "WGS84" if payload.get("latitude") is not None and resolution else None,
            kind="DOCUMENTED_SEMANTICS", justification="WGS84 é a referência geodésica declarada pela documentação API para as coordenadas retornadas; não há campo datum no payload.", refs=crs_evidence),
        "nominal_model_resolution": item("nominal_model_resolution", resolution,
            kind="DOCUMENTED_SEMANTICS", justification="Resolução nominal do modelo ecmwf_ifs025 documentada como 0.25 degree (~25 km); não é um índice de célula nem tamanho físico local exato.", refs=crs_evidence),
        "model_grid": item("model_grid", "ECMWF IFS Open-Data 0.25 degree" if resolution else params.get("models"),
            kind="DOCUMENTED_SEMANTICS", justification="Derivada do identificador ecmwf_ifs025 efetivamente presente na requisição, interpretado pela documentação oficial.", refs=crs_evidence),
        "cell_selection": item("cell_selection", params.get("cell_selection"),
            justification="Parâmetro `land` da requisição primária, conferido contra o campo homônimo do staging.",
            refs=[{**raw_ref, "field": "request.params.cell_selection"}, {**stage_ref, "field": "cell_selection"}],
            contradiction=raw_stage["status"] == "CONTRADITORIO" and any(d["field"] == "cell_selection" for d in raw_stage["divergencias"])),
        "selection_rule": item("selection_rule", "land: suitable land cell with similar elevation (general API semantics)",
            kind="INTERPRETATION", justification="Documentação descreve a preferência geral de seleção; não expõe a decisão de desempate nem a célula/index exatos desta requisição.", refs=doc_refs),
        "rounding_or_cell_index": item("rounding_or_cell_index", None,
            justification="Nenhuma regra de arredondamento, índice ou ID físico da célula foi localizado nos artefatos da execução."),
        "physical_cell_id": item("physical_cell_id", None,
            justification="RAW, staging e manifesto não registram identificador/índice físico de célula nem ID autoritativo equivalente."),
    }
    identity_metadata = {"crs": items["crs"]["value"], "resolution": resolution,
                         "cell_selection": params.get("cell_selection"),
                         "api_reported_cell_center_wgs84": [returned["latitude"], returned["longitude"]],
                         "cell_id": None}
    return {"candidate": phase, "run": raw_document.get("run", params.get("run")) if raw_document else None,
        "provider_endpoint": request.get("endpoint") if isinstance(request, dict) else None,
        "model": params.get("models"), "requested_coordinates": requested,
        "returned_coordinates": returned, "returned_elevation": payload.get("elevation"),
        "timezone": payload.get("timezone"), "utc_offset_seconds": payload.get("utc_offset_seconds"),
        "cell_selection_requested": params.get("cell_selection"),
        "staging_values": stage_meta,
        "primary_link_status": linked_status, "raw_staging_spatial_crosscheck": raw_stage,
        "identity_metadata_for_pair_evaluation": identity_metadata,
        "items": items, "source_files": [raw_ref, stage_ref]}


def _wp03_pair_spatial(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    linked = left.get("primary_link_status") == right.get("primary_link_status") == "COMPROVADO"
    a, b = left["identity_metadata_for_pair_evaluation"], right["identity_metadata_for_pair_evaluation"]
    physical = evaluate_spatial_identity_contract(a, b, primary_evidence_linked=linked)
    if physical["status"] == "EQUIVALENCIA_COMPROVADA":
        status = "EQUIVALENCIA_COMPROVADA"
    elif physical["status"] == "INCOMPATIBILIDADE_COMPROVADA":
        status = "INCOMPATIBILIDADE_COMPROVADA"
    elif not linked:
        status = "INDETERMINADA"
    else:
        status = "EQUIVALENCIA_NAO_COMPROVADA"
    coords_a = {"latitude": left["returned_coordinates"].get("latitude"),
                "longitude": left["returned_coordinates"].get("longitude"),
                "elevation": left.get("returned_elevation"),
                "model": left.get("model"), "cell_selection": left.get("cell_selection_requested")}
    coords_b = {"latitude": right["returned_coordinates"].get("latitude"),
                "longitude": right["returned_coordinates"].get("longitude"),
                "elevation": right.get("returned_elevation"),
                "model": right.get("model"), "cell_selection": right.get("cell_selection_requested")}
    reported = classify_evidence_equivalence(coords_a, coords_b, tuple(coords_a),
        linked_to_primary_artifacts=linked)
    return {"pair": f"{left['candidate']}/{right['candidate']}",
        "reported_location_equivalence": reported,
        "physical_grid_equivalence": {**physical, "classification": status,
            "basis": "CRS + nominal model resolution + linked physical cell identifier or authoritative cell identifier",
            "equal_returned_coordinates_are_not_cell_identity": True},
        "decision_scope": "identity/equivalence of the selected spatial cell only",
        "scientific_pair_decision_preserved": "NAO_APTO",
        "quantitative_comparison": "BLOQUEADA"}


def build_wp03_spatial_package(repo_root: Path, *, generated_utc: str | None = None,
                               test_results: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build canonical WP-03 spatial evidence from the existing reconciler and linked RAWs."""
    root = repo_root.resolve()
    contract_report = build_spatial_temporal_contract_report(root, generated_utc=generated_utc)
    rows_by_phase, raw_documents = _contract_phase_rows(root)
    primary_pairs = inspect_primary_acquisition_pair(root)
    docs = [
        {"title": "ECMWF Forecast API", "url": OPEN_METEO_ECMWF_DOC,
         "version": "documentation page; no release number displayed", "accessed_date": "2026-12-01",
         "claim": "ecmwf_ifs025 is IFS Open-Data at 0.25 degree (~25 km); API output latitude/longitude are WGS84 coordinates of the grid-cell center."},
        {"title": "Weather Forecast API documentation", "url": "https://open-meteo.com/en/docs",
         "version": "documentation page; no release number displayed", "accessed_date": "2026-12-01",
         "claim": "cell_selection=land prefers a suitable land cell with similar elevation; API response latitude/longitude denote the center of the selected grid cell."},
        {"title": "Single Runs API", "url": OPEN_METEO_SINGLE_RUNS_DOC,
         "version": "documentation page; no release number displayed", "accessed_date": "2026-12-01",
         "claim": "run is the UTC model initialization time; a requested archived run may return an error if unavailable."},
    ]
    candidates = {}
    for phase in ("P9", "P10", "P11"):
        if phase == "P9":
            raw_relative, stage_relative = P9_PRIMARY_RAW, P9_CANONICAL_STAGING
        else:
            raw_relative, stage_relative = PRIMARY_PAIR_ARTIFACTS[phase]
        raw_path = root / raw_relative
        raw_doc = json.loads(raw_path.read_text(encoding="utf-8-sig")) if raw_path.is_file() else None
        rows = rows_by_phase.get(phase)
        if phase == "P9":
            linked_status = contract_report["fases"]["P9"]["integridade_correspondencia_raw_staging"]["status"]
        else:
            linked_status = "COMPROVADO" if primary_pairs.get("fases", {}).get(phase, {}).get("status") == "EVIDENCIA_PRIMARIA_CONFERIDA" else "INDETERMINADO"
        candidates[phase] = _wp03_candidate_spatial(root, phase, raw_relative, stage_relative,
            rows, raw_doc, linked_status, docs)
    pairs = [_wp03_pair_spatial(candidates[a], candidates[b])
             for a, b in (("P9", "P10"), ("P9", "P11"), ("P10", "P11"))]

    source_roles = {path: "mission_reference" for path in WP03_REQUIRED_REFERENCES}
    source_roles.update({SPATIAL_TEMPORAL_V5: "hash_linked_spatial_temporal_source",
        PRIMARY_LINK_MANIFEST: "raw_staging_hash_link_manifest",
        P9_PRIMARY_RAW: "P9_primary_response", P9_CANONICAL_STAGING: "P9_staging",
        PRIMARY_EVIDENCE_REPORT: "P10_P11_primary_evidence_report",
        **{path: f"{phase}_primary_raw_or_staging" for phase, paths in PRIMARY_PAIR_ARTIFACTS.items() for path in paths},
        "research_outputs/PVCA-01.1/staging_p9_resultado.json": "P9_staging_link_summary",
        "research_outputs/PVCA-01.1/P10/staging_p10_resultado.json": "P10_staging_link_summary",
        "research_outputs/PVCA-01.1/P11/staging_p11_resultado.json": "P11_staging_link_summary"})
    for item in contract_report.get("artefatos_utilizados", []):
        source_roles.setdefault(item["arquivo"], "reconciler_verified_input")
    source_records = [_wp03_sha_record(root, path, role) for path, role in sorted(source_roles.items())]
    wp02_integrity = _wp03_wp02_integrity(root)
    plan_path = root / "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json"
    matrix_path = root / "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig")) if plan_path.is_file() else {}
    matrix = json.loads(matrix_path.read_text(encoding="utf-8-sig")) if matrix_path.is_file() else {}
    preserved = {item.get("par"): item.get("decisao_consolidada") for item in matrix.get("pares", [])}
    governance = {"pair_decisions_preserved": preserved,
        "global_decision_preserved": plan.get("decisao_global", "NENHUM_PAR_APTO"),
        "quantitative_comparison_preserved": "BLOQUEADA" if plan.get("comparacao_quantitativa_autorizada") is False else "UNCONFIRMED",
        "no_pair_promotion": True, "scientific_homologation": False,
        "COND-03": {"plan_status": "PENDENTE_DE_EVIDENCIA",
            "assessment": "PARCIALMENTE_ATENDIDA: API CRS WGS84 e resolução nominal do modelo documentados; ID físico/equivalência da célula não demonstrados."},
        "IMP-03": {"plan_status": "PENDENTE_DE_EVIDENCIA",
            "assessment": "PARCIALMENTE_REDUZIDO: CRS e resolução nominal disponíveis por documentação oficial; identificador da célula, transformação e equivalência física continuam ausentes."}}
    return {"schema": "pvca01_1_pacote_c_identidade_equivalencia_espacial.v1",
        "identification": {"mission": "MP-01.24 / WP-03", "package": "C", "version": "1.0",
            "generated_utc": generated_utc or datetime.now(UTC).isoformat(),
            "canonical": "pacote_c_identidade_equivalencia_espacial_v1.json"},
        "integrity": {"WP02_v3": wp02_integrity,
            "evidence_report_v4_sha256": sha256_file(root / "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V4_20261128.json"),
            "primary_link_manifest_sha256": sha256_file(root / PRIMARY_LINK_MANIFEST)},
        "scope": {"candidates": ["P9", "P10", "P11"], "sources": source_records,
            "missing_references": [x["path"] for x in source_records if x["status"] == "AUSENTE"]},
        "spatial_contract": {"distinctions": ["solicitada", "retornada_pela_API", "centro_reportado_pela_API",
            "identidade_fisica_da_celula", "resolucao_nominal_do_modelo", "equivalencia_espacial"],
            "physical_identity_requirement": "linked CRS + documented resolution + physical cell/grid identifier, or a separately documented authoritative cell ID linked to primary responses",
            "same_coordinates_are_not_identity": True,
            "official_documentation": docs},
        "candidates": candidates, "pairs": pairs,
        "input_pair_temporal_governance": {"pair_decisions_unchanged": preserved,
            "temporal_windows_remain_in_scope": True, "quantitative_comparison": "BLOQUEADA"},
        "governance": governance,
        "reconciler_output_reference": {"schema": contract_report["schema"],
            "source_manifest_sha256": contract_report["metadados_execucao"]["sha256_manifesto_fonte"],
            "pair_spatial_classifications": [{"pair": x["par"], "status": x["identidade_fisica_da_celula"]["status"]}
                for x in contract_report["conclusao_por_par"]]},
        "test_results": test_results or [],
        "limitations": ["Official API documentation defines general field semantics; it does not supply the cell index for these individual runs.",
            "CRS/resolution values are documentation-derived and cross-referenced to the linked model/request; they are not fields stored in the original response JSON.",
            "The reported center coordinates, elevation and `land` selection agree across these linked records, but do not establish physical cell identity.",
            "No external grid file, per-run cell identifier, or deterministic cell-selection index was located.",
            "No geometric or quantitative comparison was performed; no pair eligibility was changed."]}


def wp03_markdown(package: dict[str, Any]) -> str:
    lines = ["# MP-01.24 / WP-03 — Identidade e equivalência espacial", "",
        f"Gerado UTC: {package['identification']['generated_utc']}", "",
        "## Resumo", "",
        "Os três registros primários têm a mesma localização reportada pela API (latitude, longitude, elevação), modelo e seleção `land`, com respostas ligadas aos respectivos staging. A identidade física da célula permanece não comprovada: não há ID/índice de grade. Coordenadas iguais não foram tratadas como ID.", "",
        "| Candidato | Run UTC | Coordenada solicitada | Centro retornado | CRS documentado | Resolução nominal | Seleção | ID físico |", "|---|---|---|---|---|---|---|---|"]
    for name in ("P9", "P10", "P11"):
        c = package["candidates"][name]
        items = c["items"]
        lines.append(f"| {name} | {c['run']} | {c['requested_coordinates']} | {c['returned_coordinates']} | {items['crs']['status']} WGS84 | {items['nominal_model_resolution']['status']} {items['nominal_model_resolution']['value']} | {c['cell_selection_requested']} | {items['physical_cell_id']['status']} |")
    lines += ["", "## Classificação por par", "", "| Par | Localização reportada | Equivalência física | Fundamentação |", "|---|---|---|---|"]
    for pair in package["pairs"]:
        physical = pair["physical_grid_equivalence"]
        lines.append(f"| {pair['pair']} | {pair['reported_location_equivalence']['status']} | {physical['classification']} | CRS/resolução nominal documentados; identificador físico ausente. |")
    lines += ["", "## Evidência e proveniência espacial", ""]
    for name in ("P9", "P10", "P11"):
        c = package["candidates"][name]
        lines += [f"### {name}", "",
            f"- RAW: `{c['source_files'][0]['path']}` — SHA-256 `{c['source_files'][0]['sha256']}`.",
            f"- Staging: `{c['source_files'][1]['path']}` — SHA-256 `{c['source_files'][1]['sha256']}`.",
            f"- RAW/staging: `{c['raw_staging_spatial_crosscheck']['status']}`; vínculo primário: `{c['primary_link_status']}`.",
            f"- Coordenadas solicitadas: `{c['requested_coordinates']}`; retornadas: `{c['returned_coordinates']}`; elevação reportada: `{c['returned_elevation']}` m.",
            f"- CRS: `{c['items']['crs']['status']}` ({c['items']['crs']['value']}); resolução nominal: `{c['items']['nominal_model_resolution']['status']}` ({c['items']['nominal_model_resolution']['value']}).",
            f"- Célula física: `{c['items']['physical_cell_id']['status']}`; seleção `land`: `{c['items']['cell_selection']['status']}`; regra exata/índice: `{c['items']['rounding_or_cell_index']['status']}`.", ""]
    lines += ["## Fonte técnica oficial", ""]
    for item in package["spatial_contract"]["official_documentation"]:
        lines.append(f"- [{item['title']}]({item['url']}) (acesso {item['accessed_date']}): {item['claim']}")
    lines += ["", "A documentação explica a semântica geral. A associação a cada candidato foi feita somente quando o modelo e os campos correspondentes estão presentes em RAW primário ligado por hash/conteúdo ao staging.", "",
        "## Governança e pendências", "",
        f"- Decisões preservadas: `{package['governance']['pair_decisions_preserved']}`.",
        f"- Resultado global: `{package['governance']['global_decision_preserved']}`.",
        f"- Comparação quantitativa: `{package['governance']['quantitative_comparison_preserved']}`.",
        f"- COND-03: {package['governance']['COND-03']['assessment']}",
        f"- IMP-03: {package['governance']['IMP-03']['assessment']}", "",
        "Nenhum par foi declarado apto. A localização reportada equivalente não demonstra identidade física da grade nem altera a governança.", "",
        "## Testes", ""]
    for item in package.get("test_results", []):
        lines.append(f"- `{item['suite']}`: **{item['resultado']}** ({item.get('resumo', 'sem resumo')}).")
    lines += ["", "## Limitações", "", *[f"- {x}" for x in package["limitations"]], ""]
    return "\n".join(lines)


def write_wp03_artifacts(repo_root: Path, output_dir: Path, package: dict[str, Any],
                         *, test_evidence: list[dict[str, Any]]) -> dict[str, Any]:
    """Write new WP-03 versioned files exclusively; never replace existing artifacts."""
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {key: output_dir / name for key, name in WP03_OUTPUTS.items()}
    existing = [str(path) for path in paths.values() if path.exists()]
    if existing:
        raise ArtifactError(f"WP-03 output overwrite blocked: {existing}")
    canonical = paths["canonical"]
    canonical.write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report_text = wp03_markdown(package)
    paths["report"].write_text(report_text, encoding="utf-8")
    index = {"version": "1.0", "canonical_json": canonical.relative_to(repo_root).as_posix(),
        "report": paths["report"].relative_to(repo_root).as_posix(),
        "integrity_manifest": paths["manifest"].relative_to(repo_root).as_posix(),
        "execution_evidence": paths["execution"].relative_to(repo_root).as_posix(),
        "reconciler": "tools/pvca01_1_conciliacao_governanca.py",
        "candidate_sources": {name: candidate["source_files"] for name, candidate in package["candidates"].items()},
        "documentation": package["spatial_contract"]["official_documentation"]}
    paths["index"].write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    output_hashes = {key: sha256_file(paths[key]) for key in ("canonical", "report", "index")}
    evidence = {"schema": "pvca01_1_evidencia_execucao_wp03.v1",
        "generated_utc": package["identification"]["generated_utc"],
        "branch_and_commit": None,
        "test_runs": test_evidence,
        "deliverables_written": [{"path": path.relative_to(repo_root).as_posix(),
                                  "sha256": None if key == "execution" else output_hashes[key],
                                  "hash_status": "SELF_HASH_OMITTED" if key == "execution" else "HASHED",
                                  "size_bytes": None if key == "execution" else path.stat().st_size}
                                 for key, path in paths.items() if key != "manifest"],
        "database_accessed": False, "migrations_executed": False,
        "source_evidence_modified": False, "scientific_decisions_modified": False}
    paths["execution"].write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sources = list(package["scope"]["sources"])
    output_entries = []
    for key, path in paths.items():
        if key == "manifest":
            continue
        output_entries.append({"path": path.relative_to(repo_root).as_posix(),
            "size_bytes": path.stat().st_size, "sha256": sha256_file(path),
            "file_type": path.suffix.lstrip("."), "role": f"WP03_{key.upper()}",
            "validation_status": "JSON_VALIDATED" if path.suffix == ".json" else "DERIVED_FROM_CANONICAL_JSON" if key == "report" else "HASHED"})
    manifest = {"schema": "pvca01_1_manifesto_integridade_pacote_c.v1",
        "generated_utc": package["identification"]["generated_utc"],
        "self_hash": "EXCLUDED_FROM_SELF_REFERENTIAL_MANIFEST",
        "source_files": [{"path": x["path"], "size_bytes": x["size_bytes"], "sha256": x["sha256"],
                          "role": x["role"], "validation_status": x["status"]} for x in sources],
        "deliverables": output_entries}
    paths["manifest"].write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Syntax-validate all JSON deliverables, then verify each manifest-listed output hash.
    for key in ("canonical", "index", "execution", "manifest"):
        json.loads(paths[key].read_text(encoding="utf-8"))
    verification = [{"path": entry["path"], "status": "CONFERE" if sha256_file(repo_root / entry["path"]) == entry["sha256"] else "DIVERGENTE"}
                    for entry in output_entries]
    if any(item["status"] != "CONFERE" for item in verification):
        raise ArtifactError("WP-03 deliverable hash verification failed")
    return {"paths": {key: str(path) for key, path in paths.items()},
        "hashes": {key: sha256_file(path) for key, path in paths.items()},
        "manifest_verification": verification}


def validate_wp03_artifacts(repo_root: Path, output_dir: Path) -> dict[str, Any]:
    """Validate WP-03 canonical JSON, the derived report, governance, and hashes."""
    paths = {key: output_dir / name for key, name in WP03_OUTPUTS.items()}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise ArtifactError(f"WP-03 deliverables missing: {missing}")
    package = json.loads(paths["canonical"].read_text(encoding="utf-8"))
    manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    if paths["report"].read_text(encoding="utf-8") != wp03_markdown(package):
        raise ArtifactError("WP-03 Markdown is not derived from canonical JSON")
    if set(package.get("candidates", {})) != {"P9", "P10", "P11"}:
        raise ArtifactError("WP-03 candidate set is incomplete")
    if package["governance"].get("global_decision_preserved") != "NENHUM_PAR_APTO":
        raise ArtifactError("Frozen global scientific decision changed")
    if package["governance"].get("quantitative_comparison_preserved") != "BLOQUEADA":
        raise ArtifactError("Frozen quantitative comparison gate changed")
    if any(item["scientific_pair_decision_preserved"] != "NAO_APTO" for item in package["pairs"]):
        raise ArtifactError("A pair was promoted by WP-03")
    hashes = []
    for item in manifest.get("deliverables", []):
        target = repo_root / item["path"]
        observed = sha256_file(target) if target.is_file() else None
        status = "CONFERE" if observed == item.get("sha256") else "DIVERGENTE"
        hashes.append({"path": item["path"], "status": status, "sha256": observed})
    if len(hashes) != 4 or any(item["status"] != "CONFERE" for item in hashes):
        raise ArtifactError("WP-03 manifest hashes failed validation")
    return {"status": "VALIDO", "json_validated": True, "markdown_derived": True,
            "governance_preserved": True, "deliverable_hashes": hashes}


WP04_REQUIRED_REFERENCES = (
    "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json",
    "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json",
    "research_outputs/MP-01.24.1/registro_pendencias_mp0124_3.json",
    "research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json",
    "research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json",
    "research_outputs/MP-01.24.1/WP-02/pacote_b_proveniencia_auditoria_integral_v3.json",
    "research_outputs/MP-01.24.1/WP-02/relatorio_pacote_b_proveniencia_auditoria_integral_v3.md",
    "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json",
    "research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json",
    "research_outputs/MP-01.24.1/WP-03/pacote_c_identidade_equivalencia_espacial_v1.json",
    "research_outputs/MP-01.24.1/WP-03/relatorio_pacote_c_identidade_equivalencia_espacial_v1.md",
    "research_outputs/MP-01.24.1/WP-03/manifesto_integridade_pacote_c_v1.json",
    "research_outputs/MP-01.24.1/WP-03/indice_referencias_pacote_c_v1.json",
    "research_outputs/MP-01.24.1/WP-03/evidencia_execucao_wp03_v1.json",
    "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V4_20261128.json",
    SPATIAL_TEMPORAL_V5,
    PRIMARY_LINK_MANIFEST,
    PRIMARY_EVIDENCE_REPORT,
    P9_PRIMARY_RAW,
    P9_CANONICAL_STAGING,
    *[path for pair in PRIMARY_PAIR_ARTIFACTS.values() for path in pair],
    "research_outputs/PVCA-01.1/staging_p9_resultado.json",
    "research_outputs/PVCA-01.1/P10/staging_p10_resultado.json",
    "research_outputs/PVCA-01.1/P11/staging_p11_resultado.json",
)

WP04_OUTPUTS = {
    "canonical": "pacote_d_compatibilidade_temporal_v1.json",
    "report": "relatorio_pacote_d_compatibilidade_temporal_v1.md",
    "manifest": "manifesto_integridade_pacote_d_v1.json",
    "index": "indice_referencias_pacote_d_v1.json",
    "execution": "evidencia_execucao_wp04_v1.json",
}


def _wp04_timestamp(value: Any, timezone_name: Any, *, field: str,
                    documentation: str | None = None) -> dict[str, Any]:
    info = timestamp_info(value, timezone_name)
    if value is None:
        state = "NAO_LOCALIZADO"
    elif info.get("utc"):
        state = "COMPROVADO"
    else:
        state = "INDETERMINADO"
    return {"field": field, "original": value, "timezone_declared": timezone_name,
            "state": state, "parse": info, "documented_semantics": documentation}


def _wp04_run_timestamp(value: Any) -> dict[str, Any]:
    # Keep the source's missing offset visible; apply UTC only from the cited
    # Single Runs API contract for the run parameter.
    item = _wp04_timestamp(value, None, field="run", documentation=
        "Single Runs API defines run as the UTC model initialization datetime.")
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=UTC)
            utc_value = parsed.astimezone(UTC).isoformat()
            item["state"] = "COMPROVADO"
            item["parse"]["utc"] = utc_value
            item["parse"]["normalizacao"] = "UTC aplicado pela semântica documentada do parâmetro run; o valor RAW não contém offset explícito."
            item["parse"]["timestamp_original_ingenuo"] = datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is None
        except ValueError:
            pass
    return item


def _wp04_duration_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (ValueError, OSError):
        return None


def _wp04_horizon(run_utc: str | None, instants_utc: list[str]) -> dict[str, float | None]:
    run_seconds = _wp04_duration_seconds(run_utc)
    hours = [(_wp04_duration_seconds(value) - run_seconds) / 3600
             for value in instants_utc if run_seconds is not None and _wp04_duration_seconds(value) is not None]
    return {"first": min(hours) if hours else None, "last": max(hours) if hours else None,
            "duration": max(hours) - min(hours) if hours else None}


def _wp04_record_reference(path: str, field: str, digest: str | None) -> dict[str, Any]:
    return {"path": path, "field": field, "sha256": digest}


def evaluate_wp04_hash(expected: str | None, observed: str | None) -> str:
    if not expected or not observed:
        return "INDETERMINADO"
    return "COMPROVADO" if expected.lower() == observed.lower() else "CONTRADITORIO"


def evaluate_wp04_source_match(raw_run_utc: str | None, staging_run_utc: str | None,
                               raw_instants: list[str], staging_instants: list[str], *,
                               primary_linked: bool) -> str:
    if (raw_run_utc and staging_run_utc and raw_run_utc != staging_run_utc) or (
            raw_instants and staging_instants and sorted(set(raw_instants)) != sorted(set(staging_instants))):
        return "CONTRADITORIO"
    if not primary_linked or not raw_run_utc or not staging_run_utc or not raw_instants or not staging_instants:
        return "INDETERMINADO"
    return "COMPROVADO"


def evaluate_wp04_window(left_instants: list[str] | None, right_instants: list[str] | None, *,
                         both_primary_linked: bool) -> dict[str, Any]:
    left, right = set(left_instants or []), set(right_instants or [])
    if not both_primary_linked or not left or not right:
        return {"classification": "INDETERMINADA", "common_instants_utc": []}
    common = sorted(left & right)
    if not common:
        status = "SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA"
    elif left == right:
        status = "SOBREPOSICAO_COMPROVADA"
    else:
        status = "SOBREPOSICAO_PARCIAL"
    return {"classification": status, "common_instants_utc": common}


def _wp04_cadence(instants: list[str]) -> dict[str, Any]:
    seconds = [_wp04_duration_seconds(value) for value in instants]
    deltas = [int(b - a) for a, b in zip(seconds, seconds[1:]) if a is not None and b is not None]
    counts = Counter(deltas)
    step = counts.most_common(1)[0][0] if counts else None
    gaps = []
    if step:
        for index, delta in enumerate(deltas):
            if delta > step:
                gaps.append({"before_utc": instants[index], "after_utc": instants[index + 1],
                             "gap_seconds": delta, "missing_steps": max(0, delta // step - 1)})
    return {"frequency_seconds": step, "frequency_counts_seconds": dict(counts), "gaps": gaps}


def _wp04_duplicate_count(values: list[Any]) -> int:
    return len(values) - len(set(values))


def _wp04_candidate(repo_root: Path, phase: str, raw_path: str, stage_path: str,
                    raw: dict[str, Any] | None, rows: list[dict[str, Any]] | None,
                    integrity_status: str, docs: list[dict[str, Any]]) -> dict[str, Any]:
    raw_file, stage_file = repo_root / raw_path, repo_root / stage_path
    raw_hash = sha256_file(raw_file) if raw_file.is_file() else None
    stage_hash = sha256_file(stage_file) if stage_file.is_file() else None
    payload = raw.get("payload", {}) if isinstance(raw, dict) else {}
    params = raw.get("request", {}).get("params", {}) if isinstance(raw, dict) else {}
    hourly = payload.get("hourly", {}) if isinstance(payload, dict) else {}
    timezone_name = payload.get("timezone") if isinstance(payload, dict) else None
    offset = payload.get("utc_offset_seconds") if isinstance(payload, dict) else None
    run_value = raw.get("run") if isinstance(raw, dict) else None
    run_value = run_value or params.get("run")
    stage_rows = rows or []
    stage_tz_values = sorted({str(row.get("timezone")) for row in stage_rows if row.get("timezone") is not None})
    stage_run_values = sorted({str(row.get("run_datetime")) for row in stage_rows if row.get("run_datetime") is not None})
    stage_forecast_rows = [(row.get("forecast_datetime"), row.get("timezone"), row.get("variable"))
                           for row in stage_rows if row.get("forecast_datetime") is not None]
    raw_time_values = hourly.get("time", []) if isinstance(hourly, dict) else []
    raw_time_infos = [_wp04_timestamp(value, timezone_name, field="payload.hourly.time[]")
                      for value in raw_time_values]
    raw_instants = sorted({item["parse"].get("utc") for item in raw_time_infos if item["parse"].get("utc")})
    stage_time_infos = [_wp04_timestamp(value, tz, field="forecast_datetime")
                        for value, tz, _ in stage_forecast_rows]
    stage_instants = sorted({item["parse"].get("utc") for item in stage_time_infos if item["parse"].get("utc")})
    raw_run = _wp04_run_timestamp(run_value)
    raw_stage_run_infos = [_wp04_timestamp(value, tz, field="run_datetime")
                           for value, tz in {(row.get("run_datetime"), row.get("timezone")) for row in stage_rows
                                             if row.get("run_datetime") is not None}]
    raw_stage_run_utc = sorted({item["parse"].get("utc") for item in raw_stage_run_infos if item["parse"].get("utc")})
    stage_run_utc = raw_stage_run_utc[0] if len(raw_stage_run_utc) == 1 else None
    raw_run_utc = raw_run["parse"].get("utc")
    run_consistent = bool(raw_run_utc and stage_run_utc and raw_run_utc == stage_run_utc)
    timeline_equal = bool(raw_instants and stage_instants and raw_instants == stage_instants)
    time_mismatch = bool(raw_instants and stage_instants and not timeline_equal)

    # Duplicate forecast instants are assessed per variable; long-form rows for
    # different variables at one hour are expected and are not duplicates.
    raw_time_duplicates = _wp04_duplicate_count(raw_time_values)
    stage_keys = [(item["parse"].get("utc"), variable) for item, (_, _, variable) in zip(stage_time_infos, stage_forecast_rows)]
    duplicate_stage_keys = _wp04_duplicate_count(stage_keys)

    cadence_info = _wp04_cadence(raw_instants)
    horizon = _wp04_horizon(raw_run_utc, raw_instants)
    horizon_hours = [value for value in (horizon["first"], horizon["last"]) if value is not None]
    raw_variable_counts = {key: len(value) for key, value in hourly.items()
                           if key != "time" and isinstance(value, list)}
    source_match = evaluate_wp04_source_match(raw_run_utc, stage_run_utc, raw_instants,
        stage_instants, primary_linked=integrity_status == "COMPROVADO")
    raw_reference = _wp04_record_reference(raw_path, "run/payload.hourly.time", raw_hash)
    stage_reference = _wp04_record_reference(stage_path, "run_datetime/forecast_datetime/timezone", stage_hash)
    doc_reference = [{"title": item["title"], "url": item["url"], "accessed_date": item["accessed_date"],
                      "claim": item["claim"]} for item in docs]
    linked = integrity_status == "COMPROVADO" and source_match == "COMPROVADO"
    run_set_ok = len(raw_stage_run_utc) == 1 and all(item["state"] == "COMPROVADO" for item in raw_stage_run_infos)
    timestamp_ok = bool(raw_instants and len(raw_time_infos) == len(raw_instants)
                        and all(item["state"] == "COMPROVADO" for item in raw_time_infos)
                        and raw_run["state"] == "COMPROVADO" and run_set_ok)
    tz_ok = bool(timezone_name and offset is not None and len(stage_tz_values) == 1
                 and stage_tz_values[0].upper() in {str(timezone_name).upper(), "UTC" if str(timezone_name).upper() == "GMT" else str(timezone_name).upper()})
    timeline = raw_instants if linked else []
    classifications = {
        "temporal_integrity": {"status": "COMPROVADO" if linked and not raw_time_duplicates and not duplicate_stage_keys else "CONTRADITORIO" if source_match == "CONTRADITORIO" or raw_time_duplicates or duplicate_stage_keys else "INDETERMINADO",
            "evidence": [raw_reference, stage_reference], "justification": "Integridade temporal exige vínculo RAW/staging, run conciliado e sequência temporal coerente."},
        "temporal_provenance": {"status": "COMPROVADO" if linked and isinstance(raw, dict) and raw.get("http_status") == 200 else "INDETERMINADO",
            "evidence": [raw_reference, _wp04_record_reference(PRIMARY_LINK_MANIFEST, "pacotes." + phase, sha256_file(repo_root / PRIMARY_LINK_MANIFEST) if (repo_root / PRIMARY_LINK_MANIFEST).is_file() else None)],
            "justification": "Resposta original e vínculo de proveniência disponíveis; proveniência declarada no RAW permanece separada do endpoint e do manifesto."},
        "timestamp_validity": {"status": "COMPROVADO" if timestamp_ok else "INDETERMINADO",
            "evidence": [raw_reference, stage_reference, *doc_reference], "justification": "run e forecast_datetime foram analisados separadamente; horários sem offset não foram presumidos sem timezone declarado ou sem semântica UTC documentada."},
        "timezone_declaration": {"status": "PARCIALMENTE_COMPROVADO" if tz_ok else "INDETERMINADO",
            "evidence": [raw_reference, stage_reference], "justification": "Timezone e offset registrados no payload e staging; convenções lexicais distintas permanecem visíveis nos valores originais."},
        "temporal_coverage": {"status": "COMPROVADO" if linked and timeline and not cadence_info["gaps"] and not raw_time_duplicates and not duplicate_stage_keys else "INDETERMINADO",
            "evidence": [raw_reference, stage_reference], "justification": "Cobertura deriva dos instantes horários presentes e conciliados entre resposta original e staging."},
        "forecast_horizon": {"status": "COMPROVADO" if linked and horizon_hours else "INDETERMINADO",
            "evidence": [raw_reference, stage_reference, *doc_reference], "justification": "Horizonte calculado como forecast_datetime menos run_datetime UTC, sem deslocar instantes."},
        "raw_staging_consistency": {"status": source_match, "evidence": [raw_reference, stage_reference],
            "justification": "Compara conjuntos de forecast_datetime UTC e run_datetime após parsing; o vínculo de conteúdo/hash existente também é exigido."},
    }
    run_status = raw_run.get("state")
    return {"candidate": phase, "raw_file": raw_reference, "staging_file": stage_reference,
        "primary_link_status": integrity_status, "raw_staging_temporal_match": source_match,
        "run_datetime": {"raw": raw_run, "staging_values": stage_run_values,
            "staging_utc_values": raw_stage_run_utc, "consistent": run_consistent,
            "time_reference_utc": "Single Runs API run parameter is UTC initialization; source value remains unchanged."},
        "forecast_datetime": {"raw_samples": [item["original"] for item in raw_time_infos[:2]],
            "staging_samples": sorted({str(value) for value, _, _ in stage_forecast_rows})[:2],
            "raw_representation": "offset explícito" if any("Z" in str(x) or "+" in str(x)[10:] or "-" in str(x)[10:] for x in raw_time_values) else "sem offset explícito",
            "declared_timezone": timezone_name, "utc_offset_seconds": offset,
            "raw_distinct_instants": len(raw_instants), "staging_distinct_instants": len(stage_instants)},
        "reference_run_utc": raw_run_utc if run_status == "COMPROVADO" else None,
        "horizon_hours": horizon,
        "record_counts": {"staging_rows": len(stage_rows), "raw_hourly_times": len(raw_time_values),
            "raw_records_expected": sum(raw_variable_counts.values()), "raw_hourly_variables": raw_variable_counts,
            "forecast_instants_proven": len(timeline)},
        "window_utc": {"start": timeline[0] if timeline else None, "end": timeline[-1] if timeline else None,
            "instants": timeline, "duration_seconds": (_wp04_duration_seconds(timeline[-1]) - _wp04_duration_seconds(timeline[0])) if len(timeline) > 1 else 0 if timeline else None},
        "cadence": cadence_info, "duplicates": {"raw_time_values": raw_time_duplicates,
            "staging_timestamp_variable_keys": duplicate_stage_keys}, "classifications": classifications}


def _wp04_pair(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    left_times = set(left["window_utc"]["instants"])
    right_times = set(right["window_utc"]["instants"])
    left_linked = left["classifications"]["temporal_integrity"]["status"] == "COMPROVADO"
    right_linked = right["classifications"]["temporal_integrity"]["status"] == "COMPROVADO"
    common = sorted(left_times & right_times) if left_linked and right_linked else []
    if not left_linked or not right_linked or not left_times or not right_times:
        status = "INDETERMINADA"
    elif not common:
        status = "SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA"
    elif left_times == right_times:
        status = "SOBREPOSICAO_COMPROVADA"
    else:
        status = "SOBREPOSICAO_PARCIAL"
    left_run, right_run = left.get("reference_run_utc"), right.get("reference_run_utc")
    left_epoch, right_epoch = _wp04_duration_seconds(left_run), _wp04_duration_seconds(right_run)
    left_horizon, right_horizon = left["horizon_hours"], right["horizon_hours"]
    return {"pair": f"{left['candidate']}/{right['candidate']}", "classification": status,
        "verified_common_instants_utc": common,
        "intersection": {"start": common[0] if common else None, "end": common[-1] if common else None,
            "instant_count": len(common), "duration_seconds": _wp04_duration_seconds(common[-1]) - _wp04_duration_seconds(common[0]) if len(common) > 1 else 0 if common else None},
        "window_intersection_is_current_records_only": True,
        "run_difference_seconds_left_minus_right": left_epoch - right_epoch if left_epoch is not None and right_epoch is not None else None,
        "horizon_difference_hours": {"start_left_minus_right": left_horizon["first"] - right_horizon["first"] if left_horizon["first"] is not None and right_horizon["first"] is not None else None,
            "end_left_minus_right": left_horizon["last"] - right_horizon["last"] if left_horizon["last"] is not None and right_horizon["last"] is not None else None},
        "source_evidence": [left["raw_file"], left["staging_file"], right["raw_file"], right["staging_file"]],
        "scientific_pair_decision_preserved": "NAO_APTO", "scientific_eligibility": "NOT_EVALUATED_BY_TEMPORAL_OVERLAP",
        "quantitative_comparison": "BLOQUEADA",
        "interpretation_limit": "A ausência nas janelas arquivadas não declara incompatibilidade permanente entre fontes/modelos."}


def build_wp04_temporal_package(repo_root: Path, *, generated_utc: str | None = None,
                               test_results: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    root = repo_root.resolve()
    contract = build_spatial_temporal_contract_report(root, generated_utc=generated_utc)
    rows_by_phase, raw_docs = _contract_phase_rows(root)
    primary = inspect_primary_acquisition_pair(root)
    docs = [{"title": "Open-Meteo Single Runs API", "url": OPEN_METEO_SINGLE_RUNS_DOC,
        "version": "documentation page; no release number displayed", "accessed_date": "2026-12-01",
        "claim": "run identifies the UTC initialization datetime; valid forecast outputs are distinct from initialization time."}]
    candidates = {}
    for phase in ("P9", "P10", "P11"):
        if phase == "P9":
            raw_path, stage_path = P9_PRIMARY_RAW, P9_CANONICAL_STAGING
            integrity = contract["fases"]["P9"]["integridade_correspondencia_raw_staging"]["status"]
        else:
            raw_path, stage_path = PRIMARY_PAIR_ARTIFACTS[phase]
            integrity = "COMPROVADO" if primary.get("fases", {}).get(phase, {}).get("status") == "EVIDENCIA_PRIMARIA_CONFERIDA" else "INDETERMINADO"
        raw = raw_docs.get(phase)
        candidates[phase] = _wp04_candidate(root, phase, raw_path, stage_path, raw,
            rows_by_phase.get(phase), integrity, docs)
    pairs = [_wp04_pair(candidates[a], candidates[b]) for a, b in (("P9", "P10"), ("P9", "P11"), ("P10", "P11"))]
    wp03_manifest_path = root / "research_outputs/MP-01.24.1/WP-03/manifesto_integridade_pacote_c_v1.json"
    wp02_manifest_path = root / "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json"
    wp03_integrity = validate_wp03_artifacts(root, wp03_manifest_path.parent) if wp03_manifest_path.is_file() else {"status": "AUSENTE"}
    wp02_integrity = _wp03_wp02_integrity(root)
    sources = []
    for relative in sorted(set(WP04_REQUIRED_REFERENCES)):
        path = root / relative
        sources.append({"path": relative, "status": "PRESENTE" if path.is_file() else "AUSENTE",
            "size_bytes": path.stat().st_size if path.is_file() else None,
            "sha256": sha256_file(path) if path.is_file() else None})
    plan_path = root / "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json"
    matrix_path = root / "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    matrix = json.loads(matrix_path.read_text(encoding="utf-8-sig"))
    decisions = {item.get("par"): item.get("decisao_consolidada") for item in matrix.get("pares", [])}
    governance = {"pair_decisions_preserved": decisions, "global_decision_preserved": plan.get("decisao_global"),
        "quantitative_comparison_preserved": "BLOQUEADA" if plan.get("comparacao_quantitativa_autorizada") is False else "UNCONFIRMED",
        "COND-04": {"plan_status": "PENDENTE_DE_EVIDENCIA", "assessment": "PENDENTE_NAO_SATISFEITA: as três janelas atuais não se intersectam; adequação da janela requer desenho e aprovação metodológica WP-01."},
        "IMP-01": {"status": "CONFIRMADO_NAS_JANELAS_DOCUMENTADAS", "assessment": "As janelas verificadas não se sobrepõem; esta conclusão é limitada aos registros atuais e não implica incompatibilidade permanente."},
        "IMP-04": {"status": "PARCIALMENTE_REDUZIDO", "assessment": "run e forecast_datetime são parseáveis e ligados aos registros; representação sem offset no RAW e DM-06 pendente impedem homologar convenção temporal."},
        "methodological_decisions_DM06_DM07": "PENDENTE_DE_DEFINICAO",
        "scientific_approval": False, "pair_decisions_not_promoted": True}
    return {"schema": "pvca01_1_pacote_d_compatibilidade_temporal.v1",
        "identification": {"mission": "MP-01.24 / WP-04", "package": "D", "version": "1.0",
            "generated_utc": generated_utc or datetime.now(UTC).isoformat(), "canonical": WP04_OUTPUTS["canonical"]},
        "integrity": {"WP02_v3": wp02_integrity, "WP03_v1": wp03_integrity,
            "WP03_manifest_sha256": sha256_file(wp03_manifest_path) if wp03_manifest_path.is_file() else None},
        "scope": {"candidates": ["P9", "P10", "P11"], "sources": sources,
            "missing_references": [item["path"] for item in sources if item["status"] == "AUSENTE"]},
        "time_contract": {"run_datetime": "model initialization reference; source string preserved", "forecast_datetime": "valid time represented by each hourly output", "timezone_policy": "timestamp with explicit offset is normalized; naive values are normalized only when a timezone is explicitly declared or official run semantics establish UTC", "no_interpolation_or_shifting": True, "official_documentation": docs},
        "candidates": candidates, "pairs": pairs, "governance": governance,
        "reconciler_reference": {"existing_contract_schema": contract["schema"],
            "prior_temporal_pair_statuses": [{"pair": x["par"], "status": x["validade_temporal_comum"]["status"]} for x in contract["conclusao_por_par"]]},
        "test_results": test_results or [],
        "limitations": ["Current valid-time windows are only 48 hourly instants per candidate and span 2 days; the report does not generalize beyond these archived runs.",
            "The RAW stores forecast timestamps without explicit ISO offset and declares GMT with UTC offset zero; run uses the documented UTC run parameter semantics.",
            "WP-01 DM-06 and DM-07 remain pending, so this audit does not approve the scientific temporal convention or comparison window.",
            "No interpolation, artificial window, timestamp shift, or comparative metrics were used."]}


def wp04_markdown(package: dict[str, Any]) -> str:
    lines = ["# MP-01.24 / WP-04 — Compatibilidade temporal", "",
        f"Gerado UTC: {package['identification']['generated_utc']}", "",
        "## Resumo", "", "As janelas foram calculadas com forecast_datetime efetivamente presente em RAW e staging vinculados. A ausência de interseção refere-se somente a estes registros e não implica incompatibilidade permanente. Nenhuma métrica foi calculada e as decisões de elegibilidade foram preservadas.", "",
        "| Candidato | Run UTC | Janela válida UTC | Instantes | Registros | Cadência | Horizonte (h) | Integridade temporal |", "|---|---|---|---:|---:|---|---|---|"]
    for phase in ("P9", "P10", "P11"):
        item = package["candidates"][phase]
        lines.append(f"| {phase} | {item['reference_run_utc']} | {item['window_utc']['start']} – {item['window_utc']['end']} | {item['window_utc']['instants'] and len(item['window_utc']['instants']) or 0} | {item['record_counts']['staging_rows']} | {item['cadence']['frequency_seconds']} s | {item['horizon_hours']['first']}–{item['horizon_hours']['last']} | {item['classifications']['temporal_integrity']['status']} |")
    lines += ["", "## Compatibilidade entre pares", "", "| Par | Interseção | Duração | Run (segundos, lado esquerdo − direito) | Horizonte (diferença em horas) | Decisão científica |", "|---|---|---:|---:|---|---|"]
    for pair in package["pairs"]:
        inter = pair["intersection"]
        lines.append(f"| {pair['pair']} | {pair['classification']} ({inter['start']} – {inter['end']}) | {inter['duration_seconds']} | {pair['run_difference_seconds_left_minus_right']} | {pair['horizon_difference_hours']} | {pair['scientific_pair_decision_preserved']} |")
    lines += ["", "## Evidência por candidato", ""]
    for phase in ("P9", "P10", "P11"):
        item = package["candidates"][phase]
        lines += [f"### {phase}", "", f"- RAW `{item['raw_file']['path']}` SHA-256 `{item['raw_file']['sha256']}`.", f"- Staging `{item['staging_file']['path']}` SHA-256 `{item['staging_file']['sha256']}`.", f"- Vínculo primário: `{item['primary_link_status']}`; conciliação temporal RAW/staging: `{item['raw_staging_temporal_match']}`.", f"- Run RAW: `{item['run_datetime']['raw']['original']}`; staging: `{item['run_datetime']['staging_values']}`; UTC: `{item['reference_run_utc']}`.", f"- Representação forecast RAW: {item['forecast_datetime']['raw_representation']}; timezone `{item['forecast_datetime']['declared_timezone']}`, offset `{item['forecast_datetime']['utc_offset_seconds']}` s.", f"- Registros staging: {item['record_counts']['staging_rows']}; instantes válidos comprovados: {len(item['window_utc']['instants'])}; duplicidades: `{item['duplicates']}`; lacunas: `{item['cadence']['gaps']}`.", "- Classificações: " + "; ".join(f"`{key}={value['status']}`" for key, value in item["classifications"].items()), ""]
    lines += ["## Documentação oficial", ""]
    for doc in package["time_contract"]["official_documentation"]:
        lines.append(f"- [{doc['title']}]({doc['url']}) (acesso {doc['accessed_date']}): {doc['claim']}")
    lines += ["", "## Governança", "", f"- Decisões por par: `{package['governance']['pair_decisions_preserved']}`.", f"- Global: `{package['governance']['global_decision_preserved']}`; quantitativo: `{package['governance']['quantitative_comparison_preserved']}`.", f"- COND-04: {package['governance']['COND-04']['assessment']}", f"- IMP-01: {package['governance']['IMP-01']['assessment']}", f"- IMP-04: {package['governance']['IMP-04']['assessment']}", "", "## Testes", ""]
    lines.extend(f"- `{item['suite']}`: **{item['resultado']}** — {item.get('summary', 'sem resumo')}" for item in package.get("test_results", []))
    lines += ["", "## Limitações", "", *[f"- {item}" for item in package["limitations"]], ""]
    return "\n".join(lines)


def write_wp04_artifacts(repo_root: Path, output_dir: Path, package: dict[str, Any], *,
                         test_evidence: list[dict[str, Any]]) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    paths = {key: output_dir / name for key, name in WP04_OUTPUTS.items()}
    existing = [str(path) for path in paths.values() if path.exists()]
    if existing:
        raise ArtifactError(f"WP-04 overwrite blocked: {existing}")
    output_dir.mkdir(parents=True, exist_ok=True)
    paths["canonical"].write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    paths["report"].write_text(wp04_markdown(package), encoding="utf-8")
    index = {"version": "1.0", "canonical_json": paths["canonical"].relative_to(repo_root).as_posix(),
        "report": paths["report"].relative_to(repo_root).as_posix(), "reconciler": "tools/pvca01_1_conciliacao_governanca.py",
        "source_files": package["scope"]["sources"], "official_documentation": package["time_contract"]["official_documentation"]}
    paths["index"].write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    evidence = {"schema": "pvca01_1_evidencia_execucao_wp04.v1", "generated_utc": package["identification"]["generated_utc"],
        "test_runs": test_evidence, "database_accessed": False, "migrations_executed": False,
        "scientific_decisions_modified": False, "source_artifacts_modified": False,
        "branch": subprocess.run(["git", "branch", "--show-current"], cwd=repo_root, capture_output=True, text=True).stdout.strip(),
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True).stdout.strip()}
    paths["execution"].write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entries = []
    for key, path in paths.items():
        if key == "manifest":
            continue
        entries.append({"path": path.relative_to(repo_root).as_posix(), "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path), "role": f"WP04_{key.upper()}",
            "validation_status": "DERIVED_FROM_CANONICAL_JSON" if key == "report" else "HASHED"})
    manifest = {"schema": "pvca01_1_manifesto_integridade_pacote_d.v1", "generated_utc": package["identification"]["generated_utc"],
        "self_hash": "EXCLUDED_FROM_SELF_REFERENTIAL_MANIFEST", "source_files": package["scope"]["sources"], "deliverables": entries}
    paths["manifest"].write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"paths": {key: str(path) for key, path in paths.items()}, "hashes": {key: sha256_file(path) for key, path in paths.items()}}


def validate_wp04_artifacts(repo_root: Path, output_dir: Path) -> dict[str, Any]:
    paths = {key: output_dir / name for key, name in WP04_OUTPUTS.items()}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise ArtifactError(f"WP-04 deliverables missing: {missing}")
    package = json.loads(paths["canonical"].read_text(encoding="utf-8"))
    manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    if paths["report"].read_text(encoding="utf-8") != wp04_markdown(package):
        raise ArtifactError("WP-04 Markdown is not derived from canonical JSON")
    if set(package["candidates"]) != {"P9", "P10", "P11"} or len(package["pairs"]) != 3:
        raise ArtifactError("WP-04 candidate/pair coverage incomplete")
    if package["governance"]["global_decision_preserved"] != "NENHUM_PAR_APTO" or package["governance"]["quantitative_comparison_preserved"] != "BLOQUEADA":
        raise ArtifactError("WP-04 changed frozen governance decision")
    if any(pair["scientific_pair_decision_preserved"] != "NAO_APTO" for pair in package["pairs"]):
        raise ArtifactError("WP-04 promoted a scientific pair")
    hashes = []
    for entry in manifest.get("deliverables", []):
        target = repo_root / entry["path"]
        actual = sha256_file(target) if target.is_file() else None
        hashes.append({"path": entry["path"], "status": "CONFERE" if actual == entry.get("sha256") else "DIVERGENTE", "sha256": actual})
    if len(hashes) != 4 or any(item["status"] != "CONFERE" for item in hashes):
        raise ArtifactError("WP-04 manifest hash verification failed")
    for key in ("canonical", "index", "execution", "manifest"):
        json.loads(paths[key].read_text(encoding="utf-8"))
    return {"status": "VALIDO", "json_validated": True, "markdown_derived": True,
        "governance_preserved": True, "deliverable_hashes": hashes}


WP05_DOC_URL = "https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single"
WP05_OUTPUTS = {
    "canonical": "pacote_e_variaveis_unidades_disponibilidade_v1.json",
    "report": "relatorio_pacote_e_variaveis_unidades_disponibilidade_v1.md",
    "manifest": "manifesto_integridade_pacote_e_v1.json",
    "index": "indice_referencias_pacote_e_v1.json",
    "execution": "evidencia_execucao_wp05_v1.json",
}
WP05_REQUIRED_REFERENCES = (
    "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json",
    "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json",
    "research_outputs/MP-01.24.1/registro_pendencias_mp0124_3.json",
    "research_outputs/MP-01.24.1/WP-01/desenho_governanca_cientifica_v1.md",
    "research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json",
    "research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json",
    "research_outputs/MP-01.24.1/WP-02/pacote_b_proveniencia_auditoria_integral_v3.json",
    "research_outputs/MP-01.24.1/WP-02/relatorio_pacote_b_proveniencia_auditoria_integral_v3.md",
    "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json",
    "research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json",
    "research_outputs/MP-01.24.1/WP-03/pacote_c_identidade_equivalencia_espacial_v1.json",
    "research_outputs/MP-01.24.1/WP-03/relatorio_pacote_c_identidade_equivalencia_espacial_v1.md",
    "research_outputs/MP-01.24.1/WP-03/manifesto_integridade_pacote_c_v1.json",
    "research_outputs/MP-01.24.1/WP-03/indice_referencias_pacote_c_v1.json",
    "research_outputs/MP-01.24.1/WP-03/evidencia_execucao_wp03_v1.json",
    "research_outputs/MP-01.24.1/WP-04/pacote_d_compatibilidade_temporal_v1.json",
    "research_outputs/MP-01.24.1/WP-04/relatorio_pacote_d_compatibilidade_temporal_v1.md",
    "research_outputs/MP-01.24.1/WP-04/manifesto_integridade_pacote_d_v1.json",
    "research_outputs/MP-01.24.1/WP-04/indice_referencias_pacote_d_v1.json",
    "research_outputs/MP-01.24.1/WP-04/evidencia_execucao_wp04_v1.json",
    "research_outputs/PVCA-01.1/ANALISE_INTEGRADA_POS_V8.md",
    "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIAS_PRIMARIAS_P10_P11_20261128_190411.json",
    "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V3_20261128.json",
    "research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V4_20261128.json",
    "research_outputs/PVCA-01.1/matriz_evidencias_consolidada.json",
    "research_outputs/PVCA-01.1/marco_comparativo_p9_p10_v3.json",
    "research_outputs/PVCA-01.1/marco_portal_consolidado_p9_p10_p11_v4_1.json",
    PRIMARY_LINK_MANIFEST,
    PRIMARY_EVIDENCE_REPORT,
    "research_outputs/PVCA-01.1/MANIFESTO_INTEGRACAO_P9.json",
    "research_outputs/PVCA-01.1/P10/manifesto_integracao_p10.json",
    "research_outputs/PVCA-01.1/P11/manifesto_integracao_p11.json",
    "research_outputs/PVCA-01.1/staging_p9_resultado.json",
    "research_outputs/PVCA-01.1/P10/staging_p10_resultado.json",
    "research_outputs/PVCA-01.1/P11/staging_p11_resultado.json",
    P9_PRIMARY_RAW,
    P9_CANONICAL_STAGING,
    *[path for paths in PRIMARY_PAIR_ARTIFACTS.values() for path in paths],
    "tools/pvca01_1_conciliacao_governanca.py",
    "tools/test_pvca01_1_conciliacao_governanca.py",
)


WP05_VARIABLE_DOCUMENTATION = {
    "temperature_2m": {"name": "Temperature (2 m)", "definition": "Air temperature 2 metres above ground.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "relative_humidity_2m": {"name": "Relative Humidity (2 m)", "definition": "Relative humidity; Open-Meteo describes it as calculated from temperature and 2 m dew point for ECMWF.", "valid_time": "instantaneous", "status": "DOCUMENTADA_COM_DERIVACAO_DA_API", "source_derivation": "API derives relative humidity from temperature and dew point; no local calculation was performed."},
    "dew_point_2m": {"name": "Dewpoint (2 m)", "definition": "2 m dew point is identified as an ECMWF native field; the page does not provide a fuller operational definition.", "valid_time": "instantaneous", "status": "PARCIALMENTE_DOCUMENTADA", "source_derivation": None},
    "precipitation": {"name": "Precipitation (rain + snow + showers)", "definition": "Total precipitation (rain, showers, snow), sum for the preceding hour.", "valid_time": "preceding-hour sum", "status": "DOCUMENTADA", "source_derivation": None},
    "wind_speed_10m": {"name": "Wind Speed (10 m)", "definition": "Wind speed at 10 metres above ground; API wind speed is calculated from U and V components.", "valid_time": "instantaneous", "status": "DOCUMENTADA_COM_DERIVACAO_DA_API", "source_derivation": "API derives speed from U/V wind components; no local calculation was performed."},
    "wind_direction_10m": {"name": "Wind Direction (10 m)", "definition": "Wind direction at 10 metres above ground; API direction is calculated from U and V components.", "valid_time": "instantaneous", "status": "DOCUMENTADA_COM_DERIVACAO_DA_API", "source_derivation": "API derives direction from U/V wind components; no local calculation was performed."},
    "pressure_msl": {"name": "Sea Level Pressure", "definition": "Atmospheric air pressure reduced to mean sea level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "surface_pressure": {"name": "Surface Pressure", "definition": "Actual atmospheric pressure at surface level; Open-Meteo documents it as calculated from mean sea-level pressure, 2 m temperature and terrain elevation.", "valid_time": "instantaneous", "status": "DOCUMENTADA_COM_DERIVACAO_DA_API", "source_derivation": "API derivation documented; no local calculation was performed."},
    "cape": {"name": "CAPE", "definition": "Listed as a surface field and ECMWF native field used by the API; the accessed page does not supply a fuller operational definition.", "valid_time": "instantaneous", "status": "PARCIALMENTE_DOCUMENTADA", "source_derivation": None},
    "temperature_850hPa": {"name": "Temperature (850 hPa)", "definition": "Atmospheric temperature at the 850 hPa pressure level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "relative_humidity_850hPa": {"name": "Relative Humidity (850 hPa)", "definition": "Relative humidity at the specified atmospheric pressure level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "geopotential_height_850hPa": {"name": "Geopotential Height (850 hPa)", "definition": "Geopotential height at an atmospheric pressure level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "temperature_500hPa": {"name": "Temperature (500 hPa)", "definition": "Atmospheric temperature at the 500 hPa pressure level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
    "geopotential_height_500hPa": {"name": "Geopotential Height (500 hPa)", "definition": "Geopotential height at an atmospheric pressure level.", "valid_time": "instantaneous", "status": "DOCUMENTADA", "source_derivation": None},
}


def wp05_unit_status(raw_unit: Any, staging_units: list[Any]) -> dict[str, Any]:
    values = [str(value) for value in staging_units if value is not None]
    if raw_unit is None or not values:
        return {"status": "UNIDADE_AUSENTE", "raw_unit": raw_unit, "staging_units": sorted(set(values))}
    if len(set(values)) != 1 or values[0] != str(raw_unit):
        return {"status": "UNIDADE_CONTRADITORIA", "raw_unit": raw_unit, "staging_units": sorted(set(values))}
    return {"status": "UNIDADE_LITERAL_EQUIVALENTE", "raw_unit": raw_unit, "staging_units": sorted(set(values))}


def wp05_reference_status(reference: dict[str, Any] | None) -> str:
    if not reference or not reference.get("path"):
        return "REFERENCIA_NAO_LOCALIZADA"
    if reference.get("status") == "AUSENTE":
        return "REFERENCIA_NAO_LOCALIZADA"
    if not reference.get("sha256"):
        return "HASH_NAO_LOCALIZADO"
    if reference.get("declared_sha256") and evaluate_wp04_hash(reference["declared_sha256"], reference["sha256"]) != "COMPROVADO":
        return "HASH_DIVERGENTE"
    return "REFERENCIA_VERIFICADA"


def wp05_protocol_status(decision: dict[str, Any] | None) -> str:
    if not decision:
        return "PROTOCOLO_NAO_APROVADO"
    if decision.get("situacao") == "APROVADO" and decision.get("responsavel") and decision.get("evidencia_aprovacao"):
        return "PROTOCOLO_APROVADO"
    return "PROTOCOLO_NAO_APROVADO"


def wp05_variable_case(raw_values: list[Any] | None, raw_times: list[Any], staging_rows: list[dict[str, Any]],
                       variable: str, *, raw_unit: Any = None, requested: bool = False,
                       timezone_name: Any = None) -> dict[str, Any]:
    """Synthetic-fixture-safe inventory; never mutates source records or imputes values."""
    field_present = raw_values is not None
    expected = len(raw_times) if field_present or requested else None
    raw_values = raw_values or []
    raw_null = sum(value is None for value in raw_values)
    raw_invalid = sum(value is not None and (not _is_number(value) or isinstance(value, bool)) for value in raw_values)
    raw_map = {}
    for instant, value in zip(raw_times, raw_values):
        info = timestamp_info(instant, timezone_name)
        key = info.get("utc") or str(instant)
        raw_map[key] = value
    selected = [row for row in staging_rows if isinstance(row, dict) and row.get("variable") == variable]
    stage_map = {}
    duplicates = 0
    missing_value_field = 0
    stage_null = 0
    stage_invalid = 0
    mismatches = 0
    available_times = set()
    for row in selected:
        info = timestamp_info(row.get("forecast_datetime"), row.get("timezone", timezone_name))
        key = info.get("utc") or str(row.get("forecast_datetime"))
        if key in stage_map:
            duplicates += 1
        stage_map[key] = row
        if "value" not in row:
            missing_value_field += 1
            continue
        value = row.get("value")
        if value is None:
            stage_null += 1
        elif not _is_number(value) or isinstance(value, bool) or str(row.get("value_status", "NUMERIC")).upper() not in {"NUMERIC", "VALID", "PRESENT"}:
            stage_invalid += 1
        else:
            available_times.add(key)
        if key in raw_map and raw_map[key] != value:
            mismatches += 1
    expected_keys = set(raw_map) if field_present else set()
    if requested and not field_present:
        expected_keys = {timestamp_info(value, timezone_name).get("utc") or str(value) for value in raw_times}
    missing_records = len(expected_keys - set(stage_map))
    extra_records = len(set(stage_map) - expected_keys) if expected_keys else len(stage_map) if not requested else 0
    available = len(available_times)
    availability_pct = (100.0 * available / expected) if expected else None
    valid_raw = len(raw_values) - raw_null - raw_invalid if field_present else None
    return {"field_present_in_raw": field_present, "requested_by_api": requested,
        "expected_records": expected, "raw_records_found": len(raw_values) if field_present else 0,
        "staging_records_found": len(selected), "raw_valid_values": valid_raw,
        "staging_valid_distinct_instants": available, "raw_null_values": raw_null,
        "staging_null_values": stage_null, "missing_value_fields": missing_value_field,
        "invalid_values": raw_invalid + stage_invalid, "missing_records": missing_records,
        "extra_records_outside_expected_window": extra_records, "duplicate_timestamp_variable_records": duplicates,
        "raw_staging_value_mismatches": mismatches,
        "availability_percent": availability_pct,
        "missing_percent": 100.0 * (expected - available) / expected if expected else None,
        "first_available": min(available_times) if available_times else None,
        "last_available": max(available_times) if available_times else None,
        "unit": wp05_unit_status(raw_unit, [row.get("unit") for row in selected]),
        "imputation_performed": False}


def build_wp05_variable_package(repo_root: Path, *, generated_utc: str | None = None,
                               test_results: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    root = repo_root.resolve()
    wp02_integrity = _wp03_wp02_integrity(root)
    wp03_integrity = validate_wp03_artifacts(root, root / "research_outputs/MP-01.24.1/WP-03")
    wp04_integrity = validate_wp04_artifacts(root, root / "research_outputs/MP-01.24.1/WP-04")
    contract = build_spatial_temporal_contract_report(root, generated_utc=generated_utc)
    rows_by_phase, raw_docs = _contract_phase_rows(root)
    primary = inspect_primary_acquisition_pair(root)
    doc = {"title": "ECMWF Weather Forecast API", "url": WP05_DOC_URL,
        "version": "documentation page; no release identifier displayed", "accessed_date": "2026-12-01",
        "sections": ["Hourly Parameter Definition", "Native ECMWF Variables", "Derived Variables", "API Response"],
        "claims": ["hourly fields may be instantaneous or preceding-hour sums", "hourly_units reports the units returned", "API-derived fields and their transformations are identified in the documentation"]}
    candidates = {}
    variable_union = set()
    sources = []
    for phase in ("P9", "P10", "P11"):
        if phase == "P9":
            raw_path, stage_path = P9_PRIMARY_RAW, P9_CANONICAL_STAGING
            link = contract["fases"]["P9"]["integridade_correspondencia_raw_staging"]["status"]
        else:
            raw_path, stage_path = PRIMARY_PAIR_ARTIFACTS[phase]
            link = "COMPROVADO" if primary.get("fases", {}).get(phase, {}).get("status") == "EVIDENCIA_PRIMARIA_CONFERIDA" else "INDETERMINADO"
        raw = raw_docs.get(phase)
        rows = rows_by_phase.get(phase) or []
        payload = raw.get("payload", {}) if isinstance(raw, dict) else {}
        hourly = payload.get("hourly", {}) if isinstance(payload, dict) else {}
        params = raw.get("request", {}).get("params", {}) if isinstance(raw, dict) else {}
        times = hourly.get("time", []) if isinstance(hourly, dict) else []
        requested_vars = [item.strip() for item in str(params.get("hourly", "")).split(",") if item.strip()]
        observed_vars = {key for key, values in hourly.items() if key != "time" and isinstance(values, list)}
        stage_vars = {row.get("variable") for row in rows if row.get("variable") is not None}
        variable_union.update(observed_vars | stage_vars | set(requested_vars))
        variable_cases = {}
        for variable in sorted(observed_vars | stage_vars | set(requested_vars)):
            variable_cases[variable] = wp05_variable_case(hourly.get(variable) if variable in hourly else None,
                times, rows, variable, raw_unit=payload.get("hourly_units", {}).get(variable),
                requested=variable in requested_vars, timezone_name=payload.get("timezone"))
        full_match = _raw_stage_content_match(raw, rows) if isinstance(raw, dict) else {"status": "AUSENCIA_DE_EVIDENCIA"}
        candidates[phase] = {"raw_file": {"path": raw_path, "sha256": sha256_file(root / raw_path)},
            "staging_file": {"path": stage_path, "sha256": sha256_file(root / stage_path)},
            "primary_link_status": link, "raw_staging_content_match": full_match,
            "run_datetime": raw.get("run") if isinstance(raw, dict) else None,
            "timezone": payload.get("timezone"), "utc_offset_seconds": payload.get("utc_offset_seconds"),
            "forecast_instants": len(times), "forecast_window_raw": [times[0], times[-1]] if times else None,
            "staging_records": len(rows), "requested_variables": requested_vars,
            "observed_raw_variables": sorted(observed_vars), "observed_staging_variables": sorted(stage_vars),
            "variable_inventory": variable_cases}
        for path in (raw_path, stage_path):
            file = root / path
            sources.append({"path": path, "status": "PRESENTE" if file.is_file() else "AUSENTE",
                "size_bytes": file.stat().st_size if file.is_file() else None,
                "sha256": sha256_file(file) if file.is_file() else None})

    variable_dictionary = {}
    for variable in sorted(variable_union):
        metadata = WP05_VARIABLE_DOCUMENTATION.get(variable, {"name": None, "definition": None,
            "valid_time": None, "status": "NAO_LOCALIZADA_NA_DOCUMENTACAO_CONSULTADA", "source_derivation": None})
        per_candidate = {phase: candidates[phase]["variable_inventory"].get(variable) for phase in ("P9", "P10", "P11")}
        present_cases = [phase for phase, case in per_candidate.items() if case and case["field_present_in_raw"]]
        unit_values = [per_candidate[phase]["unit"]["raw_unit"] for phase in present_cases]
        unit_match = len(present_cases) == 3 and all(value is not None and value == unit_values[0] for value in unit_values)
        variable_dictionary[variable] = {"identifier_original": variable, "name_original_documented": metadata["name"],
            "definition_documented": metadata["definition"], "definition_status": metadata["status"],
            "documentation_reference": doc, "provider": "Open-Meteo ECMWF Forecast API / ECMWF IFS Open-Data",
            "candidate_ids": present_cases, "required_by_scientific_design": {"status": "NAO_DEFINIDO", "decision_id": "DM-04"},
            "availability_status": "PRESENTE" if present_cases else "NAO_LOCALIZADA_NOS_CANDIDATOS",
            "structural_cross_candidate_alignment": "IDENTIFICADOR_E_UNIDADE_LITERAL_ALINHADOS" if unit_match else "NAO_ALINHADO_OU_INCOMPLETO",
            "scientific_comparability": "NAO_HOMOLOGADA; nomes/unidades não substituem definição e aprovação metodológica",
            "unit_original_by_candidate": {phase: case["unit"] if case else None for phase, case in per_candidate.items()},
            "standardized_unit": None, "transformations_or_conversions": [],
            "source_api_derivation": metadata["source_derivation"], "temporal_nature_documented": metadata["valid_time"],
            "observed_data_type": "NUMERIC" if all((case is None or case["staging_valid_distinct_instants"] + case["staging_null_values"] > 0) for case in per_candidate.values()) else "MISTO_OU_INDETERMINADO",
            "raw_field": f"payload.hourly.{variable}", "raw_unit_field": f"payload.hourly_units.{variable}",
            "staging_fields": {"variable": "variable", "value": "value", "unit": "unit", "value_status": "value_status", "valid_time": "forecast_datetime"},
            "evidence": [{"path": candidates[phase]["raw_file"]["path"], "field": f"payload.hourly.{variable}/hourly_units.{variable}", "sha256": candidates[phase]["raw_file"]["sha256"]}
                for phase in present_cases] + [{"path": candidates[phase]["staging_file"]["path"], "field": "variable/value/unit/value_status/forecast_datetime", "sha256": candidates[phase]["staging_file"]["sha256"]}
                for phase in present_cases]}

    sources_by_path = {path: role for path, role in ((x, "mission_or_prior_package") for x in WP05_REQUIRED_REFERENCES)}
    source_records = []
    for relative in sorted(sources_by_path):
        file = root / relative
        source_records.append({"path": relative, "status": "PRESENTE" if file.is_file() else "AUSENTE",
            "size_bytes": file.stat().st_size if file.is_file() else None,
            "sha256": sha256_file(file) if file.is_file() else None, "role": sources_by_path[relative]})
    sources.extend(source_records)
    source_records = list({item["path"]: item for item in sources}.values())

    protocol = json.loads((root / "research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json").read_text(encoding="utf-8-sig"))
    decision_map = {item["id"]: item for item in protocol.get("decisoes", [])}
    absence_protocol = wp05_protocol_status(decision_map.get("DM-10"))
    plan = json.loads((root / "research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json").read_text(encoding="utf-8-sig"))
    matrix = json.loads((root / "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json").read_text(encoding="utf-8-sig"))
    pair_decisions = {item.get("par"): item.get("decisao_consolidada") for item in matrix.get("pares", [])}
    protocol_proposal = {"status": absence_protocol, "decision_record": {"path": "research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json",
            "sha256": sha256_file(root / "research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json"),
            "field": "decisoes[DM-10].situacao/evidencia_aprovacao"},
        "proposal_not_authorized": True, "imputation_performed": False, "quantitative_comparison_authorized": False,
        "immediate_handling_proposal": "Preserve each null as MISSING; report availability denominators explicitly; do not impute or interpret missing as zero.",
        "alternatives_for_responsible_scientific_decision": [
            {"option": "MANTER_MISSING_E_EXCLUIR_APENAS_DA_METRICA_QUE_EXIGE_VALOR", "consequence": "reduces n; may bias estimates if missingness is informative; requires a preapproved denominator and rule"},
            {"option": "CASOS_COMPLETOS", "consequence": "simplifies paired analysis but discards valid observations and can select a biased subset"},
            {"option": "IMPUTACAO_INTERPOLACAO_OU_ZERO", "consequence": "can fabricate weather values or treat an unknown as no precipitation; not authorized and not applied"}],
        "approval_required_from": "responsável científico competente registrado no WP-01"}
    return {"schema": "pvca01_1_pacote_e_variaveis_unidades_disponibilidade.v1",
        "identification": {"mission": "MP-01.24.1 / WP-05", "package": "E", "version": "1.0",
            "generated_utc": generated_utc or datetime.now(UTC).isoformat(), "canonical": WP05_OUTPUTS["canonical"]},
        "integrity": {"WP02_v3": wp02_integrity, "WP03_v1": wp03_integrity, "WP04_v1": wp04_integrity},
        "scope": {"candidates": ["P9", "P10", "P11"], "sources": source_records,
            "missing_references": [item["path"] for item in source_records if item["status"] == "AUSENTE"]},
        "methodological_requirements": {"required_variables": {"status": "NAO_DEFINIDAS", "decision": "DM-04", "evidence": "WP-01 registra pendência; nenhum campo é inferido como requisito científico."},
            "definitions_and_units": {"status": "PENDENTE_DE_APROVACAO", "decision": "DM-05"},
            "absence_protocol": protocol_proposal},
        "source_documentation": doc, "variable_dictionary": variable_dictionary,
        "candidates": candidates,
        "governance": {"pair_decisions_preserved": pair_decisions, "global_decision_preserved": plan.get("decisao_global"),
            "quantitative_comparison_preserved": "BLOQUEADA" if plan.get("comparacao_quantitativa_autorizada") is False else "UNCONFIRMED",
            "COND-05": {"status": "PENDENTE_DE_EVIDENCIA_E_APROVACAO", "reason": "Required variables, scientific definitions, unit policy and absence protocol are not approved in WP-01."},
            "IMP-06": {"status": "CONFIRMADO_E_QUANTIFICADO", "reason": "One null precipitation observation is verified per candidate; variable/unit suitability is still unhomologated."},
            "scientific_approval": False, "no_pair_promotion": True, "no_metrics_calculated": True},
        "test_results": test_results or [],
        "limitations": ["The 14 observed variables are not automatically the methodologically required variable set; WP-01 DM-04 is pending.",
            "Equal identifier and literal unit establish only structural alignment; they do not homologate scientific meaning or comparability.",
            "The Open-Meteo documentation describes API fields and units but does not approve the project's scientific definitions or use.",
            "A null precipitation value is a missing observation, not zero precipitation and not evidence of absence of a weather phenomenon.",
            "No conversion, imputation, interpolation, extrapolation, or quantitative comparison was performed."]}


def wp05_markdown(package: dict[str, Any]) -> str:
    lines = ["# MP-01.24.1 / WP-05 — Variáveis, unidades e disponibilidade", "",
        f"Gerado UTC: {package['identification']['generated_utc']}", "",
        "## Síntese", "", "Os campos observados não foram tratados como requisitos científicos. DM-04, DM-05 e DM-10 permanecem pendentes; não há homologação científica, imputação ou comparação quantitativa.", "",
        "## Dicionário observado", "", "| Variável | Definição documentada | Unidade P9/P10/P11 | Disponibilidade estrutural | Homologação |", "|---|---|---|---|---|"]
    for variable, item in package["variable_dictionary"].items():
        units = []
        for phase in ("P9", "P10", "P11"):
            case = item["unit_original_by_candidate"].get(phase)
            units.append(f"{phase}: {case['raw_unit'] if case else '—'}")
        lines.append(f"| `{variable}` | {item['definition_documented'] or 'Não localizada'} | {'; '.join(units)} | {item['availability_status']} | Não homologada |")
    lines += ["", "## Disponibilidade por candidato", "", "Valores disponíveis contam instantes distintos válidos em staging; null permanece ausência, nunca zero.", "",
        "| Candidato | Variável | Esperados | RAW válidos | Staging válidos | Nulos | Campos ausentes | Inválidos | Ausentes (registros) | Disponibilidade | Ausência | Duplicidades | RAW/staging divergências |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for phase in ("P9", "P10", "P11"):
        for variable, case in package["candidates"][phase]["variable_inventory"].items():
            lines.append(f"| {phase} | `{variable}` | {case['expected_records']} | {case['raw_valid_values']} | {case['staging_valid_distinct_instants']} | {case['staging_null_values']} | {case['missing_value_fields']} | {case['invalid_values']} | {case['missing_records']} | {case['availability_percent']}% | {case['missing_percent']}% | {case['duplicate_timestamp_variable_records']} | {case['raw_staging_value_mismatches']} |")
    lines += ["", "## Unidades e conversões", "", "As unidades literais foram comparadas entre hourly_units do RAW e unit do staging. Nenhuma transformação foi identificada ou aplicada; unidade padronizada permanece indefinida.", "",
        "## Governança e ausências", "", f"- Protocolo de ausência: `{package['methodological_requirements']['absence_protocol']['status']}`.",
        f"- COND-05: `{package['governance']['COND-05']['status']}`.", f"- IMP-06: `{package['governance']['IMP-06']['status']}`.",
        f"- Decisões por par: `{package['governance']['pair_decisions_preserved']}`; global `{package['governance']['global_decision_preserved']}`; quantitativo `{package['governance']['quantitative_comparison_preserved']}`.",
        "- Proposta pendente: preservar null como MISSING e explicitar denominadores; não imputar, interpolar ou tratar como zero.", "",
        "## Fontes e integridade", "", *[f"- `{source['path']}` — {source['status']}; SHA-256 `{source['sha256']}`." for source in package['scope']['sources']], "",
        "## Testes", "", *[f"- `{item['suite']}`: **{item['resultado']}** ({item.get('summary', 'sem resumo')})." for item in package.get('test_results', [])], "",
        "## Limitações", "", *[f"- {item}" for item in package["limitations"]], ""]
    return "\n".join(lines)


def write_wp05_artifacts(repo_root: Path, output_dir: Path, package: dict[str, Any], *, test_evidence: list[dict[str, Any]]) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    paths = {key: output_dir / name for key, name in WP05_OUTPUTS.items()}
    existing = [str(path) for path in paths.values() if path.exists()]
    if existing:
        raise ArtifactError(f"WP-05 overwrite blocked: {existing}")
    output_dir.mkdir(parents=True, exist_ok=True)
    paths["canonical"].write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    paths["report"].write_text(wp05_markdown(package), encoding="utf-8")
    index = {"schema": "pvca01_1_indice_referencias_wp05.v1", "canonical_json": paths["canonical"].relative_to(repo_root).as_posix(),
        "report": paths["report"].relative_to(repo_root).as_posix(), "reconciler": "tools/pvca01_1_conciliacao_governanca.py",
        "source_files": package["scope"]["sources"], "documentation": package["source_documentation"]}
    paths["index"].write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    evidence = {"schema": "pvca01_1_evidencia_execucao_wp05.v1", "generated_utc": package["identification"]["generated_utc"],
        "test_runs": test_evidence, "database_accessed": False, "migrations_executed": False,
        "scientific_decisions_modified": False, "source_artifacts_modified": False,
        "branch": subprocess.run(["git", "branch", "--show-current"], cwd=repo_root, capture_output=True, text=True).stdout.strip(),
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True).stdout.strip()}
    paths["execution"].write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entries = [{"path": path.relative_to(repo_root).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256_file(path),
        "role": f"WP05_{key.upper()}", "validation_status": "DERIVED_FROM_CANONICAL_JSON" if key == "report" else "HASHED"}
        for key, path in paths.items() if key != "manifest"]
    manifest = {"schema": "pvca01_1_manifesto_integridade_wp05.v1", "generated_utc": package["identification"]["generated_utc"],
        "self_hash": "EXCLUDED_FROM_SELF_REFERENTIAL_MANIFEST", "source_files": package["scope"]["sources"], "deliverables": entries}
    paths["manifest"].write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"paths": {key: str(path) for key, path in paths.items()}, "hashes": {key: sha256_file(path) for key, path in paths.items()}}


def validate_wp05_artifacts(repo_root: Path, output_dir: Path) -> dict[str, Any]:
    paths = {key: output_dir / name for key, name in WP05_OUTPUTS.items()}
    if any(not path.is_file() for path in paths.values()):
        raise ArtifactError("WP-05 deliverables missing")
    package = json.loads(paths["canonical"].read_text(encoding="utf-8"))
    manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    for key in ("canonical", "index", "execution", "manifest"):
        json.loads(paths[key].read_text(encoding="utf-8"))
    if paths["report"].read_text(encoding="utf-8") != wp05_markdown(package):
        raise ArtifactError("WP-05 Markdown is not derived from canonical JSON")
    if len(package["variable_dictionary"]) != 14 or set(package["candidates"]) != {"P9", "P10", "P11"}:
        raise ArtifactError("WP-05 variable/candidate coverage incomplete")
    if package["governance"]["pair_decisions_preserved"] != {"P9/P10": "NAO_APTO", "P9/P11": "NAO_APTO", "P10/P11": "NAO_APTO"}:
        raise ArtifactError("WP-05 changed frozen pair decisions")
    if package["governance"]["global_decision_preserved"] != "NENHUM_PAR_APTO" or package["governance"]["quantitative_comparison_preserved"] != "BLOQUEADA":
        raise ArtifactError("WP-05 changed frozen global decision")
    checks = [{"path": item["path"], "status": "CONFERE" if sha256_file(repo_root / item["path"]) == item["sha256"] else "DIVERGENTE"}
        for item in manifest["deliverables"]]
    if len(checks) != 4 or any(item["status"] != "CONFERE" for item in checks):
        raise ArtifactError("WP-05 manifest hash verification failed")
    return {"status": "VALIDO", "json_validated": True, "markdown_derived": True, "governance_preserved": True, "deliverable_hashes": checks}


WP06_OUTPUTS = {
    "canonical": "pacote_f_reavaliacao_documental_elegibilidade_v1.json",
    "report": "relatorio_pacote_f_reavaliacao_documental_elegibilidade_v1.md",
    "manifest": "manifesto_integridade_pacote_f_v1.json",
    "index": "indice_referencias_pacote_f_v1.json",
    "execution": "evidencia_execucao_wp06_v1.json",
}
WP06_PACKAGES = {
    "WP-01": ("research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json", "research_outputs/MP-01.24.1/WP-01/relatorio_pacote_a_governanca_v1.md"),
    "WP-02": ("research_outputs/MP-01.24.1/WP-02/pacote_b_proveniencia_auditoria_integral_v3.json", "research_outputs/MP-01.24.1/WP-02/relatorio_pacote_b_proveniencia_auditoria_integral_v3.md", "research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json", "research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json"),
    "WP-03": tuple(f"research_outputs/MP-01.24.1/WP-03/{name}" for name in ("pacote_c_identidade_equivalencia_espacial_v1.json", "relatorio_pacote_c_identidade_equivalencia_espacial_v1.md", "manifesto_integridade_pacote_c_v1.json", "indice_referencias_pacote_c_v1.json", "evidencia_execucao_wp03_v1.json")),
    "WP-04": tuple(f"research_outputs/MP-01.24.1/WP-04/{name}" for name in ("pacote_d_compatibilidade_temporal_v1.json", "relatorio_pacote_d_compatibilidade_temporal_v1.md", "manifesto_integridade_pacote_d_v1.json", "indice_referencias_pacote_d_v1.json", "evidencia_execucao_wp04_v1.json")),
    "WP-05": tuple(f"research_outputs/MP-01.24.1/WP-05/{name}" for name in ("pacote_e_variaveis_unidades_disponibilidade_v1.json", "relatorio_pacote_e_variaveis_unidades_disponibilidade_v1.md", "manifesto_integridade_pacote_e_v1.json", "indice_referencias_pacote_e_v1.json", "evidencia_execucao_wp05_v1.json")),
}
WP06_PAIR_DECISIONS = {"P9/P10": "NAO_APTO", "P9/P11": "NAO_APTO", "P10/P11": "NAO_APTO"}


def wp06_check_manifest_entries(entries: list[dict[str, Any]], observed_hashes: dict[str, str | None]) -> list[dict[str, Any]]:
    checks = []
    for item in entries:
        path, expected = item.get("path"), item.get("sha256")
        actual = observed_hashes.get(path) if path else None
        checks.append({"path": path, "declared_sha256": expected, "actual_sha256": actual,
            "status": "AUSENTE" if actual is None else "CONFERE" if actual == expected else "DIVERGENTE"})
    return checks


def wp06_json_status(text: str) -> str:
    try:
        json.loads(text)
        return "VALIDO"
    except (TypeError, json.JSONDecodeError):
        return "JSON_INVALIDO"


def wp06_required_files_status(records: list[dict[str, Any]]) -> str:
    return "VALIDO" if records and all(item.get("status") == "PRESENTE" and item.get("json_status") in (None, "VALIDO") for item in records) else "ARQUIVO_OBRIGATORIO_AUSENTE_OU_INVALIDO"


def wp06_reference_status(exists: bool) -> str:
    return "PRESENTE" if exists else "AUSENTE"


def wp06_markdown_matches(actual: str, derived: str) -> bool:
    return actual == derived


def wp06_output_names_available(existing_names: set[str], output_names: set[str]) -> bool:
    return not bool(existing_names & output_names)


def wp06_manifest_consistent(entries: list[dict[str, Any]], expected_paths: set[str]) -> bool:
    paths = [item.get("path") for item in entries]
    return len(paths) == len(expected_paths) and len(set(paths)) == len(paths) and set(paths) == expected_paths


def wp06_validate_decisions(pair_decisions: dict[str, Any], global_decision: Any, quantitative: Any) -> bool:
    return pair_decisions == WP06_PAIR_DECISIONS and global_decision == "NENHUM_PAR_APTO" and quantitative == "BLOQUEADA"


def wp06_validate_conditions(conditions: list[dict[str, Any]], impediments: list[dict[str, Any]]) -> bool:
    if len(conditions) != 6 or len(impediments) != 8:
        return False
    condition_ids = {item.get("id") for item in conditions}
    impediment_ids = {item.get("id") for item in impediments}
    return (condition_ids == {f"COND-{i:02}" for i in range(1, 7)}
        and impediment_ids == {f"IMP-{i:02}" for i in range(1, 9)}
        and all(item.get("status") in {"ATENDIDA", "PARCIALMENTE_ATENDIDA", "PENDENTE", "INDETERMINADA"}
            and item.get("fundamento") and item.get("evidencias") for item in conditions)
        and all(item.get("descricao") and item.get("situacao_atual") and item.get("evidencia_nova") and item.get("o_que_falta")
            for item in impediments))


def validate_wp06_package(package: dict[str, Any]) -> dict[str, Any]:
    frozen = package.get("governance", {})
    if not wp06_validate_decisions(frozen.get("pair_decisions_preserved", {}),
            frozen.get("global_decision_preserved"), frozen.get("quantitative_comparison_preserved")):
        raise ArtifactError("WP-06 contradictory or promoted eligibility decision")
    conditions, impediments = package.get("conditions", []), package.get("impediments", [])
    if not wp06_validate_conditions(conditions, impediments):
        raise ArtifactError("WP-06 condition/impediment matrix is incomplete or unsupported")
    if package.get("conditions_by_id", {}).get("COND-06", {}).get("status") != "ATENDIDA":
        raise ArtifactError("WP-06 documentary reassessment gate must be completed")
    if package.get("conditions_by_id") != {item["id"]: item for item in conditions}:
        raise ArtifactError("WP-06 COND-06 or condition index contradicts the final matrix")
    if any(pair.get("decision") != "NAO_APTO" or pair.get("quantitative_comparison") != "BLOQUEADA" for pair in package.get("pairs", [])) or len(package.get("pairs", [])) != 3:
        raise ArtifactError("WP-06 pair decision or quantitative-comparison gate changed")
    if package.get("scientific_approval") is not False or package.get("quantitative_metrics_calculated") is not False:
        raise ArtifactError("WP-06 claims unauthorized scientific approval or quantitative metrics")
    return {"status": "VALIDO", "conditions": 6, "impediments": 8, "pairs": 3, "frozen_decisions": True}


def _wp06_load_json(repo_root: Path, relative: str) -> tuple[Any, str | None]:
    path = repo_root / relative
    if not path.is_file():
        return None, "AUSENTE"
    try:
        text = path.read_text(encoding="utf-8-sig")
        if wp06_json_status(text) == "JSON_INVALIDO":
            return None, "JSON_INVALIDO:JSONDecodeError"
        return json.loads(text), None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"JSON_INVALIDO:{type(exc).__name__}"


def _wp06_reference_index(repo_root: Path, phase: str) -> dict[str, Any]:
    index_paths = {
        "WP-01": "research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json",
        "WP-02": "research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json",
        "WP-03": "research_outputs/MP-01.24.1/WP-03/indice_referencias_pacote_c_v1.json",
        "WP-04": "research_outputs/MP-01.24.1/WP-04/indice_referencias_pacote_d_v1.json",
        "WP-05": "research_outputs/MP-01.24.1/WP-05/indice_referencias_pacote_e_v1.json"}
    index_path = index_paths[phase]
    data, error = _wp06_load_json(repo_root, index_path)
    if error:
        return {"index": index_path, "status": error, "references": []}
    refs = data.get("fontes", []) if phase == "WP-01" else data.get("source_files", [])
    if isinstance(refs, dict):
        refs = list(refs.values())
    checked = []
    for item in refs if isinstance(refs, list) else []:
        if isinstance(item, str):
            relative = item
        elif isinstance(item, dict):
            relative = item.get("path") or item.get("arquivo")
        else:
            continue
        if not relative:
            continue
        # Absolute external URLs are recorded as documentary citations, not local files.
        if str(relative).startswith(("https://", "http://")):
            continue
        target = repo_root / str(relative)
        checked.append({"path": str(relative), "status": "PRESENTE" if target.is_file() else "AUSENTE",
            "sha256": sha256_file(target) if target.is_file() else None})
    return {"index": index_path, "status": "VALIDADO", "references": checked,
        "missing_references": [item["path"] for item in checked if item["status"] == "AUSENTE"]}


def audit_wp06_prior_packages(repo_root: Path) -> dict[str, Any]:
    root = repo_root.resolve()
    package_records = {}
    for phase, files in WP06_PACKAGES.items():
        file_records = []
        for relative in files:
            target = root / relative
            record = {"path": relative, "status": "PRESENTE" if target.is_file() else "AUSENTE",
                "sha256": sha256_file(target) if target.is_file() else None,
                "size_bytes": target.stat().st_size if target.is_file() else None}
            if target.suffix == ".json" and target.is_file():
                _, err = _wp06_load_json(root, relative)
                if err:
                    record["json_status"] = err
            file_records.append(record)
        integrity = {"status": "VALIDADO_POR_PRESENCA_E_JSON" if phase == "WP-01" and all(x["status"] == "PRESENTE" and x.get("json_status") is None for x in file_records) else "INDETERMINADO"}
        if phase == "WP-02":
            integrity = _wp03_wp02_integrity(root)
        elif phase == "WP-03":
            try: integrity = validate_wp03_artifacts(root, root / "research_outputs/MP-01.24.1/WP-03")
            except (ArtifactError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc: integrity = {"status": "FALHA_DE_VALIDACAO", "error": type(exc).__name__}
        elif phase == "WP-04":
            try: integrity = validate_wp04_artifacts(root, root / "research_outputs/MP-01.24.1/WP-04")
            except (ArtifactError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc: integrity = {"status": "FALHA_DE_VALIDACAO", "error": type(exc).__name__}
        elif phase == "WP-05":
            try: integrity = validate_wp05_artifacts(root, root / "research_outputs/MP-01.24.1/WP-05")
            except (ArtifactError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc: integrity = {"status": "FALHA_DE_VALIDACAO", "error": type(exc).__name__}
        refs = _wp06_reference_index(root, phase)
        package_records[phase] = {"files": file_records, "integrity_validation": integrity, "reference_audit": refs,
            "status": "VALIDO" if all(x["status"] == "PRESENTE" and x.get("json_status") is None for x in file_records) and integrity.get("status") in {"VALIDO", "INTEGRIDADE_CONFIRMADA", "VALIDADO_POR_PRESENCA_E_JSON"} else "VALIDO_COM_LIMITACOES"}
    return package_records


def build_wp06_final_package(repo_root: Path, *, generated_utc: str | None = None,
                             test_results: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    root = repo_root.resolve()
    base = root / "research_outputs/MP-01.24.1"
    plan = json.loads((base / "plano_saneamento_mp0124_4.json").read_text(encoding="utf-8-sig"))
    matrix = json.loads((base / "matriz_compatibilidade_mp0124_2.json").read_text(encoding="utf-8-sig"))
    pending = json.loads((base / "registro_pendencias_mp0124_3.json").read_text(encoding="utf-8-sig"))
    governance = json.loads((base / "WP-01/registro_decisoes_metodologicas_v1.json").read_text(encoding="utf-8-sig"))
    pkg_a, _ = _wp06_load_json(root, WP06_PACKAGES["WP-01"][0])
    pkg_b, _ = _wp06_load_json(root, WP06_PACKAGES["WP-02"][0])
    pkg_c, _ = _wp06_load_json(root, WP06_PACKAGES["WP-03"][0])
    pkg_d, _ = _wp06_load_json(root, WP06_PACKAGES["WP-04"][0])
    pkg_e, _ = _wp06_load_json(root, WP06_PACKAGES["WP-05"][0])
    integrity = audit_wp06_prior_packages(root)
    package_sources = []
    for phase, paths in WP06_PACKAGES.items():
        canonical = root / paths[0]
        package_sources.append({"package": phase, "canonical_path": paths[0],
            "sha256": sha256_file(canonical) if canonical.is_file() else None,
            "integrity_status": integrity[phase]["integrity_validation"].get("status"),
            "package_status": integrity[phase]["status"]})
    plan_conditions = plan.get("condicoes", {})
    condition_impediments = {f"COND-{i:02}": [] for i in range(1, 7)}
    for item in plan.get("matriz_condicao_impedimento", []):
        if item.get("condicao") in condition_impediments and item.get("impedimento") not in condition_impediments[item["condicao"]]:
            condition_impediments[item["condicao"]].append(item.get("impedimento"))
    required_impediments = {"COND-01": ["IMP-05", "IMP-07", "IMP-08"], "COND-02": ["IMP-02"],
        "COND-03": ["IMP-03"], "COND-04": ["IMP-01", "IMP-04"], "COND-05": ["IMP-06"],
        "COND-06": [f"IMP-{i:02}" for i in range(1, 9)]}
    statuses = {"COND-01": "PENDENTE", "COND-02": "PARCIALMENTE_ATENDIDA", "COND-03": "PARCIALMENTE_ATENDIDA",
        "COND-04": "PENDENTE", "COND-05": "PARCIALMENTE_ATENDIDA", "COND-06": "ATENDIDA"}
    grounds = {
        "COND-01": "WP-01 documenta o desenho e suas pendências, mas não contém aprovação do critério científico nem manifestação homologadora responsável.",
        "COND-02": "WP-02 v3 e seus hashes confirmam a rastreabilidade documental dos artefatos e registros avaliados; a origem/aquisição externa não está integralmente comprovada para todos os candidatos.",
        "COND-03": "WP-03 documenta coordenadas reportadas, CRS WGS84 e resolução nominal; não comprova identidade física de célula nem equivalência espacial.",
        "COND-04": "WP-04 confirmou que as três janelas arquivadas têm 48 instantes horários e não se intersectam; adequação de janela e convenção temporal seguem sem aprovação metodológica.",
        "COND-05": "WP-05 inventariou variáveis, unidades e ausências; a lista requerida, homologação científica e protocolo aprovado de ausências permanecem pendentes.",
        "COND-06": "A reavaliação documental dos cinco pacotes, seis condições, oito impedimentos e três pares foi concluída. Este status encerra apenas o portão documental e não muda elegibilidade científica."}
    condition_refs = {"COND-01": ["WP-01", "WP-02"], "COND-02": ["WP-02"], "COND-03": ["WP-03"],
        "COND-04": ["WP-04"], "COND-05": ["WP-05"], "COND-06": ["WP-01", "WP-02", "WP-03", "WP-04", "WP-05"]}
    conditions = []
    for cid in [f"COND-{i:02}" for i in range(1, 7)]:
        refs = condition_refs[cid]
        conditions.append({"id": cid, "objeto": plan_conditions.get(cid), "status": statuses[cid],
            "fundamento": grounds[cid], "evidencias": refs,
            "package_references": [item for item in package_sources if item["package"] in refs],
            "impedimentos_relacionados": required_impediments[cid],
            "impedimentos_vinculados_no_plano": condition_impediments[cid],
            "pendencias": [] if cid == "COND-06" else [grounds[cid]],
            "decisao_encerramento_ou_continuidade": "ENCERRADA_NO_ESCOPO_DOCUMENTAL; sem homologação/aptidão" if cid == "COND-06" else "MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL"})
    old_pending = {item.get("registro"): item for item in pending.get("impedimentos", [])}
    wp04_gov, wp05_gov = pkg_d.get("governance", {}), pkg_e.get("governance", {})
    impediment_updates = {
        "IMP-01": ("CONFIRMADO_NAS_JANELAS_DOCUMENTADAS", "WP-04 verificou ausência de interseção nas janelas arquivadas, sem implicar incompatibilidade permanente.", "Definir e aprovar janela comparativa apropriada e obter execuções que a cubram."),
        "IMP-02": ("PARCIALMENTE_REDUZIDO", "WP-02 v3 reforça a cadeia local, os parâmetros, respostas arquivadas e integridade; persistem limitações de vínculo/autenticação da origem externa em candidatos.", "Obter evidência autoritativa da aquisição externa e vínculo científico da fonte para cada candidato."),
        "IMP-03": ("PARCIALMENTE_REDUZIDO", "WP-03 documenta semântica do CRS e resolução nominal, mas não localiza ID/índice de célula nem prova equivalência física.", "Fornecer identidade autoritativa da célula ou evidência equivalente ligada às respostas primárias."),
        "IMP-04": ("PARCIALMENTE_REDUZIDO", "WP-04 liga run e forecast_datetime aos registros; representação temporal e decisões DM-06/DM-07 ainda impedem homologação uniforme.", "Aprovar convenção de run, fuso, forecast_datetime e janela no WP-01."),
        "IMP-05": ("MANTIDO_SEM_PROMOCAO", "A caracterização V3 e os pacotes subsequentes são descritivos; nenhum promove candidato ou par a APTO.", "Definir e aprovar critério científico e escopo de elegibilidade."),
        "IMP-06": ("CONFIRMADO_E_QUANTIFICADO", "WP-05 encontrou 47/48 valores válidos de precipitation por candidato, um null por candidato, sem imputação; adequação das variáveis/unidades segue não homologada.", "Definir variáveis requeridas, homologar definições/unidades e aprovar protocolo de ausências."),
        "IMP-07": ("MANTIDO_INCONCLUSIVO", "WP-03 a WP-05 reduzem incertezas descritivas, mas não produzem equivalência científica nem aprovação responsável.", "Obter manifestação científica expressa após resolver os requisitos metodológicos."),
        "IMP-08": ("PENDENTE", "Nenhum dos cinco pacotes apresenta critério externo aprovado que sane as lacunas científicas.", "Definir, justificar e aprovar critérios externos por responsável científico competente.")}
    impediments = []
    for item_id, (current, new_evidence, missing) in impediment_updates.items():
        previous = old_pending.get(item_id, {})
        impediments.append({"id": item_id, "descricao": plan.get("impedimentos", {}).get(item_id),
            "situacao_anterior": previous.get("status_saneamento", "NAO_LOCALIZADA"),
            "evidencia_nova": new_evidence, "reducao_da_incerteza": "PARCIAL" if "PARCIAL" in current or "REDUZIDO" in current else "NAO_ELIMINADA",
            "situacao_atual": current, "o_que_falta": missing,
            "dependencia_aprovacao_cientifica": item_id in {"IMP-03", "IMP-04", "IMP-05", "IMP-06", "IMP-07", "IMP-08"},
            "evidencias": {"WP-01": package_sources[0], "WP-02": package_sources[1], "WP-03": package_sources[2], "WP-04": package_sources[3], "WP-05": package_sources[4]}})
    temporal_by_pair = {item.get("pair"): item for item in pkg_d.get("pairs", [])}
    spatial_by_pair = {item.get("pair"): item for item in pkg_c.get("pairs", [])}
    matrix_by_pair = {item.get("par"): item for item in matrix.get("pares", [])}
    pairs = []
    for pair_name in ("P9/P10", "P9/P11", "P10/P11"):
        temporal = temporal_by_pair.get(pair_name, {})
        spatial = spatial_by_pair.get(pair_name, {})
        frozen = matrix_by_pair.get(pair_name, {})
        pleft, pright = pair_name.split("/")
        windows = {phase: pkg_d.get("candidates", {}).get(phase, {}).get("window_utc") for phase in (pleft, pright)}
        precipitation = {phase: pkg_e.get("candidates", {}).get(phase, {}).get("variable_inventory", {}).get("precipitation") for phase in (pleft, pright)}
        pairs.append({"pair": pair_name, "decision": "NAO_APTO",
            "documentary_effect": "EVIDENCIAS_ADICIONAIS_REFINAM_FUNDAMENTACAO_SEM_ALTERAR_DECISAO",
            "provenance": {"package": "WP-02", "status": integrity["WP-02"]["integrity_validation"].get("status"),
                "limitations": "A rastreabilidade dos artefatos locais não equivale à comprovação integral da aquisição/origem externa."},
            "spatial_evidence": {"package": "WP-03", "classification": spatial.get("physical_grid_equivalence", {}).get("classification"),
                "limitation": "A identidade física da célula permanece não comprovada."},
            "temporal_evidence": {"package": "WP-04", "window_intersection": temporal.get("classification"), "candidate_windows_utc": windows,
                "limitation": "A conclusão limita-se às janelas arquivadas e não afirma incompatibilidade permanente."},
            "variables_and_units": {"package": "WP-05", "variable_count": len(pkg_e.get("variable_dictionary", {})),
                "precipitation": precipitation, "unit_homologation": "NAO_HOMOLOGADA", "absence_protocol": "PROTOCOLO_NAO_APROVADO"},
            "methodological_limitations": ["Critério científico e conjunto de variáveis requeridas não aprovados.", "Não há homologação de equivalência científica.", "Nenhuma métrica comparativa foi calculada."],
            "conditions_not_fully_met": ["COND-01", "COND-02", "COND-03", "COND-04", "COND-05"],
            "frozen_decision_source": {"path": "research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json", "decision": frozen.get("decisao_consolidada")},
            "quantitative_comparison": "BLOQUEADA", "metrics_calculated": False})
    pending_science = [
        {"id": "PEND-01", "item": "Aprovar desenho, critério científico e revisão responsável.", "condition": "COND-01", "evidence_required": "Decisão metodológica aprovada e manifestação do responsável competente."},
        {"id": "PEND-02", "item": "Definir as variáveis efetivamente requeridas.", "condition": "COND-05", "evidence_required": "Registro aprovado de variáveis requeridas e justificativas."},
        {"id": "PEND-03", "item": "Homologar definições e unidades.", "condition": "COND-05", "evidence_required": "Dicionário científico aprovado, unidades de destino e conversões fundamentadas se aplicáveis."},
        {"id": "PEND-04", "item": "Aprovar tratamento de ausências.", "condition": "COND-05", "evidence_required": "Protocolo aprovado, denominadores e consequências metodológicas definidos."},
        {"id": "PEND-05", "item": "Definir referência temporal e janela comparativa.", "condition": "COND-04", "evidence_required": "Convenção temporal/run e janela adequada aprovadas e cobertas por evidência."},
        {"id": "PEND-06", "item": "Comprovar equivalência espacial.", "condition": "COND-03", "evidence_required": "ID/índice autoritativo de célula ou evidência espacial equivalente ligada aos RAWs."},
        {"id": "PEND-07", "item": "Obter manifestação do responsável científico competente.", "condition": "COND-01", "evidence_required": "Registro explícito de aprovação científica no WP-01."},
        {"id": "PEND-08", "item": "Definir critérios externos e justificativas científicas.", "condition": "COND-01", "evidence_required": "Critério externo documentado, justificativa e aprovação."}]
    sources = []
    for phase, paths in WP06_PACKAGES.items():
        for relative in paths:
            file = root / relative
            sources.append({"package": phase, "path": relative, "status": "PRESENTE" if file.is_file() else "AUSENTE",
                "sha256": sha256_file(file) if file.is_file() else None})
    result = {"schema": "pvca01_1_pacote_f_reavaliacao_documental_elegibilidade.v1",
        "identification": {"mission": "MP-01.24.1 / WP-06", "package": "F", "version": "1.0",
            "generated_utc": generated_utc or datetime.now(UTC).isoformat(), "canonical": WP06_OUTPUTS["canonical"],
            "documentary_closure": True, "scientific_approval": False},
        "source_packages": package_sources, "package_integrity": integrity,
        "conditions": conditions, "impediments": impediments, "pairs": pairs,
        "governance": {"pair_decisions_preserved": dict(WP06_PAIR_DECISIONS), "global_decision_preserved": "NENHUM_PAR_APTO",
            "quantitative_comparison_preserved": "BLOQUEADA", "no_pair_promotion": True,
            "scientific_equivalence_declared": False, "scientific_approval": False},
        "conditions_by_id": {item["id"]: item for item in conditions},
        "scientific_pending_items": pending_science,
        "decision_basis": {"source_global_decision": matrix.get("decisao_global"),
            "source_quantitative_authorization": matrix.get("comparacao_quantitativa_autorizada"),
            "WP-01_methodological_decisions": governance.get("decisoes", []),
            "WP-02_v3_integrity": integrity["WP-02"]["integrity_validation"],
            "WP-03_spatial_conclusion": pkg_c.get("governance", {}),
            "WP-04_temporal_conclusion": pkg_d.get("governance", {}),
            "WP-05_variables_conclusion": pkg_e.get("governance", {})},
        "factual_observations": {"WP-04_windows": {key: pkg_d.get("candidates", {}).get(key, {}).get("window_utc") for key in ("P9", "P10", "P11")},
            "WP-05_variable_count": len(pkg_e.get("variable_dictionary", {})),
            "WP-05_precipitation": {key: pkg_e.get("candidates", {}).get(key, {}).get("variable_inventory", {}).get("precipitation") for key in ("P9", "P10", "P11")}},
        "inferences": ["Os pacotes WP-02 a WP-05 reduzem incertezas documentais específicas, mas não satisfazem por si só os critérios de aprovação científica.",
            "A integridade dos artefatos é distinta da validade científica das conclusões."],
        "scientific_decisions": {"status": "PENDENTES", "approval_granted": False,
            "absence_protocol": "PROTOCOLO_NAO_APROVADO", "variable_unit_homologation": "NAO_HOMOLOGADA"},
        "scientific_approval": False, "quantitative_metrics_calculated": False,
        "test_results": test_results or [], "source_references": sources,
        "limitations": ["WP-01 não possui manifesto de integridade próprio; os arquivos são validados por presença, hash observado e sintaxe JSON.",
            "A integridade de pacotes não prova a completude científica da aquisição, identidade espacial, comparabilidade temporal ou adequação de variáveis.",
            "As janelas temporais se referem somente aos registros arquivados.",
            "A COND-06 é atendida apenas como reavaliação documental concluída; as demais condições científicas permanecem parciais ou pendentes.",
            "Nenhuma métrica, correlação, erro, viés ou indicador de concordância foi calculado."]}
    validate_wp06_package(result)
    return result


def wp06_markdown(package: dict[str, Any]) -> str:
    lines = ["# MP-01.24.1 / WP-06 — Reavaliação documental de elegibilidade", "",
        f"Gerado UTC: {package['identification']['generated_utc']}", "",
        "## Conclusão", "", "A consolidação documental da MP-01.24.1 foi concluída. Isso não homologa cientificamente os candidatos nem autoriza comparação quantitativa.", "",
        f"Decisão global: **{package['governance']['global_decision_preserved']}**. Comparação quantitativa: **{package['governance']['quantitative_comparison_preserved']}**.", "",
        "## Integridade dos pacotes anteriores", "", "| Pacote | Situação do pacote | Validação de integridade | Arquivos verificados | Referências ausentes |", "|---|---|---|---:|---:|"]
    for phase in ("WP-01", "WP-02", "WP-03", "WP-04", "WP-05"):
        item = package["package_integrity"][phase]
        lines.append(f"| {phase} | {item['status']} | {item['integrity_validation'].get('status')} | {len(item['files'])} | {len(item['reference_audit'].get('missing_references', []))} |")
    lines += ["", "## Matriz de condições", "", "| Condição | Status | Fundamento | Impedimentos | Encaminhamento |", "|---|---|---|---|---|"]
    for item in package["conditions"]:
        lines.append(f"| {item['id']} | {item['status']} | {item['fundamento']} | {', '.join(item['impedimentos_relacionados'])} | {item['decisao_encerramento_ou_continuidade']} |")
    lines += ["", "## Matriz de impedimentos", "", "| Impedimento | Situação anterior | Situação atual | Evidência nova / redução da incerteza | O que falta |", "|---|---|---|---|---|"]
    for item in package["impediments"]:
        lines.append(f"| {item['id']} | {item['situacao_anterior']} | {item['situacao_atual']} | {item['evidencia_nova']} ({item['reducao_da_incerteza']}) | {item['o_que_falta']} |")
    lines += ["", "## Reavaliação por par", "", "| Par | Proveniência | Espacial | Temporal | Variáveis / ausências | Decisão | Quantitativo |", "|---|---|---|---|---|---|---|"]
    for pair in package["pairs"]:
        lines.append(f"| {pair['pair']} | WP-02: {pair['provenance']['status']} | WP-03: {pair['spatial_evidence']['classification']} | WP-04: {pair['temporal_evidence']['window_intersection']} | WP-05: {pair['variables_and_units']['variable_count']} variáveis; precipitação 47/48 por candidato; protocolo pendente | {pair['decision']} | {pair['quantitative_comparison']} |")
    for pair in package["pairs"]:
        lines += ["", f"### {pair['pair']}", "", pair["provenance"]["limitations"], pair["spatial_evidence"]["limitation"], pair["temporal_evidence"]["limitation"],
            "Limitações metodológicas: " + "; ".join(pair["methodological_limitations"]),
            "Condições não plenamente atendidas: " + ", ".join(pair["conditions_not_fully_met"]),
            f"Fonte da decisão congelada: `{pair['frozen_decision_source']['path']}` ({pair['frozen_decision_source']['decision']})."]
    lines += ["", "## Pendências científicas para eventual fase posterior", "", "| ID | Pendência | Condição | Evidência necessária |", "|---|---|---|---|"]
    for item in package["scientific_pending_items"]:
        lines.append(f"| {item['id']} | {item['item']} | {item['condition']} | {item['evidence_required']} |")
    lines += ["", "## Decisões de governança", "", f"- Decisões por par: `{package['governance']['pair_decisions_preserved']}`.",
        f"- Decisão global: `{package['governance']['global_decision_preserved']}`.", f"- Comparaçao quantitativa: `{package['governance']['quantitative_comparison_preserved']}`.",
        "- Aprovação científica: não concedida.", "- Protocolo de ausências: `PROTOCOLO_NAO_APROVADO`.", "- Homologação de variáveis/unidades: não realizada.", "- Métricas calculadas: não.",
        "", "## Testes", "", *[f"- `{item['suite']}`: **{item['resultado']}** — {item.get('summary', 'sem resumo')}" for item in package.get('test_results', [])],
        "", "## Limitações", "", *[f"- {item}" for item in package["limitations"]], ""]
    return "\n".join(lines)


def write_wp06_artifacts(repo_root: Path, output_dir: Path, package: dict[str, Any], *, test_evidence: list[dict[str, Any]]) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    paths = {key: output_dir / name for key, name in WP06_OUTPUTS.items()}
    existing = [str(path) for path in paths.values() if path.exists()]
    if existing:
        raise ArtifactError(f"WP-06 overwrite blocked: {existing}")
    output_dir.mkdir(parents=True, exist_ok=True)
    payloads = {"canonical": json.dumps(package, ensure_ascii=False, indent=2) + "\n", "report": wp06_markdown(package)}
    index = {"schema": "pvca01_1_indice_referencias_wp06.v1",
        "canonical_json": paths["canonical"].relative_to(repo_root).as_posix(), "report": paths["report"].relative_to(repo_root).as_posix(),
        "manifest": paths["manifest"].relative_to(repo_root).as_posix(), "execution_evidence": paths["execution"].relative_to(repo_root).as_posix(),
        "reconciler": "tools/pvca01_1_conciliacao_governanca.py", "source_packages": package["source_packages"],
        "package_files": package["source_references"]}
    payloads["index"] = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    evidence = {"schema": "pvca01_1_evidencia_execucao_wp06.v1", "generated_utc": package["identification"]["generated_utc"],
        "test_runs": test_evidence, "database_accessed": False, "migrations_executed": False,
        "dependencies_installed": False, "prior_packages_modified": False, "source_artifacts_modified": False,
        "scientific_decisions_modified": False, "branch": subprocess.run(["git", "branch", "--show-current"], cwd=repo_root, capture_output=True, text=True).stdout.strip(),
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True).stdout.strip()}
    payloads["execution"] = json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    for key in ("canonical", "report", "index", "execution"):
        with paths[key].open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payloads[key])
    entries = [{"path": paths[key].relative_to(repo_root).as_posix(), "size_bytes": paths[key].stat().st_size,
        "sha256": sha256_file(paths[key]), "role": f"WP06_{key.upper()}",
        "validation_status": "DERIVED_FROM_CANONICAL_JSON" if key == "report" else "JSON_VALIDATED" if key in {"canonical", "index", "execution"} else "HASHED"}
        for key in ("canonical", "report", "index", "execution")]
    manifest = {"schema": "pvca01_1_manifesto_integridade_pacote_f.v1", "generated_utc": package["identification"]["generated_utc"],
        "self_hash": "EXCLUDED_FROM_SELF_REFERENTIAL_MANIFEST", "source_packages": package["source_packages"],
        "deliverables": entries}
    with paths["manifest"].open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return {"paths": {key: str(value) for key, value in paths.items()}, "hashes": {key: sha256_file(value) for key, value in paths.items()}}


def validate_wp06_artifacts(repo_root: Path, output_dir: Path) -> dict[str, Any]:
    paths = {key: output_dir / name for key, name in WP06_OUTPUTS.items()}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise ArtifactError(f"WP-06 deliverables missing: {missing}")
    package = json.loads(paths["canonical"].read_text(encoding="utf-8"))
    manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    for key in ("canonical", "index", "execution", "manifest"):
        json.loads(paths[key].read_text(encoding="utf-8"))
    if paths["report"].read_text(encoding="utf-8") != wp06_markdown(package):
        raise ArtifactError("WP-06 Markdown is not derived from canonical JSON")
    package_validation = validate_wp06_package(package)
    expected_paths = {paths[key].relative_to(repo_root).as_posix() for key in ("canonical", "report", "index", "execution")}
    declared_paths = [item.get("path") for item in manifest.get("deliverables", [])]
    if not wp06_manifest_consistent(manifest.get("deliverables", []), expected_paths):
        raise ArtifactError("WP-06 manifest deliverable set is incomplete or inconsistent")
    checks = wp06_check_manifest_entries(manifest.get("deliverables", []),
        {item.get("path"): sha256_file(repo_root / item["path"]) if (repo_root / item["path"]).is_file() else None for item in manifest.get("deliverables", [])})
    if len(checks) != 4 or any(item["status"] != "CONFERE" for item in checks):
        raise ArtifactError("WP-06 manifest hashes failed validation")
    current_sources = {item["package"]: sha256_file(repo_root / item["canonical_path"]) if (repo_root / item["canonical_path"]).is_file() else None for item in package["source_packages"]}
    if any(current_sources.get(item["package"]) != item.get("sha256") for item in package["source_packages"]):
        raise ArtifactError("WP-06 source package hash changed since consolidation")
    return {"status": "VALIDO", "json_validated": True, "markdown_derived": True,
        "manifest_hashes": checks, "package_validation": package_validation, "source_package_hashes": "CONFERE"}


def evaluate_requirement_contract(requirements: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:
    """Evaluate evidence-backed requirement states without granting science approval.

    A requirement can be COMPROVADO only when a responsible decision points to
    a readable, hash-matching artifact and all its evidence sources verify.
    Metadata presence by itself never satisfies a criterion.
    """
    by_id: dict[str, dict[str, Any]] = {}
    for requirement in requirements:
        requirement_id = requirement.get("id")
        if not requirement_id or requirement_id in by_id:
            raise ArtifactError("Identificador de requisito ausente ou duplicado")
        required = ("descricao", "obrigatorio", "dependencias", "escopo_requerido",
                    "evidencia_disponivel_declarada", "evidencia_ausente", "origens_documentais_declaradas",
                    "criterio_verificavel", "evidencias_de_atendimento", "decisao_responsavel")
        if any(field not in requirement for field in required):
            raise ArtifactError(f"Contrato incompleto: {requirement_id}")
        if not isinstance(requirement["escopo_requerido"], list) or not requirement["escopo_requerido"]:
            raise ArtifactError(f"Escopo requerido inválido: {requirement_id}")
        for field in ("dependencias", "origens_documentais_declaradas", "evidencias_de_atendimento"):
            if not isinstance(requirement[field], list):
                raise ArtifactError(f"Campo deve ser lista: {requirement_id}.{field}")
        if not isinstance(requirement["obrigatorio"], bool):
            raise ArtifactError(f"Obrigatoriedade inválida: {requirement_id}")
        if requirement.get("estado_solicitado") not in REQUIREMENT_STATES:
            raise ArtifactError(f"Estado de requisito inválido: {requirement_id}")
        for field in ("evidencia_disponivel_declarada", "evidencia_ausente"):
            if not isinstance(requirement[field], list):
                raise ArtifactError(f"Campo deve ser lista: {requirement_id}.{field}")
        by_id[requirement_id] = requirement

    states: dict[str, str] = {}
    details: dict[str, dict[str, Any]] = {}
    visiting: set[str] = set()

    def verify_source(source: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(source, dict):
            return {"arquivo": None, "status": "REFERENCIA_INVALIDA"}
        relative = source.get("arquivo", source.get("caminho"))
        expected = source.get("sha256", "")
        if not relative or not isinstance(expected, str) or len(expected) != 64:
            return {"arquivo": relative, "status": "REFERENCIA_INVALIDA", "sha256_esperado": expected}
        path = (repo_root / relative).resolve()
        try:
            path.relative_to(repo_root.resolve())
        except ValueError:
            return {"arquivo": relative, "status": "CAMINHO_FORA_DO_REPOSITORIO"}
        if not path.is_file():
            return {"arquivo": relative, "status": "AUSENTE", "sha256_esperado": expected}
        actual = sha256_file(path)
        return {"arquivo": relative, "status": "CONFERE" if actual.lower() == expected.lower() else "DIVERGENTE",
                "sha256_esperado": expected, "sha256_observado": actual}

    def verify_requirement_evidence(requirement_id: str, req: dict[str, Any]) -> tuple[list[dict[str, Any]], str | None]:
        evidence_checks: list[dict[str, Any]] = []
        covered_scopes: set[str] = set()
        normalized_refs: list[dict[str, Any]] = []
        for evidence in req["evidencias_de_atendimento"]:
            check = verify_source(evidence)
            check.update({"tipo": evidence.get("tipo") if isinstance(evidence, dict) else None,
                          "natureza": evidence.get("natureza") if isinstance(evidence, dict) else None,
                          "escopo": evidence.get("escopo") if isinstance(evidence, dict) else None,
                          "requisitos_associados": evidence.get("requisitos_associados", []) if isinstance(evidence, dict) else []})
            evidence_checks.append(check)
            if check["status"] != "CONFERE":
                return evidence_checks, "Arquivo de evidência ausente ou hash divergente"
            if evidence.get("natureza") not in EVIDENCE_NATURES:
                return evidence_checks, "Natureza da evidência inválida"
            if evidence.get("natureza") == "INFERENCIA":
                return evidence_checks, "Inferência não comprova requisito obrigatório"
            associations = evidence.get("requisitos_associados")
            if not isinstance(associations, list) or requirement_id not in associations:
                return evidence_checks, "Evidência sem associação explícita ao requisito"
            if evidence.get("tipo") not in ALLOWED_EVIDENCE_TYPES.get(requirement_id, set()):
                return evidence_checks, "Tipo de evidência incompatível com o requisito"
            scope = evidence.get("escopo")
            if scope not in req["escopo_requerido"]:
                return evidence_checks, "Escopo da evidência incompatível com o requisito"
            covered_scopes.add(scope)
            normalized_refs.append({"arquivo": evidence["arquivo"], "sha256": check["sha256_observado"],
                "tipo": evidence["tipo"], "natureza": evidence["natureza"], "escopo": scope,
                "requisitos_associados": evidence["requisitos_associados"]})
        missing = sorted(set(req["escopo_requerido"]) - covered_scopes)
        if missing:
            return evidence_checks, "Cobertura de escopo incompleta: " + ", ".join(missing)
        decision = req.get("decisao_responsavel")
        if not isinstance(decision, dict):
            return evidence_checks, "Decisão responsável ausente"
        if decision.get("resultado") != "COMPROVADO":
            return evidence_checks, "Decisão incompatível com comprovação do requisito"
        if not decision.get("responsavel") or not decision.get("justificativa") or decision.get("conteudo_validado") is not True:
            return evidence_checks, "Decisão sem responsável, justificativa ou validação explícita de conteúdo"
        decision_scope = decision.get("escopo")
        decision_associations = decision.get("requisitos_associados")
        if not isinstance(decision_scope, list) or set(decision_scope) != set(req["escopo_requerido"]):
            return evidence_checks, "Escopo da decisão incompatível com o requisito"
        if not isinstance(decision_associations, list) or requirement_id not in decision_associations:
            return evidence_checks, "Decisão sem associação explícita ao requisito"
        decision_check = verify_source(decision)
        decision_check["tipo"] = "DECISAO_FORMAL"
        try:
            decision_path = (repo_root / decision["arquivo"]).resolve()
            decision_document = json.loads(decision_path.read_text(encoding="utf-8-sig")) if decision_check["status"] == "CONFERE" else None
        except (KeyError, OSError, UnicodeDecodeError, json.JSONDecodeError):
            decision_document = None
        if decision_check["status"] != "CONFERE" or not isinstance(decision_document, dict):
            return evidence_checks + [decision_check], "Artefato da decisão formal ausente, inválido ou com hash divergente"
        expected_document = {"schema": "pvca01_1_decisao_requisito.v1", "resultado": decision["resultado"],
            "responsavel": decision["responsavel"], "justificativa": decision["justificativa"],
            "conteudo_validado": True,
            "escopo": sorted(decision["escopo"]), "requisitos_associados": sorted(decision["requisitos_associados"]),
            "evidencias_referenciadas": sorted(normalized_refs, key=lambda item: item["arquivo"])}
        actual_document = {key: decision_document.get(key) for key in expected_document}
        actual_document["escopo"] = sorted(actual_document["escopo"] or [])
        actual_document["requisitos_associados"] = sorted(actual_document["requisitos_associados"] or [])
        actual_document["evidencias_referenciadas"] = sorted(actual_document["evidencias_referenciadas"] or [], key=lambda item: item.get("arquivo", ""))
        if actual_document != expected_document:
            return evidence_checks + [decision_check], "Conteúdo da decisão formal diverge do contrato ou das evidências"
        return evidence_checks + [decision_check], None

    def evaluate(requirement_id: str) -> str:
        if requirement_id in states:
            return states[requirement_id]
        if requirement_id in visiting:
            raise ArtifactError("Ciclo detectado nas dependências dos requisitos")
        if requirement_id not in by_id:
            raise ArtifactError(f"Dependência desconhecida: {requirement_id}")
        visiting.add(requirement_id)
        req = by_id[requirement_id]
        dependency_states = {dep: evaluate(dep) for dep in req["dependencias"]}
        origin_checks = [verify_source(source) for source in req["origens_documentais_declaradas"]]
        decision = req["decisao_responsavel"]
        source_checks: list[dict[str, Any]] = []
        if any(dep not in {"COMPROVADO", "NAO_APLICAVEL"} for dep in dependency_states.values()):
            state, reason = "BLOQUEADO", "Dependência obrigatória não satisfeita"
        elif any(check["status"] != "CONFERE" for check in origin_checks):
            state, reason = "BLOQUEADO", "Origem documental ausente, inválida ou com hash divergente"
        elif req.get("estado_solicitado") == "NAO_APLICAVEL":
            if not req.get("justificativa"):
                state, reason = "BLOQUEADO", "Justificativa de não aplicabilidade ausente"
            elif not isinstance(decision, dict):
                state, reason = "PENDENTE", "Não aplicável requer decisão formal rastreável"
            elif (decision.get("resultado") != "NAO_APLICAVEL" or not decision.get("responsavel")
                  or not decision.get("justificativa") or decision.get("conteudo_validado") is not True):
                state, reason = "BLOQUEADO", "Decisão incompatível ou incompleta para não aplicabilidade"
            elif (not isinstance(decision.get("escopo"), list)
                  or set(decision["escopo"]) != set(req["escopo_requerido"])
                  or decision.get("requisitos_associados") != [requirement_id]):
                state, reason = "BLOQUEADO", "Decisão de não aplicabilidade com associação ou escopo divergente"
            else:
                fields = {"resultado": "NAO_APLICAVEL", "responsavel": decision["responsavel"],
                    "justificativa": decision["justificativa"], "conteudo_validado": True,
                    "escopo": sorted(decision["escopo"]),
                    "requisitos_associados": [requirement_id], "evidencias_referenciadas": []}
                check = verify_decision_artifact(decision, repo_root, schema="pvca01_1_decisao_requisito.v1", expected_fields=fields)
                source_checks.append(check)
                if check["status"] == "CONFERE":
                    state, reason = "NAO_APLICAVEL", "Não aplicabilidade documentada por decisão formal íntegra e vinculada ao escopo"
                else:
                    state, reason = "BLOQUEADO", "Artefato de não aplicabilidade ausente, inválido ou divergente"
        elif not req["evidencias_de_atendimento"]:
            state, reason = "PENDENTE", "Evidência de atendimento ainda não associada"
        else:
            source_checks, error = verify_requirement_evidence(requirement_id, req)
            if error == "Decisão responsável ausente":
                state, reason = "PENDENTE", error
            elif error:
                state, reason = "BLOQUEADO", error
            else:
                state, reason = "COMPROVADO", "Conteúdo associado, escopo completo, hashes e decisão formal conferem"
        visiting.remove(requirement_id)
        states[requirement_id] = state
        details[requirement_id] = {"estado": state, "obrigatorio": req["obrigatorio"],
            "escopo_requerido": req["escopo_requerido"], "justificativa": reason, "dependencias": dependency_states,
            "fontes_verificadas": source_checks, "origens_documentais_verificadas": origin_checks,
            "evidencias_observadas": req.get("evidencias_observadas", []),
            "evidencias_de_atendimento": req["evidencias_de_atendimento"],
            "decisao_responsavel": decision, "inferencias": []}
        return state

    for requirement_id in by_id:
        evaluate(requirement_id)
    required_states = [states[rid] for rid, req in by_id.items() if req["obrigatorio"]]
    fingerprint_payload = {rid: {"estado": item["estado"], "obrigatorio": item["obrigatorio"],
        "justificativa": item["justificativa"], "fontes_verificadas": item["fontes_verificadas"],
        "origens_documentais_verificadas": item["origens_documentais_verificadas"]}
        for rid, item in sorted(details.items())}
    fingerprint = hashlib.sha256(json.dumps(fingerprint_payload, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), default=str).encode("utf-8")).hexdigest()
    return {"requisitos": details, "sha256_estado_requisitos": fingerprint,
        "requisitos_obrigatorios_satisfeitos": all(state in {"COMPROVADO", "NAO_APLICAVEL"} for state in required_states),
        "elegibilidade_cientifica": "NENHUM_PAR_APTO", "metricas_comparativas": "NAO_CALCULADAS",
        "homologacao": False, "autorizacao_operacional": False,
        "regra": "Requisitos documentais satisfeitos permitem apenas reavaliação formal; não concedem APTO ou homologação automaticamente."}


def verify_decision_artifact(decision: dict[str, Any], repo_root: Path, *, schema: str,
                             expected_fields: dict[str, Any]) -> dict[str, Any]:
    relative, expected_hash = decision.get("arquivo"), decision.get("sha256")
    if not relative or not isinstance(expected_hash, str) or len(expected_hash) != 64:
        return {"arquivo": relative, "status": "REFERENCIA_INVALIDA"}
    path = (repo_root / relative).resolve()
    try:
        path.relative_to(repo_root.resolve())
    except ValueError:
        return {"arquivo": relative, "status": "CAMINHO_FORA_DO_REPOSITORIO"}
    if not path.is_file():
        return {"arquivo": relative, "status": "AUSENTE", "sha256_esperado": expected_hash}
    observed_hash = sha256_file(path)
    if observed_hash.lower() != expected_hash.lower():
        return {"arquivo": relative, "status": "DIVERGENTE", "sha256_esperado": expected_hash,
                "sha256_observado": observed_hash}
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"arquivo": relative, "status": "JSON_INVALIDO", "sha256_observado": observed_hash}
    expected_document = {"schema": schema, **expected_fields}
    if not isinstance(document, dict) or document != expected_document:
        return {"arquivo": relative, "status": "CONTEUDO_DIVERGENTE", "sha256_observado": observed_hash}
    return {"arquivo": relative, "status": "CONFERE", "sha256_esperado": expected_hash,
            "sha256_observado": observed_hash}


def authorize_formal_reassessment(requirement_result: dict[str, Any], decision: dict[str, Any] | None,
                                  repo_root: Path) -> dict[str, Any]:
    """Validate a scoped decision to start review; never promotes scientific eligibility."""
    requirements = requirement_result.get("requisitos", {})
    expected_requirement_ids = set(REQUIRED_REQUIREMENT_SCOPES)
    missing_requirements = sorted(expected_requirement_ids - set(requirements))
    blockers = [rid for rid, item in requirements.items()
        if item.get("obrigatorio") and rid != "reavaliacao" and item.get("estado") not in {"COMPROVADO", "NAO_APLICAVEL"}]
    blockers.extend(missing_requirements)
    pairs = ["P9/P10", "P9/P11", "P10/P11"]
    required_ids = sorted(rid for rid in expected_requirement_ids if rid != "reavaliacao")
    result = {"status": "BLOQUEADA", "motivos": [], "elegibilidade_cientifica": "NENHUM_PAR_APTO",
        "metricas_comparativas": "NAO_CALCULADAS", "homologacao": False, "autorizacao_operacional": False}
    if blockers:
        result["motivos"].append({"codigo": "REQUISITOS_PREVIOS_PENDENTES", "requisitos": blockers})
    if not isinstance(decision, dict):
        result["motivos"].append({"codigo": "DECISAO_FORMAL_AUSENTE"})
        return result
    associations = decision.get("requisitos_associados")
    metadata_valid = (decision.get("resultado") == "AUTORIZAR_REAVALIACAO"
        and bool(decision.get("responsavel")) and bool(decision.get("justificativa"))
        and decision.get("escopo_pares") == pairs
        and isinstance(associations, list) and sorted(associations) == required_ids
        and decision.get("sha256_estado_requisitos") == requirement_result.get("sha256_estado_requisitos"))
    if not metadata_valid:
        result["motivos"].append({"codigo": "DECISAO_INCOMPATIVEL_OU_ESCOPO_DIVERGENTE"})
    fields = {"resultado": "AUTORIZAR_REAVALIACAO", "responsavel": decision.get("responsavel"),
        "justificativa": decision.get("justificativa"), "escopo_pares": pairs,
        "requisitos_associados": required_ids,
        "sha256_estado_requisitos": requirement_result.get("sha256_estado_requisitos")}
    source = verify_decision_artifact(decision, repo_root, schema="pvca01_1_decisao_reavaliacao.v1", expected_fields=fields)
    result["decisao_verificada"] = source
    if source["status"] != "CONFERE":
        result["motivos"].append({"codigo": "ARTEFATO_DECISAO_AUSENTE_INVALIDO_OU_DIVERGENTE"})
    if not blockers and metadata_valid and source["status"] == "CONFERE":
        result["status"], result["motivos"] = "LIBERADA_PARA_REAVALIACAO", []
    return result


def verify_decision_artifact(decision: dict[str, Any], repo_root: Path, *, schema: str,
                             expected_fields: dict[str, Any]) -> dict[str, Any]:
    relative, expected_hash = decision.get("arquivo"), decision.get("sha256")
    if not relative or not isinstance(expected_hash, str) or len(expected_hash) != 64:
        return {"arquivo": relative, "status": "REFERENCIA_INVALIDA"}
    path = (repo_root / relative).resolve()
    try:
        path.relative_to(repo_root.resolve())
    except ValueError:
        return {"arquivo": relative, "status": "CAMINHO_FORA_DO_REPOSITORIO"}
    if not path.is_file():
        return {"arquivo": relative, "status": "AUSENTE", "sha256_esperado": expected_hash}
    observed_hash = sha256_file(path)
    if observed_hash.lower() != expected_hash.lower():
        return {"arquivo": relative, "status": "DIVERGENTE", "sha256_esperado": expected_hash, "sha256_observado": observed_hash}
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"arquivo": relative, "status": "JSON_INVALIDO", "sha256_observado": observed_hash}
    expected_document = {"schema": schema, **expected_fields}
    if not isinstance(document, dict) or document != expected_document:
        return {"arquivo": relative, "status": "CONTEUDO_DIVERGENTE", "sha256_observado": observed_hash}
    return {"arquivo": relative, "status": "CONFERE", "sha256_esperado": expected_hash, "sha256_observado": observed_hash}


def authorize_formal_reassessment(requirement_result: dict[str, Any], decision: dict[str, Any] | None,
                                  repo_root: Path) -> dict[str, Any]:
    """Authorize starting a scoped reassessment, never a scientific promotion."""
    requirements = requirement_result.get("requisitos", {})
    blockers = [rid for rid, item in requirements.items()
        if item.get("obrigatorio") and rid != "reavaliacao" and item.get("estado") not in {"COMPROVADO", "NAO_APLICAVEL"}]
    pairs = ["P9/P10", "P9/P11", "P10/P11"]
    required_ids = sorted(rid for rid, item in requirements.items() if rid != "reavaliacao" and item.get("obrigatorio"))
    result = {"status": "BLOQUEADA", "motivos": [], "elegibilidade_cientifica": "NENHUM_PAR_APTO",
        "metricas_comparativas": "NAO_CALCULADAS", "homologacao": False, "autorizacao_operacional": False}
    if blockers:
        result["motivos"].append({"codigo": "REQUISITOS_PREVIOS_PENDENTES", "requisitos": blockers})
    if not isinstance(decision, dict):
        result["motivos"].append({"codigo": "DECISAO_FORMAL_AUSENTE"})
        return result
    metadata_valid = (decision.get("resultado") == "AUTORIZAR_REAVALIACAO"
        and bool(decision.get("responsavel")) and bool(decision.get("justificativa"))
        and decision.get("escopo_pares") == pairs
        and sorted(decision.get("requisitos_associados", [])) == required_ids
        and decision.get("sha256_estado_requisitos") == requirement_result.get("sha256_estado_requisitos"))
    if not metadata_valid:
        result["motivos"].append({"codigo": "DECISAO_INCOMPATIVEL_OU_ESCOPO_DIVERGENTE"})
    decision_fields = {"resultado": "AUTORIZAR_REAVALIACAO", "responsavel": decision.get("responsavel"),
        "justificativa": decision.get("justificativa"), "escopo_pares": pairs,
        "requisitos_associados": required_ids, "sha256_estado_requisitos": requirement_result.get("sha256_estado_requisitos")}
    source = verify_decision_artifact(decision, repo_root, schema="pvca01_1_decisao_reavaliacao.v1",
        expected_fields=decision_fields)
    result["decisao_verificada"] = source
    if source["status"] != "CONFERE":
        result["motivos"].append({"codigo": "ARTEFATO_DECISAO_AUSENTE_INVALIDO_OU_DIVERGENTE"})
    if not blockers and metadata_valid and source["status"] == "CONFERE":
        result["status"], result["motivos"] = "LIBERADA_PARA_REAVALIACAO", []
    return result


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> tuple[Any | None, dict[str, Any]]:
    if not path.is_file():
        return None, {"status": "AUSENTE", "path": _relative_path(path)}
    digest = sha256_file(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, {"status": "JSON_INVALIDO", "path": _relative_path(path), "sha256": digest, "erro": str(exc)}
    return payload, {"status": "LIDO", "path": _relative_path(path), "sha256": digest, "bytes": path.stat().st_size}


def _relative_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def timestamp_info(value: Any, declared_timezone: Any) -> dict[str, Any]:
    result: dict[str, Any] = {"original": value, "timezone_declarado": declared_timezone}
    if not isinstance(value, str):
        result.update(status="AUSENTE_OU_NAO_TEXTUAL", utc=None, local=None)
        return result
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        result.update(status="INVALIDO", utc=None, local=None)
        return result
    if parsed.tzinfo is None:
        zone = str(declared_timezone or "").strip().upper()
        if zone not in {"GMT", "UTC", "ETC/UTC", "Z"}:
            result.update(status="INGENUO_SEM_ORIGEM_DE_FUSO", utc=None, local=None)
            return result
        parsed = parsed.replace(tzinfo=UTC)
        result["normalizacao"] = "Fuso GMT/UTC declarado no proprio registro; offset zero aplicado."
        naive = True
    else:
        naive = False
    as_utc = parsed.astimezone(UTC)
    result.update(
        status="VALIDO_COM_FUSO_DECLARADO" if naive else "VALIDO_COM_FUSO_NO_TIMESTAMP",
        timestamp_original_ingenuo=naive,
        utc=as_utc.isoformat(),
        local_sao_paulo=as_utc.astimezone(LOCAL_ZONE).isoformat(),
    )
    return result


def _records(phase: str, payload: Any) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    """Adaptadores presos aos contratos efetivamente observados; sem busca da maior lista."""
    if phase == "P9":
        if not isinstance(payload, dict) or payload.get("protocol") is None:
            return None, {"status": "CONTRATO_P9_INESPERADO", "caminho": "$.records"}
        records = payload.get("records")
        if not isinstance(records, list):
            return None, {"status": "P9_AGREGADO_SEM_REGISTROS", "caminho": "$.records", "total_registros_declarado": payload.get("record_count")}
        return records, {"status": "ADAPTADO", "caminho": "$.records", "contrato": "canonical_staging com protocol, model, run_datetime, record_count, records"}
    if phase in {"P10", "P11"}:
        if not isinstance(payload, list):
            return None, {"status": "CONTRATO_LISTA_PLANA_INESPERADO", "caminho": "$"}
        return payload, {"status": "ADAPTADO", "caminho": "$", "contrato": "lista plana staging long-form"}
    raise ValueError(f"Fase não suportada: {phase}")


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      default=lambda item: str(item) if isinstance(item, Decimal) else _unsupported_json(item))


def _unsupported_json(value: Any) -> Any:
    raise TypeError(f"Tipo nÃ£o serializÃ¡vel: {type(value).__name__}")


def _row_key(row: dict[str, Any]) -> tuple[str, ...] | None:
    if any(row.get(field) is None for field in IDENTITY_FIELDS):
        return None
    return tuple(_canonical(row[field]) for field in IDENTITY_FIELDS)


def inspect_records(phase: str, rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    if rows is None:
        return {"status": "SEM_REGISTROS_INDIVIDUAIS", "registros": None}
    schema_errors: list[dict[str, Any]] = []
    observed_fields: set[str] = set()
    field_types: dict[str, Counter[str]] = defaultdict(Counter)
    keys: list[tuple[str, ...] | None] = []
    exact_rows: Counter[str] = Counter()
    grouped: dict[tuple[str, ...], list[str]] = defaultdict(list)
    temporal: Counter[str] = Counter()
    timestamps: dict[str, set[str]] = {"run_datetime": set(), "forecast_datetime": set()}
    offsets: list[float] = []
    variables: Counter[str] = Counter()
    units: dict[str, set[str]] = defaultdict(set)
    corrupted_units: dict[str, set[str]] = defaultdict(set)
    naive_fields = Counter()

    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            schema_errors.append({"indice": index, "erro": "registro_nao_objeto"})
            keys.append(None)
            continue
        observed_fields.update(row)
        for field, value in row.items():
            field_types[field]["null" if value is None else type(value).__name__] += 1
        missing = sorted(ROW_FIELDS - set(row))
        if missing:
            schema_errors.append({"indice": index, "campos_ausentes": missing})
        key = _row_key(row)
        keys.append(key)
        if key is not None:
            grouped[key].append(_canonical(row))
        exact_rows[_canonical(row)] += 1
        variable = str(row.get("variable")) if row.get("variable") is not None else "<ausente>"
        variables[variable] += 1
        if row.get("unit") is not None:
            units[variable].add(str(row["unit"]))
            if "\ufffd" in str(row["unit"]):
                corrupted_units[variable].add(str(row["unit"]))
        run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
        forecast = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
        temporal[run["status"]] += 1
        temporal["forecast:" + forecast["status"]] += 1
        if run.get("timestamp_original_ingenuo"):
            naive_fields["run_datetime"] += 1
        if forecast.get("timestamp_original_ingenuo"):
            naive_fields["forecast_datetime"] += 1
        if run.get("utc"):
            timestamps["run_datetime"].add(run["utc"])
        if forecast.get("utc"):
            timestamps["forecast_datetime"].add(forecast["utc"])
        if run.get("utc") and forecast.get("utc"):
            delta = _hours(datetime.fromisoformat(forecast["utc"]) - datetime.fromisoformat(run["utc"]))
            offsets.append(delta)

    duplicate_exact = sum(count - 1 for count in exact_rows.values())
    duplicate_conflicts = 0
    duplicate_identical_key = 0
    for group in grouped.values():
        if len(group) > 1:
            if len(set(group)) == 1:
                duplicate_identical_key += len(group) - 1
            else:
                duplicate_conflicts += len(group) - 1
    base = Counter(
        tuple(_canonical(row.get(k)) for k in ("latitude", "longitude", "forecast_datetime"))
        for row in rows if isinstance(row, dict)
    )
    return {
        "status": "INSPECIONADO" if not schema_errors else "ESQUEMA_COM_ERROS",
        "registros": len(rows),
        "campos_observados": sorted(observed_fields),
        "campos_inesperados": sorted(observed_fields - ROW_FIELDS),
        "tipos_por_campo": {field: dict(sorted(counts.items())) for field, counts in sorted(field_types.items())},
        "erros_esquema_contagem": len(schema_errors),
        "erros_esquema_amostra": schema_errors[:20],
        "chave_base": ["latitude", "longitude", "forecast_datetime"],
        "combinacoes_chave_base": len(base),
        "multiplicidade_chave_base_histograma": {str(k): v for k, v in sorted(Counter(base.values()).items())},
        "chave_candidata": list(IDENTITY_FIELDS),
        "registros_sem_chave_candidata": sum(k is None for k in keys),
        "identidades_candidatas_unicas": len(grouped),
        "duplicatas_exatas": duplicate_exact,
        "duplicatas_identicas_na_chave": duplicate_identical_key,
        "duplicatas_conflitantes_na_chave": duplicate_conflicts,
        "variaveis": dict(sorted(variables.items())),
        "unidades_por_variavel": {k: sorted(v) for k, v in sorted(units.items())},
        "unidades_com_texto_corrompido": {k: sorted(v) for k, v in sorted(corrupted_units.items())},
        "timestamps": {
            field: {
                "instantes_utc_distintos": len(instants),
                "primeiro_utc": min(instants) if instants else None,
                "ultimo_utc": max(instants) if instants else None,
            }
            for field, instants in timestamps.items()
        },
        "horizontes_horas": {
            "quantidade": len(set(offsets)),
            "minimo": min(offsets) if offsets else None,
            "maximo": max(offsets) if offsets else None,
            "lacunas_horas": _gaps(offsets),
        },
        "status_temporal": dict(sorted(temporal.items())),
        "timestamps_ingenuos_normalizados_por_fuso_declarado": dict(sorted(naive_fields.items())),
        "granularidade_observada": "um registro por origem/modelo/run/local/instante previsto/variavel",
    }


def _gaps(offsets: list[Any]) -> list[Any]:
    values = sorted(set(offsets))
    return [round(b - a, 6) for a, b in zip(values, values[1:]) if b - a > 1]


def _hours(delta: Any) -> Decimal:
    micros = ((delta.days * 86400 + delta.seconds) * 1_000_000) + delta.microseconds
    return Decimal(micros) / Decimal(3_600_000_000)


def _comparison_descriptors(rows: list[dict[str, Any]]) -> dict[str, Any]:
    descriptors: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    unresolved_time: list[dict[str, Any]] = []
    duplicate_keys: dict[str, int] = {}
    indexes: dict[str, dict[tuple[Any, ...], list[dict[str, Any]]]] = {
        "instante_validade": defaultdict(list),
        "horizonte": defaultdict(list),
    }
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            missing.append({"indice": index, "campos": ["registro_objeto"]})
            continue
        absent = [
            field for field in COMPARABILITY_FIELDS
            if row.get(field) is None or (isinstance(row.get(field), str) and not row[field].strip())
        ]
        if not _is_number(row.get("latitude")):
            absent.append("latitude_numerica_finita")
        if not _is_number(row.get("longitude")):
            absent.append("longitude_numerica_finita")
        if "\ufffd" in str(row.get("unit", "")):
            absent.append("unit_legivel")
        if absent:
            missing.append({"indice": index, "campos": sorted(set(absent))})
        run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
        forecast = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
        if not run.get("utc") or not forecast.get("utc"):
            unresolved_time.append({
                "indice": index,
                "run_status": run["status"],
                "forecast_status": forecast["status"],
                "run_original": row.get("run_datetime"),
                "forecast_original": row.get("forecast_datetime"),
                "timezone_declarado": row.get("timezone"),
            })
            continue
        horizon = _hours(datetime.fromisoformat(forecast["utc"]) - datetime.fromisoformat(run["utc"]))
        descriptor = {
            "source": row.get("source"), "model": row.get("model"),
            "latitude": row.get("latitude"), "longitude": row.get("longitude"),
            "cell_selection": row.get("cell_selection"), "variable": row.get("variable"),
            "unit": row.get("unit"), "run_utc": run["utc"],
            "valid_utc": forecast["utc"], "horizon_hours": horizon,
            "value_missing": row.get("value") is None or row.get("value_status") == "MISSING",
            "value_numeric": _is_number(row.get("value")) and row.get("value_status") == "NUMERIC",
        }
        descriptors.append(descriptor)
        if horizon < 0:
            unresolved_time.append({
                "indice": index,
                "run_status": "VALIDO",
                "forecast_status": "ANTERIOR_A_EXECUCAO",
                "run_original": row.get("run_datetime"),
                "forecast_original": row.get("forecast_datetime"),
                "timezone_declarado": row.get("timezone"),
            })
            continue
        if absent:
            continue
        common_key = (
            descriptor["source"], descriptor["model"], descriptor["latitude"],
            descriptor["longitude"], descriptor["cell_selection"], descriptor["variable"], descriptor["unit"],
        )
        indexes["instante_validade"][common_key + (descriptor["valid_utc"],)].append(descriptor)
        indexes["horizonte"][common_key + (descriptor["horizon_hours"],)].append(descriptor)
    return {
        "descriptors": descriptors,
        "missing": missing,
        "unresolved_time": unresolved_time,
        "indexes": indexes,
    }


def _metadata_conflicts(a: list[dict[str, Any]], b: list[dict[str, Any]]) -> list[str]:
    reasons: list[str] = []
    for field, reason in (("model", "MODELO_DIVERGENTE"), ("source", "ORIGEM_DIVERGENTE_SEM_MAPEAMENTO_DOCUMENTADO")):
        left = {row.get(field) for row in a if row.get(field) is not None}
        right = {row.get(field) for row in b if row.get(field) is not None}
        if left and right and not left.intersection(right):
            reasons.append(reason)
    grid_a = {(row.get("latitude"), row.get("longitude"), row.get("cell_selection")) for row in a}
    grid_b = {(row.get("latitude"), row.get("longitude"), row.get("cell_selection")) for row in b}
    if grid_a and grid_b and not grid_a.intersection(grid_b):
        reasons.append("GRADE_ESPACIAL_DIVERGENTE_SEM_TRANSFORMACAO_DOCUMENTADA")
    vars_a = {row.get("variable") for row in a}
    vars_b = {row.get("variable") for row in b}
    shared_vars = vars_a & vars_b
    if vars_a and vars_b and not shared_vars:
        reasons.append("SEM_VARIAVEIS_COMUNS")
    incompatible_units = []
    for variable in shared_vars:
        unit_a = {row.get("unit") for row in a if row.get("variable") == variable}
        unit_b = {row.get("unit") for row in b if row.get("variable") == variable}
        if unit_a and unit_b and not unit_a.intersection(unit_b):
            incompatible_units.append(str(variable))
    if incompatible_units:
        reasons.append("UNIDADE_INCOMPATIVEL_PARA_VARIAVEIS:" + ",".join(sorted(incompatible_units)))
    return reasons


def _assess_alignment(
    mode: str,
    left: dict[tuple[Any, ...], list[dict[str, Any]]],
    right: dict[tuple[Any, ...], list[dict[str, Any]]],
    missing: list[dict[str, Any]],
    unresolved_time: list[dict[str, Any]],
    metadata_conflicts: list[str],
    executions_distinct: bool,
) -> dict[str, Any]:
    common = sorted(set(left) & set(right), key=_canonical)
    duplicate_count = sum(max(0, len(group) - 1) for group in left.values()) + sum(max(0, len(group) - 1) for group in right.values())
    value_missing = sum(
        row["value_missing"]
        for key in common
        for row in left[key] + right[key]
    )
    numeric_pairs = sum(
        len([row for row in left[key] if row["value_numeric"]]) > 0
        and len([row for row in right[key] if row["value_numeric"]]) > 0
        for key in common
    )
    reasons = list(metadata_conflicts)
    if not executions_distinct:
        reasons.append("EXECUCOES_NAO_DISTINTAS_OU_PROVENIENCIA_DE_RUN_INSUFICIENTE")
    if unresolved_time:
        reasons.append("TIMESTAMP_SEM_INSTANTE_RESOLVIDO")
    if missing:
        reasons.append("PROVENIENCIA_OU_CAMPOS_OBRIGATORIOS_INCOMPLETOS")
    if duplicate_count:
        reasons.append("DUPLICIDADE_IMPEDE_CORRESPONDENCIA_UNIVOCA")
    if value_missing:
        reasons.append("VALORES_AUSENTES_NAS_CORRESPONDENCIAS")
    n_left, n_right = sum(map(len, left.values())), sum(map(len, right.values()))
    coverage = len(common) / max(n_left, n_right) if max(n_left, n_right) else 0.0
    if common and not duplicate_count and executions_distinct:
        complete = len(common) == n_left == n_right and not missing and not unresolved_time
        status = "ELEGIVEL" if complete and value_missing == 0 else "PARCIALMENTE_ELEGIVEL"
        if not complete:
            reasons.append("CORRESPONDENCIA_OU_COBERTURA_PARCIAL")
    else:
        hard_conflicts = [reason for reason in metadata_conflicts if not reason.startswith("ORIGEM_DIVERGENTE_SEM_MAPEAMENTO_DOCUMENTADO")]
        if hard_conflicts:
            status = "INCOMPATIVEL"
        elif duplicate_count or not executions_distinct:
            status = "INDETERMINADO"
        elif missing or unresolved_time or "ORIGEM_DIVERGENTE_SEM_MAPEAMENTO_DOCUMENTADO" in metadata_conflicts:
            status = "INDETERMINADO"
        elif metadata_conflicts:
            status = "INCOMPATIVEL"
        else:
            status = "INCOMPATIVEL"
            reasons.append("SEM_CHAVES_DE_ALINHAMENTO_EM_COMUM")
    return {
        "status": status,
        "modalidade": mode,
        "correspondencias_unicas": len(common),
        "registros_indexados_primeiro": n_left,
        "registros_indexados_segundo": n_right,
        "cobertura_sobre_maior_lado": round(coverage, 6),
        "pares_com_valor_numerico_em_ambos": numeric_pairs,
        "valores_ausentes_nas_correspondencias": value_missing,
        "chaves_duplicadas": duplicate_count,
        "motivos": sorted(set(reasons)),
        "campos_ausentes": missing[:50],
        "timestamps_nao_resolvidos": unresolved_time[:50],
    }


def evaluate_pair_eligibility(a: list[dict[str, Any]] | None, b: list[dict[str, Any]] | None) -> dict[str, Any]:
    """Avalia modalidades independentes; nunca converte alinhamento por horizonte em alinhamento por validade."""
    left = _comparison_descriptors(a or [])
    right = _comparison_descriptors(b or [])
    metadata_conflicts = _metadata_conflicts(left["descriptors"], right["descriptors"])
    runs_a = {row["run_utc"] for row in left["descriptors"]}
    runs_b = {row["run_utc"] for row in right["descriptors"]}
    distinct_runs = bool(runs_a and runs_b and runs_a.isdisjoint(runs_b))
    missing = [
        {"lado": side, **entry}
        for side, summary in (("primeiro", left), ("segundo", right))
        for entry in summary["missing"]
    ]
    if a is None:
        missing.append({"lado": "primeiro", "indice": None, "campos": ["fonte_de_registros"]})
    if b is None:
        missing.append({"lado": "segundo", "indice": None, "campos": ["fonte_de_registros"]})
    unresolved = [
        {"lado": side, **entry}
        for side, summary in (("primeiro", left), ("segundo", right))
        for entry in summary["unresolved_time"]
    ]
    validity = _assess_alignment(
        "instante_validade_utc", left["indexes"]["instante_validade"], right["indexes"]["instante_validade"],
        missing, unresolved, metadata_conflicts, distinct_runs,
    )
    horizon = _assess_alignment(
        "horizonte_desde_run", left["indexes"]["horizonte"], right["indexes"]["horizonte"],
        missing, unresolved, metadata_conflicts, distinct_runs,
    )
    values_missing = sum(row["value_missing"] for row in left["descriptors"] + right["descriptors"])
    descriptive_status = "INDETERMINADO" if missing or unresolved or not left["descriptors"] or not right["descriptors"] else (
        "PARCIALMENTE_ELEGIVEL" if values_missing or metadata_conflicts else "ELEGIVEL"
    )
    descriptive_reasons = list(metadata_conflicts)
    if not distinct_runs:
        descriptive_reasons.append("EXECUCOES_NAO_DISTINTAS_OU_RUN_INDETERMINADO")
    if values_missing:
        descriptive_reasons.append("VALORES_AUSENTES; RESUMOS_DEVEM_INFORMAR_COBERTURA")
    if left["descriptors"] and right["descriptors"]:
        times_a = {row["valid_utc"] for row in left["descriptors"]}
        times_b = {row["valid_utc"] for row in right["descriptors"]}
        if times_a != times_b:
            descriptive_reasons.append("JANELAS_DE_VALIDADE_DISTINTAS; MANTER_SERIES_SEPARADAS")
    if not descriptive_reasons and descriptive_status == "ELEGIVEL":
        descriptive_reasons.append("DESCREVER_SERIES_SEPARADAMENTE; SEM_TESTE_DE_EQUIVALENCIA")
    statuses = (validity["status"], horizon["status"])
    if "ELEGIVEL" in statuses:
        pair_status = "ELEGIVEL" if validity["status"] == "ELEGIVEL" else "PARCIALMENTE_ELEGIVEL"
    elif "PARCIALMENTE_ELEGIVEL" in statuses:
        pair_status = "PARCIALMENTE_ELEGIVEL"
    elif "INDETERMINADO" in statuses:
        pair_status = "INDETERMINADO"
    else:
        pair_status = "INCOMPATIVEL"
    return {
        "status_par": pair_status,
        "execucoes_distintas": distinct_runs,
        "execucoes_primeiro_utc": sorted(runs_a),
        "execucoes_segundo_utc": sorted(runs_b),
        "campos_minimos": list(COMPARABILITY_FIELDS),
        "conflitos_de_metadados": metadata_conflicts,
        "instante_validade": validity,
        "horizonte": horizon,
        "descritiva_independente": {
            "status": descriptive_status,
            "escopo": "perfis/contagens de cada série separadamente; sem alinhar valores nem inferir equivalência",
            "motivos": sorted(set(descriptive_reasons)),
            "valores_ausentes_total": values_missing,
        },
        "status_par_regra": "prioriza validade exata; horizonte elegível sem validade exata permanece PARCIALMENTE_ELEGIVEL",
        "conclusao_cientifica": "BLOQUEADA; elegibilidade técnica não é estabilidade, equivalência ou homologação",
    }


def compare_phases(data: dict[str, list[dict[str, Any]] | None], inspected: dict[str, dict[str, Any]]) -> dict[str, Any]:
    comparisons: list[dict[str, Any]] = []
    phases = ("P9", "P10", "P11")
    for i, left in enumerate(phases):
        for right in phases[i + 1:]:
            a, b = data[left], data[right]
            if a is None or b is None:
                comparisons.append({
                    "par": [left, right],
                    "status": "IMPOSSIVEL_SEM_REGISTROS",
                    "identidades_comuns": None,
                    "elegibilidade": evaluate_pair_eligibility(a, b),
                })
                continue
            keys_a = {_row_key(row): row for row in a if isinstance(row, dict) and _row_key(row) is not None}
            keys_b = {_row_key(row): row for row in b if isinstance(row, dict) and _row_key(row) is not None}
            common = sorted(set(keys_a) & set(keys_b))
            equal_content = sum(_canonical(keys_a[k]) == _canonical(keys_b[k]) for k in common)
            variables_a = {str(row.get("variable")) for row in a if isinstance(row, dict)}
            variables_b = {str(row.get("variable")) for row in b if isinstance(row, dict)}
            horizons_a = _horizon_index(a)
            horizons_b = _horizon_index(b)
            shared_vars = sorted(variables_a & variables_b)
            shared_horizons = sorted(horizons_a & horizons_b)
            spatial_a = {(row.get("latitude"), row.get("longitude")) for row in a if isinstance(row, dict)}
            spatial_b = {(row.get("latitude"), row.get("longitude")) for row in b if isinstance(row, dict)}
            units_a = _units_by_variable(a)
            units_b = _units_by_variable(b)
            unit_comparison = {
                variable: {
                    "primeiro": sorted(units_a.get(variable, set())),
                    "segundo": sorted(units_b.get(variable, set())),
                    "unidades_em_comum": sorted(units_a.get(variable, set()) & units_b.get(variable, set())),
                    "status": (
                        "TEXTO_DE_UNIDADE_CORROMPIDO"
                        if any("\ufffd" in unit for unit in units_a.get(variable, set()) | units_b.get(variable, set()))
                        else "COMPATIVEL" if units_a.get(variable, set()) & units_b.get(variable, set())
                        else "INCOMPATIVEL_OU_INDETERMINADA"
                    ),
                }
                for variable in shared_vars
            }
            descriptive_values = _compare_by_horizon(a, b)
            eligibility = evaluate_pair_eligibility(a, b)
            provenance_diff = {}
            for field in ("source", "model", "run_datetime"):
                values_left = sorted({str(row.get(field)) for row in a if isinstance(row, dict)})
                values_right = sorted({str(row.get(field)) for row in b if isinstance(row, dict)})
                if values_left != values_right:
                    provenance_diff[field] = {"primeiro": values_left, "segundo": values_right}
            classifications = []
            if not common:
                classifications.append("AUSENCIA_DE_CORRESPONDENCIA_DE_IDENTIDADE")
            if any(item["status"] == "INCOMPATIVEL_OU_INDETERMINADA" for item in unit_comparison.values()):
                classifications.append("INCOMPATIBILIDADE_OU_INDETERMINACAO_DE_UNIDADE")
            if any(item["status"] == "TEXTO_DE_UNIDADE_CORROMPIDO" for item in unit_comparison.values()):
                classifications.append("UNIDADE_COM_TEXTO_CORROMPIDO")
            if provenance_diff:
                classifications.append("DIVERGENCIA_DE_PROVENIENCIA_OU_EXECUCAO")
            if not (spatial_a & spatial_b):
                classifications.append("DIVERGENCIA_DE_COBERTURA_ESPACIAL")
            if not shared_horizons:
                classifications.append("DIVERGENCIA_DE_COBERTURA_TEMPORAL")
            comparisons.append({
                "par": [left, right],
                "status": "COMPARACAO_DE_IDENTIDADE_EXECUTADA",
                "identidades_comuns": len(common),
                "somente_primeiro": len(keys_a) - len(common),
                "somente_segundo": len(keys_b) - len(common),
                "conteudos_iguais_nas_identidades_comuns": equal_content,
                "conteudo_comparavel": bool(common),
                "variaveis_comuns": shared_vars,
                "unidades_por_variavel": unit_comparison,
                "horizontes_comuns_horas": shared_horizons,
                "locais_iguais": bool(spatial_a & spatial_b),
                "locais_primeiro": [list(x) for x in sorted(spatial_a)],
                "locais_segundo": [list(x) for x in sorted(spatial_b)],
                "diferencas_de_proveniencia": provenance_diff,
                "elegibilidade": eligibility,
                "valores_por_horizonte": descriptive_values,
                "interpretacao_valores_por_horizonte": (
                    "ALINHAMENTO_TECNICO_ELEGIVEL; sem conclusão científica"
                    if eligibility["horizonte"]["status"] in {"ELEGIVEL", "PARCIALMENTE_ELEGIVEL"}
                    else "NAO_ELEGIVEL_PARA_COMPARACAO; contagens mantidas somente como diagnóstico descritivo legado"
                ),
                "classificacoes_divergencia": classifications,
                "comparacao_por_horizonte": "DESCRITIVA_ENTRE_EXECUCOES; forecast_datetime distintos; não declara equivalência científica",
            })
    return {
        "camadas": ["integridade", "esquema", "identidade_proveniencia", "elegibilidade_por_modalidade", "alinhamento_temporal", "cobertura_espacial_temporal", "valores", "divergencias", "conclusao"],
        "protocolo_comparabilidade": "pvca01_1_elegibilidade_comparacao.v1",
        "pares": comparisons,
        "conclusao": "INCONCLUSIVA_QUANTO_A_EQUIVALENCIA_CIENTIFICA",
    }


PAIR_DIMENSIONS = ("source", "model", "latitude", "longitude", "cell_selection", "variable", "unit")
PAIR_REQUIRED = PAIR_DIMENSIONS + ("run_datetime", "forecast_datetime", "timezone")


def _decision_state(rows: list[dict[str, Any]] | None, provenance: str) -> dict[str, Any]:
    if rows is None or not rows:
        return {"status": "INDETERMINADO", "motivos": ["REGISTROS_INDISPONIVEIS"], "campos_ausentes": ["registros"]}
    missing: set[str] = set()
    invalid: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            missing.add("registro")
            continue
        for field in PAIR_REQUIRED:
            if row.get(field) is None or (isinstance(row.get(field), str) and not row[field].strip()):
                missing.add(field)
        if not _is_number(row.get("latitude")):
            missing.add("latitude_numerica")
        if not _is_number(row.get("longitude")):
            missing.add("longitude_numerica")
        run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
        valid = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
        if not run.get("utc"):
            invalid.add("run_datetime_verificavel")
        if not valid.get("utc"):
            invalid.add("forecast_datetime_verificavel")
    absent = sorted(missing | invalid)
    reasons = []
    if missing:
        reasons.append("DIMENSOES_MINIMAS_AUSENTES")
    if invalid:
        reasons.append("DIMENSOES_TEMPORAIS_NAO_VERIFICAVEIS")
    if provenance != "CONFERE":
        absent.append("vinculo_de_proveniencia")
        reasons.append("PROVENIENCIA_NAO_CONFIRMADA_POR_HASH")
    status = "APTO" if not absent else "INDETERMINADO"
    return {
        "status": status,
        "motivos": sorted(reasons) if reasons else ["DIMENSOES_MINIMAS_E_PROVENIENCIA_CONFIRMADAS"],
        "campos_ausentes": sorted(set(absent)),
        "registros_inspecionados": len(rows),
        "proveniencia_hash": provenance,
    }


def _phase_map(rows: list[dict[str, Any]] | None, mode: str) -> tuple[dict[tuple[Any, ...], dict[str, Any]], dict[str, Any]]:
    if rows is None:
        return {}, {"ausentes": ["registros"], "duplicatas_exatas_deduplicadas": 0, "identidades_conflitantes": 0}
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    absent: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            absent.add("registro_objeto")
            continue
        for field in PAIR_REQUIRED:
            if row.get(field) is None or (isinstance(row.get(field), str) and not row[field].strip()):
                absent.add(field)
        run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
        valid = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
        if not run.get("utc") or not valid.get("utc"):
            absent.add("instante_temporal_verificavel")
            continue
        horizon = _hours(datetime.fromisoformat(valid["utc"]) - datetime.fromisoformat(run["utc"]))
        key = tuple(row.get(field) for field in PAIR_DIMENSIONS)
        key += (valid["utc"] if mode == "A_VALIDADE" else horizon,)
        grouped[key].append(row)
    result: dict[tuple[Any, ...], dict[str, Any]] = {}
    exact_dups = conflicts = 0
    for key, items in grouped.items():
        unique = {_canonical(item): item for item in items}
        exact_dups += len(items) - len(unique)
        if len(unique) > 1:
            conflicts += 1
        else:
            result[key] = next(iter(unique.values()))
    return result, {
        "ausentes": sorted(absent),
        "duplicatas_exatas_deduplicadas": exact_dups,
        "identidades_conflitantes": conflicts,
    }


def _pair_decision(left_name: str, right_name: str, data: dict[str, list[dict[str, Any]] | None], mode: str,
                   provenance: dict[str, str]) -> dict[str, Any]:
    left_rows, right_rows = data[left_name], data[right_name]
    missing_provenance = [phase for phase in (left_name, right_name) if provenance.get(phase) != "CONFERE"]
    if left_rows is None or right_rows is None:
        return {"modo": mode, "fases": [left_name, right_name], "status": "INDETERMINADO",
                "motivos": ["IDENTIDADE_INDETERMINADA", "REGISTROS_INDISPONIVEIS"], "campos_ausentes": ["registros"]}
    conflicts: list[str] = []
    for field, reason in (("model", "MODELO_DIVERGENTE"), ("latitude", "GRADE_ESPACIAL_DIVERGENTE"),
                          ("longitude", "GRADE_ESPACIAL_DIVERGENTE"), ("cell_selection", "GRADE_ESPACIAL_DIVERGENTE")):
        a = {row.get(field) for row in left_rows if isinstance(row, dict) and row.get(field) is not None}
        b = {row.get(field) for row in right_rows if isinstance(row, dict) and row.get(field) is not None}
        if a and b and not a.intersection(b):
            conflicts.append(reason)
    source_a = {row.get("source") for row in left_rows if isinstance(row, dict) and row.get("source") is not None}
    source_b = {row.get("source") for row in right_rows if isinstance(row, dict) and row.get("source") is not None}
    source_unresolved = bool(source_a and source_b and not source_a.intersection(source_b))
    if source_unresolved:
        conflicts.append("ORIGEM_DIVERGENTE_SEM_ALIAS_DOCUMENTAL")
    vars_a = {row.get("variable") for row in left_rows if isinstance(row, dict) and row.get("variable") is not None}
    vars_b = {row.get("variable") for row in right_rows if isinstance(row, dict) and row.get("variable") is not None}
    if vars_a and vars_b and not vars_a.intersection(vars_b):
        conflicts.append("SEM_VARIAVEIS_COMUNS")
    units_bad = sorted(str(var) for var in vars_a & vars_b if
                       {r.get("unit") for r in left_rows if isinstance(r, dict) and r.get("variable") == var and r.get("unit") is not None}.isdisjoint(
                           {r.get("unit") for r in right_rows if isinstance(r, dict) and r.get("variable") == var and r.get("unit") is not None}))
    if units_bad:
        conflicts.append("UNIDADE_DIVERGENTE:" + ",".join(units_bad))
    ka, da = _phase_map(left_rows, mode)
    kb, db = _phase_map(right_rows, mode)
    common = sorted(set(ka) & set(kb), key=_canonical)
    all_missing = sorted(set(da["ausentes"] + db["ausentes"]))
    ambiguity = da["identidades_conflitantes"] + db["identidades_conflitantes"]
    reasons = list(conflicts)
    if missing_provenance:
        all_missing.append("proveniencia_hash:" + ",".join(missing_provenance))
        reasons.append("PROVENIENCIA_NAO_CONFIRMADA")
    if ambiguity:
        reasons.append("DUPLICIDADE_COM_CONTEUDO_CONFLITANTE")
    if all_missing:
        reasons.append("INTERSECCAO_NAO_CALCULAVEL")
    elif not common and not conflicts:
        reasons.append("SEM_INTERSECAO")
    elif common and len(common) < max(len(ka), len(kb)):
        reasons.append("CORRESPONDENCIA_PARCIAL")
    if conflicts and any(not item.startswith("ORIGEM_DIVERGENTE") for item in conflicts):
        status = "BLOQUEADO"
    elif missing_provenance or all_missing or source_unresolved or ambiguity:
        status = "INDETERMINADO"
    elif not common:
        status = "BLOQUEADO"
    else:
        status = "APTO"
    if status == "APTO" and len(common) < max(len(ka), len(kb)):
        classification = "PARCIALMENTE_ELEGIVEL"
    elif status == "APTO":
        classification = "ELEGIVEL"
    elif status == "BLOQUEADO":
        classification = "INCOMPATIVEL" if conflicts else "SEM_INTERSECAO"
    else:
        classification = "INDETERMINADO"
    eligible = []
    missing_values = 0
    for key in common:
        lrow, rrow = ka[key], kb[key]
        if lrow.get("value") is None or rrow.get("value") is None or lrow.get("value_status") == "MISSING" or rrow.get("value_status") == "MISSING":
            missing_values += 1
        eligible.append({"chave": [str(x) if isinstance(x, Decimal) else x for x in key],
                         "valor_ausente_primeiro": lrow.get("value") is None or lrow.get("value_status") == "MISSING",
                         "valor_ausente_segundo": rrow.get("value") is None or rrow.get("value_status") == "MISSING"})
    return {
        "modo": mode, "fases": [left_name, right_name], "status": status,
        "classificacao": classification,
        "motivos": sorted(set(reasons)) if reasons else ["REQUISITOS_CONFIRMADOS_E_INTERSECAO_NAO_VAZIA"],
        "campos_ausentes": sorted(set(all_missing)),
        "origens_observadas": {left_name: sorted(str(x) for x in source_a), right_name: sorted(str(x) for x in source_b)},
        "proveniencia_confirmada": not missing_provenance,
        "registros_indexados": {left_name: len(ka), right_name: len(kb)},
        "identidades_conflitantes": ambiguity,
        "duplicatas_exatas_deduplicadas": da["duplicatas_exatas_deduplicadas"] + db["duplicatas_exatas_deduplicadas"],
        "intersecao_elegivel_contagem": len(common) if not all_missing and not ambiguity and not source_unresolved and not conflicts and not missing_provenance else None,
        "correspondencias": eligible if status == "APTO" else [],
        "valores_ausentes_em_pares_correspondentes": missing_values,
        "conclusao_cientifica": "INCONCLUSIVA; elegibilidade tecnica nao demonstra equivalencia, estabilidade ou homologacao",
    }


def formal_decisions(data: dict[str, list[dict[str, Any]] | None], provenance: dict[str, str]) -> list[dict[str, Any]]:
    phases = ("P9", "P10", "P11")
    decisions: list[dict[str, Any]] = []
    for mode in ("A_VALIDADE", "B_HORIZONTE"):
        for i, left in enumerate(phases):
            for right in phases[i + 1:]:
                decisions.append(_pair_decision(left, right, data, mode, provenance))
    for phase in phases:
        item = _decision_state(data[phase], provenance.get(phase, "DIVERGENTE_OU_AUSENTE"))
        decisions.append({"modo": "C_INDIVIDUAL", "fases": [phase], **item,
                          "conclusao_cientifica": "CARACTERIZACAO_INDEPENDENTE; sem comparacao entre fases"})
    return decisions


def _units_by_variable(rows: list[dict[str, Any]]) -> dict[str, set[str]]:
    units: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if isinstance(row, dict) and row.get("variable") is not None and row.get("unit") is not None:
            units[str(row["variable"])].add(str(row["unit"]))
    return units


def _compare_by_horizon(a: list[dict[str, Any]], b: list[dict[str, Any]]) -> dict[str, Any]:
    def index(rows: list[dict[str, Any]]) -> dict[tuple[Any, ...], Any]:
        output: dict[tuple[Any, ...], Any] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
            forecast = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
            if not run.get("utc") or not forecast.get("utc"):
                continue
            horizon = _hours(datetime.fromisoformat(forecast["utc"]) - datetime.fromisoformat(run["utc"]))
            key = (row.get("model"), row.get("latitude"), row.get("longitude"), row.get("cell_selection"), row.get("variable"), row.get("unit"), horizon)
            # Ambiguous keys are excluded instead of silently selecting one record.
            output[key] = row.get("value") if key not in output else _AMBIGUOUS
        return output

    left, right = index(a), index(b)
    keys = set(left) & set(right)
    corrupted_units = {key[5] for key in keys if isinstance(key[5], str) and "\ufffd" in key[5]}
    valid_unit_keys = {key for key in keys if key[5] not in corrupted_units}
    comparable = [key for key in valid_unit_keys if left[key] is not _AMBIGUOUS and right[key] is not _AMBIGUOUS]
    numeric = [key for key in comparable if _is_number(left[key]) and _is_number(right[key])]
    exact = sum(left[key] == right[key] for key in numeric)
    return {
        "base": ["model", "latitude", "longitude", "cell_selection", "variable", "unit", "horizonte_horas"],
        "correspondencias_sem_identidade_de_execucao": len(comparable),
        "chaves_ambiguas_excluidas": sum(left.get(key) is _AMBIGUOUS or right.get(key) is _AMBIGUOUS for key in keys),
        "correspondencias_excluidas_por_unidade_corrompida": len(keys - valid_unit_keys),
        "pares_numericos_comparados": len(numeric),
        "valores_numericos_iguais": exact,
        "valores_numericos_diferentes": len(numeric) - exact,
        "resultado": "DESCRITIVO_ENTRE_RUNS_DISTINTOS; não representa igualdade de identidade ou estabilidade",
    }


_AMBIGUOUS = object()


def _is_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (Number, Decimal)):
        return False
    if isinstance(value, Decimal):
        return value.is_finite()
    return math.isfinite(value)


def _horizon_index(rows: list[dict[str, Any]]) -> set[float]:
    horizons: set[float] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        run = timestamp_info(row.get("run_datetime"), row.get("timezone"))
        forecast = timestamp_info(row.get("forecast_datetime"), row.get("timezone"))
        if run.get("utc") and forecast.get("utc"):
            horizons.add(_hours(datetime.fromisoformat(forecast["utc"]) - datetime.fromisoformat(run["utc"])))
    return horizons


def build_report(inputs: dict[str, Path], generated_utc: str | None = None) -> dict[str, Any]:
    artifacts: dict[str, dict[str, Any]] = {}
    payloads: dict[str, Any] = {}
    for name, path in inputs.items():
        payload, info = read_json(path)
        if name == "conciliacao_temporal_v4.json":
            info["opcional"] = True
        info["sha256_esperado"] = EXPECTED.get(name)
        info["integridade_hash_historico"] = (
            "CONFERE" if name in EXPECTED and info.get("sha256") == EXPECTED[name]
            else "DIVERGENTE" if name in EXPECTED and info.get("sha256")
            else "NAO_APLICAVEL"
        )
        artifacts[name] = info
        payloads[name] = payload

    summary = payloads.get("staging_p9_resultado.json")
    p9_origin_path = inputs["staging_p9_resultado.json"].parent.parent.parent / "raw" / "g74_p0" / "canonical_staging" / "regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json"
    if isinstance(summary, dict) and isinstance(summary.get("arquivo_origem"), str):
        # The origin path is resolved from the repository root, never by scanning for a large list.
        declared = Path(summary["arquivo_origem"])
        p9_origin_path = (ROOT / declared).resolve()
        if ROOT not in p9_origin_path.parents:
            p9_origin_path = ROOT / "__invalid_p9_origin__"
    p9_payload, p9_info = read_json(p9_origin_path)
    artifacts["P9_origem_canonica"] = p9_info
    if isinstance(summary, dict):
        declared_hash = summary.get("sha256_origem")
        p9_info["sha256_declarado_no_staging"] = declared_hash
        p9_info["vinculo_com_staging"] = "CONFERE" if declared_hash and p9_info.get("sha256") == declared_hash else "DIVERGENTE_OU_AUSENTE"
        if summary.get("total_registros") != (p9_payload.get("record_count") if isinstance(p9_payload, dict) else None):
            p9_info["contagem_resumo_vs_origem"] = "DIVERGENTE"
        else:
            p9_info["contagem_resumo_vs_origem"] = "CONFERE"

    phase_payloads = {
        "P9": p9_payload,
        "P10": payloads.get("P10_staging.json"),
        "P11": payloads.get("P11_staging.json"),
    }
    data: dict[str, list[dict[str, Any]] | None] = {}
    adapters: dict[str, Any] = {}
    phases: dict[str, Any] = {}
    for phase, payload in phase_payloads.items():
        rows, adapter = _records(phase, payload)
        if rows is not None:
            bad = [idx for idx, row in enumerate(rows) if not isinstance(row, dict)]
            if bad:
                adapter["status"] = "REGISTROS_NAO_OBJETO"
                adapter["indices_invalidos"] = bad[:20]
                rows = None
        data[phase] = rows
        adapters[phase] = adapter
        phases[phase] = inspect_records(phase, rows)
    for phase, key in (("P9", "P9_origem_canonica"), ("P10", "P10_staging.json"), ("P11", "P11_staging.json")):
        if artifacts[key].get("status") != "LIDO":
            phases[phase]["status"] = artifacts[key].get("status", "AUSENTE")
    validation_links = {"P9": p9_info.get("vinculo_com_staging", "DIVERGENTE_OU_AUSENTE")}
    for phase, staging_key, validation_key in (
        ("P10", "P10_staging.json", "P10_staging_resultado.json"),
        ("P11", "P11_staging.json", "P11_staging_resultado.json"),
    ):
        validation = payloads.get(validation_key)
        expected_source = validation.get("sha256_origem") if isinstance(validation, dict) else None
        actual_source = artifacts[staging_key].get("sha256")
        validation_links[phase] = {
            "sha256_origem_declarado": expected_source,
            "sha256_staging": actual_source,
            "vinculo": "CONFERE" if expected_source and expected_source == actual_source else "DIVERGENTE_OU_AUSENTE",
            "contagem_declarada": validation.get("total_registros") if isinstance(validation, dict) else None,
            "contagem_observada": len(data[phase]) if data[phase] is not None else None,
            "contagem_vinculo": "CONFERE" if isinstance(validation, dict) and validation.get("total_registros") == (len(data[phase]) if data[phase] is not None else None) else "DIVERGENTE_OU_AUSENTE",
        }
    optional_missing = [name for name, info in artifacts.items() if info.get("opcional") and info.get("status") != "LIDO"]
    required_keys = [name for name, info in artifacts.items() if not info.get("opcional")]
    hashes_ok = all(artifacts[name].get("status") == "LIDO" for name in required_keys)
    historical_checks = {name: artifacts[name]["integridade_hash_historico"] for name in EXPECTED if name in artifacts}
    decision_provenance = {
        "P9": "CONFERE" if validation_links.get("P9") == "CONFERE" else str(validation_links.get("P9")),
        "P10": str(validation_links.get("P10", {}).get("vinculo", "DIVERGENTE_OU_AUSENTE")),
        "P11": str(validation_links.get("P11", {}).get("vinculo", "DIVERGENTE_OU_AUSENTE")),
    }
    decisions = formal_decisions(data, decision_provenance)
    documentary_files = (
        ("docs/governance/G7_5_G3_V6_FECHAMENTO_FINAL_ANTES_G4_20261007.txt", ["secoes 2, 12; linhas 34-42, 810-816"], "Define source canÃ´nico como slug e rejeita o nome longo como chave; nÃ£o declara explicitamente o rÃ³tulo dos stagings como alias.") ,
        ("tools/pvca01_1_gerar_p10.py", ["linhas 18-20, 51-60"], "Consulta pelo slug e materializa o rÃ³tulo Open-Meteo Single Runs API em P10."),
        ("tools/g74_p0_probe.py", ["funÃ§Ã£o canonical_record, linhas 245-267"], "Materializa o rÃ³tulo Open-Meteo Single Runs API; nÃ£o prova sozinho equivalÃªncia semÃ¢ntica com P11."),
        ("clima/single_runs.py", ["constantes SOURCE/MODEL e parser, linhas 18-20, 170-220"], "Declara slug e leitura do fuso do payload para converter datas sem offset."),
    )
    evidence = [
        {"documento": name, "localizacao_logica": locations, "sha256": sha256_file(ROOT / name), "observacao": note}
        for name, locations, note in documentary_files if (ROOT / name).is_file()
    ]
    scientific_pairs = None
    protocol_path = ROOT / "research_outputs" / "PVCA-01.1" / "avaliacao_elegibilidade" / "PROTOCOLO_REQUISITOS_CIENTIFICOS_V2.json"
    real_inputs = all(path.resolve().is_relative_to(ROOT.resolve()) for key, path in inputs.items()
                      if key in {"P10_staging.json", "P11_staging.json"})
    if real_inputs and protocol_path.is_file():
        protocol_payload, protocol_info = read_json(protocol_path)
        if isinstance(protocol_payload, dict) and protocol_info.get("status") == "LIDO":
            evidence_catalog = build_requirement_evidence_catalog(protocol_payload, ROOT)
            scientific_pairs = evaluate_observed_pairs(evidence_catalog, ROOT)
            scientific_pairs["protocolo"] = {"arquivo": _relative_path(protocol_path), "sha256": protocol_info["sha256"]}
    return {
        "schema": SCHEMA,
        "metadados_execucao": {"gerado_utc": generated_utc or datetime.now(UTC).isoformat()},
        "natureza": "experimental_analitica_somente_leitura",
        "entradas": artifacts,
        "integridade": {
            "entradas_obrigatorias_presentes_e_json_validos": hashes_ok,
            "artefatos_opcionais_ausentes": optional_missing,
            "hashes_historicos": historical_checks,
            "vinculos_de_validacao": validation_links,
        },
        "adaptadores": adapters,
        "fontes": phases,
        "comparacao": compare_phases(data, phases),
        "comprovacao_cientifica_pares": scientific_pairs,
        "decisoes_formais": decisions,
        "evidencias_contrato": evidence,
        "criterios": {
            "chave_candidata": list(IDENTITY_FIELDS),
            "chave_base_nao_identifica_variavel": True,
            "valores_meteorologicos_nao_sao_identificadores": True,
            "duplicatas_nao_sao_removidas": True,
            "timestamp_ingenuo": "só normalizado quando o próprio registro declara GMT/UTC; caso contrário permanece sem UTC",
            "hora_local_apresentada": "America/Sao_Paulo derivada do instante UTC resolvido; nunca atribuída a timestamp ingênuo",
            "identidade_ou_igualdade_estrutural_nao_demonstram_estabilidade_cientifica": True,
            "identidade_candidata_derivada_de": ["tools/pvca01_1_conciliacao_governanca.py:IDENTITY_FIELDS", "docs/governance/G7_5_G3_V6_FECHAMENTO_FINAL_ANTES_G4_20261007.txt:secoes 12 e 18"],
            "source_alias_interfase": "NAO_CONFIRMADO; Open-Meteo Single Runs API e open_meteo_single_runs permanecem literais distintos",
            "dimensoes_de_conflito": ["modelo", "coordenadas e cell_selection exatas", "variavel", "unidade literal"],
            "metadados_informativos_sem_conflito_automatico": ["valores meteorologicos", "rótulos de fase P9/P10/P11", "datas distintas de execucao quando modo A alinha validade"],
            "proveniencia_de_execucao": "SHA256 dos artefatos de staging confrontado com o sha256_origem dos resultados de validação; P9 compara staging com raw canônico.",
        },
        "pendencias": [
            "P9/P10/P11 são execuções em datas e coordenadas diferentes; identidade e conteúdo equivalente não podem ser inferidos pela comparação de horizontes.",
            "O relatório não define limiares científicos, homologação ou autorização operacional.",
        ],
        "restricoes": [
            "Nenhum dado de origem foi modificado.",
            "Nenhuma conclusão de equivalência científica ou estabilidade é emitida.",
            "Nenhuma promoção a alerta, recomendação ou decisão operacional.",
        ],
    }


def default_inputs(base: Path) -> dict[str, Path]:
    return {
        "resultado_estabilidade_v2.json": base / "resultado_estabilidade_v2.json",
        "verificacao_temporal_v1.json": base / "verificacao_temporal_v1.json",
        "conciliacao_temporal_v2.json": base / "conciliacao_temporal_v2.json",
        "conciliacao_temporal_v3.json": base / "conciliacao_temporal_v3.json",
        "conciliacao_temporal_v4.json": base / "conciliacao_temporal_v4.json",
        "conciliacao_governanca_v1.json": base / "conciliacao_governanca_v1.json",
        "conciliacao_governanca_v2.json": base / "conciliacao_governanca_v2.json",
        "conciliacao_governanca_v3.json": base / "conciliacao_governanca_v3.json",
        "conciliacao_governanca_v4.json": base / "conciliacao_governanca_v4.json",
        "conciliacao_governanca_v5.json": base / "conciliacao_governanca_v5.json",
        "conciliacao_governanca_v6.json": base / "conciliacao_governanca_v6.json",
        "conciliacao_governanca_v7.json": base / "conciliacao_governanca_v7.json",
        "staging_p9_resultado.json": base / "staging_p9_resultado.json",
        "P10_staging.json": base / "P10" / "staging_p10.json",
        "P10_staging_resultado.json": base / "P10" / "staging_p10_resultado.json",
        "P11_staging.json": base / "P11" / "staging_p11.json",
        "P11_staging_resultado.json": base / "P11" / "staging_p11_resultado.json",
    }


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def logical_report_hash(report: dict[str, Any]) -> str:
    logical = dict(report)
    logical.pop("metadados_execucao", None)
    encoded = json.dumps(_json_safe(logical), ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def serialize_report(report: dict[str, Any]) -> bytes:
    return (json.dumps(_json_safe(report), ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=BASE, help="diretório dos artefatos PVCA-01.1")
    parser.add_argument("--output", type=Path, default=None, help="relatório JSON; padrão versionado no diretório PVCA")
    parser.add_argument("--primary-manifest-output", type=Path, default=None,
                        help="generate versioned RAW/staging manifest without overwriting")
    parser.add_argument("--spatial-temporal-report-output", type=Path, default=None,
                        help="generate versioned spatial/temporal scientific contract report")
    parser.add_argument("--wp03-output-dir", type=Path, default=None,
                        help="generate and validate the versioned MP-01.24 WP-03 package")
    parser.add_argument("--wp04-output-dir", type=Path, default=None,
                        help="generate and validate the versioned MP-01.24 WP-04 temporal package")
    parser.add_argument("--wp05-output-dir", type=Path, default=None,
                        help="generate and validate the versioned MP-01.24.1 WP-05 variables package")
    parser.add_argument("--wp06-output-dir", type=Path, default=None,
                        help="generate and validate the final MP-01.24.1 WP-06 documentary reassessment")
    args = parser.parse_args()
    if args.wp06_output_dir is not None:
        target_dir = args.wp06_output_dir.resolve()
        expected = {target_dir / name for name in WP06_OUTPUTS.values()}
        existing = {path for path in expected if path.exists()}
        if existing:
            parser.error(f"WP-06 overwrite blocked: {[str(path) for path in sorted(existing)]}")
        test_results = []
        suites = (
            ("wp06_especifica", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca", "-k", "wp06"]),
            ("focada_reconciliador", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca"]),
            ("regressao_PVCA01_1", [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_pvca01_1*.py"]),
        )
        for label, command in suites:
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            output_text = completed.stdout + completed.stderr
            test_results.append({"suite": label, "command": " ".join(command),
                "resultado": "PASSOU" if completed.returncode == 0 else "FALHOU", "exit_code": completed.returncode,
                "summary": next((line.strip() for line in output_text.splitlines() if line.strip().startswith("Ran ")), "summary unavailable"),
                "output_sha256": hashlib.sha256(output_text.encode("utf-8", errors="replace")).hexdigest(),
                "failure_excerpt": output_text[-2500:] if completed.returncode else None})
        package = build_wp06_final_package(ROOT, generated_utc=datetime.now(UTC).isoformat(), test_results=test_results)
        written = write_wp06_artifacts(ROOT, target_dir, package, test_evidence=test_results)
        validation = validate_wp06_artifacts(ROOT, target_dir)
        print(json.dumps({"outputs": written["paths"], "hashes": written["hashes"], "validation": validation,
            "tests": test_results, "condition_statuses": {item["id"]: item["status"] for item in package["conditions"]},
            "impediment_statuses": {item["id"]: item["situacao_atual"] for item in package["impediments"]},
            "pair_decisions": package["governance"]["pair_decisions_preserved"],
            "global_decision": package["governance"]["global_decision_preserved"],
            "quantitative_comparison": package["governance"]["quantitative_comparison_preserved"]}, ensure_ascii=False, indent=2))
        return 0 if all(item["exit_code"] == 0 for item in test_results) else 1
    if args.wp05_output_dir is not None:
        test_results = []
        suites = (
            ("wp05_especifica", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca", "-k", "wp05"]),
            ("focada_reconciliador", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca"]),
            ("regressao_PVCA01_1", [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_pvca01_1*.py"]),
        )
        for label, command in suites:
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            output_text = completed.stdout + completed.stderr
            test_results.append({"suite": label, "command": " ".join(command),
                "resultado": "PASSOU" if completed.returncode == 0 else "FALHOU", "exit_code": completed.returncode,
                "summary": next((line.strip() for line in output_text.splitlines() if line.strip().startswith("Ran ")), "summary unavailable"),
                "output_sha256": hashlib.sha256(output_text.encode("utf-8", errors="replace")).hexdigest(),
                "failure_excerpt": output_text[-2500:] if completed.returncode else None})
        generated = datetime.now(UTC).isoformat()
        package = build_wp05_variable_package(ROOT, generated_utc=generated, test_results=test_results)
        written = write_wp05_artifacts(ROOT, args.wp05_output_dir, package, test_evidence=test_results)
        validation = validate_wp05_artifacts(ROOT, args.wp05_output_dir)
        print(json.dumps({"outputs": written["paths"], "hashes": written["hashes"], "validation": validation,
            "tests": test_results, "missing_references": package["scope"]["missing_references"],
            "variable_count": len(package["variable_dictionary"]), "frozen_decisions": package["governance"]}, ensure_ascii=False, indent=2))
        return 0 if all(item["exit_code"] == 0 for item in test_results) else 1
    if args.wp04_output_dir is not None:
        test_results = []
        suites = (
            ("wp04_especifica", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca", "-k", "wp04"]),
            ("focada_reconciliador", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca"]),
            ("regressao_PVCA01_1", [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_pvca01_1*.py"]),
        )
        for label, command in suites:
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            output_text = completed.stdout + completed.stderr
            test_results.append({"suite": label, "command": " ".join(command),
                "resultado": "PASSOU" if completed.returncode == 0 else "FALHOU",
                "exit_code": completed.returncode,
                "summary": next((line.strip() for line in output_text.splitlines()
                                 if line.strip().startswith("Ran ")), "summary unavailable"),
                "output_sha256": hashlib.sha256(output_text.encode("utf-8", errors="replace")).hexdigest(),
                "failure_excerpt": output_text[-2500:] if completed.returncode else None})
        generated = datetime.now(UTC).isoformat()
        package = build_wp04_temporal_package(ROOT, generated_utc=generated, test_results=test_results)
        written = write_wp04_artifacts(ROOT, args.wp04_output_dir, package, test_evidence=test_results)
        validation = validate_wp04_artifacts(ROOT, args.wp04_output_dir)
        print(json.dumps({"outputs": written["paths"], "hashes": written["hashes"],
            "validation": validation, "tests": test_results,
            "WP02_v3_integrity": package["integrity"]["WP02_v3"]["status"],
            "WP03_v1_integrity": package["integrity"]["WP03_v1"]["status"],
            "missing_references": package["scope"]["missing_references"],
            "pairs": {item["pair"]: item["classification"] for item in package["pairs"]}},
            ensure_ascii=False, indent=2))
        return 0 if all(item["exit_code"] == 0 for item in test_results) else 1
    if args.wp03_output_dir is not None:
        test_results = []
        for label, command in (
            ("focada", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca"]),
            ("regressao_PVCA01_1", [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_pvca01_1*.py"]),
        ):
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            output_text = completed.stdout + completed.stderr
            test_results.append({"suite": label, "command": " ".join(command),
                "resultado": "PASSOU" if completed.returncode == 0 else "FALHOU",
                "exit_code": completed.returncode,
                "summary": next((line.strip() for line in output_text.splitlines()
                                 if line.strip().startswith("Ran ")), "summary unavailable"),
                "output_sha256": hashlib.sha256(output_text.encode("utf-8", errors="replace")).hexdigest()})
        generated = datetime.now(UTC).isoformat()
        package = build_wp03_spatial_package(ROOT, generated_utc=generated, test_results=test_results)
        written = write_wp03_artifacts(ROOT, args.wp03_output_dir, package, test_evidence=test_results)
        validation = validate_wp03_artifacts(ROOT, args.wp03_output_dir)
        execution_path = Path(written["paths"]["execution"])
        evidence = json.loads(execution_path.read_text(encoding="utf-8"))
        evidence["branch_and_commit"] = {"branch": subprocess.run(
            ["git", "branch", "--show-current"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                      capture_output=True, text=True).stdout.strip()}
        evidence["validation"] = validation
        execution_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Refresh hashes after adding branch/commit and validation evidence.
        manifest_path = Path(written["paths"]["manifest"])
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest["deliverables"]:
            item["sha256"] = sha256_file(ROOT / item["path"])
            item["size_bytes"] = (ROOT / item["path"]).stat().st_size
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        validation = validate_wp03_artifacts(ROOT, args.wp03_output_dir)
        print(json.dumps({"outputs": written["paths"], "hashes": {
            key: sha256_file(Path(value)) for key, value in written["paths"].items()},
            "validation": validation, "tests": test_results,
            "WP02_v3_integrity": package["integrity"]["WP02_v3"]["status"],
            "missing_references": package["scope"]["missing_references"]}, ensure_ascii=False, indent=2))
        return 0 if all(item["exit_code"] == 0 for item in test_results) else 1
    if args.spatial_temporal_report_output is not None:
        output = args.spatial_temporal_report_output
        if output.exists():
            parser.error(f"overwrite blocked; output already exists: {output}")
        report = build_spatial_temporal_contract_report(ROOT)
        test_results = []
        for label, command in (
            ("focada", [sys.executable, "-m", "unittest", "tools.test_pvca01_1_conciliacao_governanca"]),
            ("regressao_PVCA01_1", [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_pvca01_1*.py"]),
        ):
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            output_text = completed.stdout + completed.stderr
            test_results.append({"suite": label, "comando": " ".join(command),
                "resultado": "PASSOU" if completed.returncode == 0 else "FALHOU",
                "codigo_saida": completed.returncode,
                "resumo": next((line.strip() for line in output_text.splitlines()
                                if line.strip().startswith("Ran ")), "sem resumo textual")})
        report["resultados_testes"] = test_results
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            stream.write(serialize_report(report))
        print(json.dumps({"output": str(output), "sha256": sha256_file(output),
                          "elegibilidade_global": report["elegibilidade_global"],
                          "testes": {item["suite"]: item["resultado"] for item in test_results},
                          "conclusoes": {pair["par"]: pair["elegibilidade_cientifica"]["status"]
                                         for pair in report["conclusao_por_par"]},
                          "metricas_comparativas": report["metricas_comparativas"],
                          "homologacao": report["homologacao"],
                          "autorizacao_operacional": report["autorizacao_operacional"]},
                         ensure_ascii=False, indent=2))
        return 0
    if args.primary_manifest_output is not None:
        output = args.primary_manifest_output
        if output.exists():
            parser.error(f"overwrite blocked; output already exists: {output}")
        manifest = build_primary_acquisition_manifest(ROOT)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            stream.write(serialize_report(manifest))
        print(json.dumps({"output": str(output), "sha256": sha256_file(output),
                          "correspondencias": {phase: manifest["pacotes"][phase]["status"]
                                               for phase in ("P10", "P11")},
                          "elegibilidade_cientifica": manifest["dimensoes"]["elegibilidade_cientifica"],
                          "homologacao": manifest["homologacao"],
                          "autorizacao_operacional": manifest["autorizacao_operacional"]},
                         ensure_ascii=False, indent=2))
        return 0
    output = args.output or args.base / "conciliacao_governanca_v8.json"
    checksum_path = output.with_suffix(".sha256")
    if output.exists() or (output == args.base / "conciliacao_governanca_v8.json" and checksum_path.exists()):
        parser.error(f"sobrescrita bloqueada; saída já existe: {output}")
    report = build_report(default_inputs(args.base))
    decisions = report["decisoes_formais"]
    decision_keys = {(item["modo"], tuple(item["fases"])) for item in decisions}
    if len(decisions) != 9 or len(decision_keys) != 9:
        parser.error("bloqueio: o relatÃ³rio nÃ£o contÃ©m exatamente nove decisÃµes distintas")
    output.parent.mkdir(parents=True, exist_ok=True)
    serialized = serialize_report(report)
    with output.open("xb") as stream:
        stream.write(serialized)
    if output == args.base / "conciliacao_governanca_v8.json":
        digest = sha256_file(output)
        with checksum_path.open("x", encoding="ascii", newline="\n") as stream:
            stream.write(f"{digest}  {output.name}\n")
    print(json.dumps({
        "output": str(output),
        "sha256": sha256_file(output),
        "sha256_logico": logical_report_hash(report),
        "decisoes_formais": len(decisions),
        "status_fontes": {k: v["status"] for k, v in report["fontes"].items()},
        "registros": {k: v.get("registros") for k, v in report["fontes"].items()},
        "conclusao": report["comparacao"]["conclusao"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
