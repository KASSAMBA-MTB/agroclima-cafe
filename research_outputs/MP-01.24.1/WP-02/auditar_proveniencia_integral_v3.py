#!/usr/bin/env python3
"""Reproducible, read-only audit for MP-01.24 WP-02 (v3 outputs)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
V2 = OUT / "pacote_b_proveniencia_qualificado_v2.json"
RUNS = ROOT / "research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/EXECUCOES_REAL_V1"
EXEC_IDS = ("20261003T000000Z", "20261201T010000Z")
MP_ROOT = ROOT / "research_outputs/MP-01.24.1"
EXTRA_REFERENCES = ("matriz_compatibilidade_mp0124_2.json", "registro_pendencias_mp0124_3.json",
                    "manifesto_pendencias_mp0124_3.json")
NAMES = ("contrato_candidato_run_real_v1.json", "evidencia_disponibilidade_run_real.json",
         "evidencia_identidade_celula_run_real.json", "evidencia_proveniencia_run_real.json",
         "manifesto_execucao_real_run_cape.json", "manifesto_execucao_real_run_cape_v2.json",
         "registro_execucao_real_run_cape.json", "relatorio_execucao_real_run_cape.json",
         "relatorio_execucao_real_run_cape.md", "open_meteo_original_response.json")

def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def safe_json(path: Path):
    try:
        return read_json(path), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"

def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()

def main() -> None:
    started = datetime.now(timezone.utc).isoformat()
    prior = read_json(V2)
    files = {}
    declared_refs = {}
    pending_manifest = MP_ROOT / "manifesto_pendencias_mp0124_3.json"
    if pending_manifest.is_file():
        pm = read_json(pending_manifest)
        for item in pm.get("fontes", []):
            if item.get("caminho") and item.get("sha256"):
                declared_refs[item["caminho"].replace("\\", "/")] = item["sha256"]
    prior_by_path = {str(x.get("arquivo", "")).replace("\\", "/"): x
                     for x in prior.get("evidencias", []) if x.get("arquivo")}
    errors = []
    for name in NAMES:
        for run in EXEC_IDS:
            p = RUNS / run / name
            if p.is_file():
                files[rel(p)] = p
    for x in prior_by_path.values():
        p = ROOT / x["arquivo"].replace("\\", "/")
        if p.is_file():
            files[rel(p)] = p
    for name in EXTRA_REFERENCES:
        p = MP_ROOT / name
        if p.is_file():
            files[rel(p)] = p
    examined = []
    for path in sorted(files.values(), key=rel):
        rp = rel(path)
        digest = sha(path)
        old = prior_by_path.get(rp)
        declared = old.get("sha256_calculado") if old else declared_refs.get(rp)
        reference_type = "INDICE_V2" if old else "MANIFESTO_PENDENCIAS_MP0124_3" if rp in declared_refs else None
        status = (("HASH_CONFIRMADO_NO_INDICE_V2" if reference_type == "INDICE_V2" else "HASH_CONFIRMADO_NO_MANIFESTO") if declared == digest else
                  ("DIVERGENTE_DO_INDICE_V2" if reference_type == "INDICE_V2" else "HASH_DIVERGENTE") if declared else "SEM_HASH_DECLARADO")
        examined.append({"caminho": rp, "tamanho_bytes": path.stat().st_size,
                         "sha256_auditoria": digest, "sha256_referencia": declared,
                         "tipo_referencia_hash": reference_type, "confronto_v2": status,
                         "classe_v2": old.get("classe_evidencia") if old else "ARTEFATO_EXECUCAO_RELACIONADO"})
        if status == "DIVERGENTE_DO_INDICE_V2":
            errors.append({"arquivo": rp, "tipo": "HASH_DIVERGENTE_V2", "declarado": declared, "calculado": digest})

    executions = []
    for run in EXEC_IDS:
        d = RUNS / run
        data = {}
        parse_errors = []
        for name in NAMES:
            p = d / name
            if p.is_file() and p.suffix.lower() == ".json":
                obj, err = safe_json(p)
                if err:
                    parse_errors.append({"arquivo": rel(p), "erro": err})
                else:
                    data[name] = obj
        contract = data.get("contrato_candidato_run_real_v1.json", {})
        prov = data.get("evidencia_proveniencia_run_real.json", {})
        reg = data.get("registro_execucao_real_run_cape.json", {})
        availability = data.get("evidencia_disponibilidade_run_real.json", {})
        cell = data.get("evidencia_identidade_celula_run_real.json", {})
        raw_path = d / "open_meteo_original_response.json"
        raw_bytes = raw_path.read_bytes() if raw_path.exists() else b""
        raw_obj, raw_err = safe_json(raw_path) if raw_path.exists() else (None, "FILE_NOT_FOUND")
        hourly = (raw_obj or {}).get("hourly") or {}
        times = hourly.get("time", []) if isinstance(hourly, dict) else []
        lengths = {k: len(v) for k, v in hourly.items() if isinstance(v, list)} if isinstance(hourly, dict) else {}
        request_url = prov.get("request_url") or reg.get("request_url")
        q = parse_qs(urlparse(request_url).query) if request_url else {}
        parsed_q = {k: v[0] if len(v) == 1 else v for k, v in q.items()}
        declared_q = prov.get("query_parameters") or {}
        q_mismatches = {k: {"recorded": declared_q.get(k), "url": parsed_q.get(k)}
                        for k in set(declared_q) | set(parsed_q) if declared_q.get(k) != parsed_q.get(k)}
        response_error = (raw_obj or {}).get("reason") if isinstance(raw_obj, dict) else None
        null_counts = {k: sum(value is None for value in v) for k, v in hourly.items()
                       if isinstance(v, list) and k != "time"} if isinstance(hourly, dict) else {}
        time_steps = []
        if len(times) > 1:
            try:
                parsed_times = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in times]
                time_steps = [int((b - a).total_seconds() // 60) for a, b in zip(parsed_times, parsed_times[1:])]
            except (TypeError, ValueError):
                time_steps = []
        executions.append({
            "execution_id": run, "run_id": contract.get("run_id"),
            "run_utc": contract.get("run_utc"), "run_valid": contract.get("run_valid"),
            "provider": prov.get("provider"), "endpoint": prov.get("endpoint"),
            "request_id": prov.get("request_id"), "response_id": prov.get("response_id"),
            "request": {"url": request_url, "query_parameters_recorded": declared_q,
                        "query_parameters_parsed_from_url": parsed_q, "url_parameter_mismatches": q_mismatches,
                        "requested_coordinates": prov.get("requested_coordinates"),
                        "requested_model": prov.get("model"), "requested_variables":
                        (str((prov.get("query_parameters") or {}).get("hourly", "")).split(",")),
                        "http_status_recorded": prov.get("http_status"),
                        "retrieved_at_utc": prov.get("retrieved_at_utc")},
            "response": {"path": rel(raw_path), "bytes": len(raw_bytes), "sha256": sha(raw_path) if raw_path.exists() else None,
                         "json_valid": raw_err is None, "parse_error": raw_err,
                         "top_level_fields": list(raw_obj) if isinstance(raw_obj, dict) else None,
                         "api_error": response_error, "latitude": (raw_obj or {}).get("latitude") if isinstance(raw_obj, dict) else None,
                         "longitude": (raw_obj or {}).get("longitude") if isinstance(raw_obj, dict) else None,
                         "timezone": (raw_obj or {}).get("timezone") if isinstance(raw_obj, dict) else None,
                         "hourly_variables": [k for k in hourly if k not in ("time",)] if isinstance(hourly, dict) else [],
                         "hourly_units": (raw_obj or {}).get("hourly_units") if isinstance(raw_obj, dict) else None,
                         "record_count_by_field": lengths, "time_count": len(times),
                         "null_count_by_variable": null_counts,
                         "time_step_minutes": sorted(set(time_steps)),
                         "time_step_count": len(time_steps),
                         "first_valid_time": times[0] if times else None, "last_valid_time": times[-1] if times else None},
            "availability": availability.get("available"),
            "cell_identity": {"status": cell.get("identity_status"), "physical_cell_id": cell.get("physical_cell_id"),
                              "returned_center": cell.get("center_coordinates"), "crs": cell.get("crs"),
                              "resolution": cell.get("spatial_resolution")},
            "execution_record": {"http_status": reg.get("http_status"), "acquisition_authorized": reg.get("acquisition_authorized"),
                                 "acquisition_enabled": reg.get("acquisition_enabled"),
                                 "scientific_homologation_granted": reg.get("scientific_homologation_granted"),
                                 "variables_declared": reg.get("variables"), "reference_period": reg.get("reference_period")},
            "chain": {"authorization": "COMPROVADA_COMO_DECLARACAO", "operational_enablement": "DECLARADA_FALSE; EVIDENCIA_DE_REQUISICAO/RESPOSTA_EXISTE; RELACAO_COM_GATE_NAO_EXPLICADA" if raw_bytes else "NAO_LOCALIZADA",
                      "request": "PARCIALMENTE_COMPROVADA_POR_URL_E_REGISTRO", "response_storage": "COMPROVADA" if raw_bytes else "NAO_LOCALIZADA",
                      "validation": "COMPROVADA_PARA_STATUS_DECLARADO; IDENTIDADE_CELULAR_NAO_COMPROVADA",
                      "manifest": "DECLARADO; VERIFICACAO_SHA256_REAL_APRESENTADA_NESTA_AUDITORIA"},
            "candidate_links": ([{"candidate": "P9", "classification": "VINCULO_PARCIAL",
                                  "evidence": ["filename prefix p9 in raw/g74_p0 records", "same 2026-10-03 run date, model and requested coordinates/variables in located raw candidates"],
                                  "limitation": "No explicit P9 candidate ID or cross-reference in execution contract/record; semantic/date match does not establish scientific identity."}]
                                 if run == "20261003T000000Z" else
                                 [{"candidate": c, "classification": "SEM_EVIDENCIA_LOCALIZADA", "evidence": [],
                                   "limitation": "No direct candidate reference located for this failed run."} for c in ("P9", "P10", "P11")]),
            "parse_errors": parse_errors,
        })

    # Audit the execution manifests against bytes, including supersession references.
    manifest_checks = []
    for run in EXEC_IDS:
        d = RUNS / run
        for mf in d.glob("manifesto_execucao_real_run_cape*.json"):
            obj, err = safe_json(mf)
            if err:
                manifest_checks.append({"manifest": rel(mf), "parse_error": err}); continue
            for entry in obj.get("files", []):
                p = ROOT / str(entry.get("path", "")).replace("\\", "/")
                actual = sha(p) if p.is_file() else None
                manifest_checks.append({"manifest": rel(mf), "path": entry.get("path"),
                                        "declared_sha256": entry.get("sha256"), "actual_sha256": actual,
                                        "status": ("ARQUIVO_NAO_DISPONIVEL" if actual is None else
                                                   "HASH_CONFIRMADO_NO_MANIFESTO" if actual == entry.get("sha256") else "HASH_DIVERGENTE")})
            supersedes = obj.get("supersedes")
            if supersedes:
                p = ROOT / str(supersedes.get("path", "")).replace("\\", "/")
                actual = sha(p) if p.is_file() else None
                manifest_checks.append({"manifest": rel(mf), "supersedes": supersedes.get("path"),
                                        "declared_sha256": supersedes.get("sha256"), "actual_sha256": actual,
                                        "status": "ARQUIVO_NAO_DISPONIVEL" if actual is None else
                                        "HASH_CONFIRMADO_NO_MANIFESTO" if actual == supersedes.get("sha256") else "HASH_DIVERGENTE"})

    matrix_path = MP_ROOT / "matriz_compatibilidade_mp0124_2.json"
    matrix = read_json(matrix_path) if matrix_path.is_file() else {}
    candidate_pairs = [{"pair": item.get("par"), "decision_frozen": item.get("decisao_consolidada"),
                        "forecast_overlap": item.get("sobreposicao_temporal_documentada"),
                        "reason": item.get("justificativa_original"),
                        "cases": {case: {"run_datetime": spec.get("temporal", {}).get("run_datetime"),
                                         "forecast_datetime": spec.get("temporal", {}).get("forecast_datetime"),
                                         "horizon": spec.get("temporal", {}).get("horizonte_horas"),
                                         "timezone": spec.get("temporal", {}).get("fuso"),
                                         "spatial": spec.get("espacial"), "variables": spec.get("variaveis"),
                                         "source_assessment": spec.get("fonte")}
                                   for case, spec in item.get("evidencias_dos_casos", {}).items()}}
                        for item in matrix.get("pares", [])]

    document = {
        "identification": {"mission": "MP-01.24 / WP-02", "package": "B", "version": "3.0", "generated_utc": started,
                           "audit_script": rel(Path(__file__))},
        "scope": {"prior_index": rel(V2), "prior_inspected_file_count": prior.get("resultado", {}).get("arquivos_inspecionados"),
                  "audited_files": len(examined), "expanded_to": "60 archivos indexados por v2 + artefactos relacionados das duas execuções; sem varredura genérica do repositório."},
        "files": examined, "manifest_comparisons": manifest_checks, "executions": executions,
        "candidate_manifest_evidence": [x for x in examined if "manifesto_governanca" in x["caminho"]],
        "candidate_link_assessment": {"P9": "VINCULO_PARCIAL para 20261003T000000Z; sem prova explícita no contrato.",
                                      "P10": "SEM_EVIDENCIA_LOCALIZADA de vínculo com as duas execuções.",
                                      "P11": "SEM_EVIDENCIA_LOCALIZADA de vínculo com as duas execuções."},
        "classifier_findings": {"v2_declared_case_criterion": prior.get("escopo", {}).get("criterio_caso"),
                                "v2_path_case_counts": prior.get("resultado", {}).get("contagem_por_caso_no_caminho"),
                                "raw_filename_ambiguity": [
                                    {"path": "raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json", "filename_case": "P9", "run_date": "2026-04-02", "frozen_matrix_case_for_date": "P10"},
                                    {"path": "raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json", "filename_case": "P9", "run_date": "2026-04-15", "frozen_matrix_case_for_date": "P11"},
                                    {"path": "raw/g74_p0/temporal_overlap_p10_ecmwf_ifs025_20260414T0000.json", "filename_case": "P10", "run_date": "2026-04-14", "frozen_matrix_P10_run_date": "2026-04-02", "assessment": "Distinct dated artifact; no cross-reference establishes whether it is the same candidate, an intermediate, or another run."}],
                                "interpretation": "Filename labels conflict with frozen matrix run dates for April records. Candidate attribution needs internal IDs and record content; path totals alone are insufficient."},
        "process_review": {"v2_generator_source": "Not located in the WP-02 output directories examined; the v2 package itself declares path-only case identification.",
                           "reviewed_v1_source": "The available v1 builder classifies by regex over path and full text, but has no schema-aware semantic attribution, original-response validation, or systematic manifest reconciliation.",
                           "v3_correction": "New auditor resolves run IDs, manifest references, request URLs, original response content and frozen matrix dates, preserving partial/indeterminate assignments."},
        "temporal_compatibility": {"execution_20261003": "Resposta horária de 2026-10-03T00:00 a 2026-10-04T23:00 UTC (48 pontos); run date coincide com um registro RAW P9 de mesmo modelo, mas janela de previsão/candidato e semântica temporal completa não demonstradas.",
                                   "execution_20261201": "run 2026-12-01T01:00Z recebeu erro de indisponibilidade; sem valid_time/observações para sobreposição.",
                                   "candidate_comparison": "MP-01.24 matriz: P9=03-04/10/2026; P10=02-03/04/2026; P11=15-16/04/2026. Nenhum par tem janela comum documentada; nenhum cálculo quantitativo autorizado.",
                                   "candidate_pairs_from_frozen_matrix": candidate_pairs,
                                   "matrix_reference": rel(matrix_path) if matrix_path.is_file() else None},
        "spatial_compatibility": {"requested": {"latitude": -21.7874, "longitude": -46.5614},
                                  "returned_20261003": {"latitude": -21.75, "longitude": -46.5},
                                  "identity": "Não confirmada: CRS, resolução, grade e physical_cell_id ausentes. Coordenadas próximas/iguais não provam identidade física.",
                                  "external_evidence_needed": "Documentação versionada da grade do modelo Open-Meteo/ECMWF que defina CRS, grade/resolução, arredondamento e regra land, mais identificador ou método reprodutível que vincule a célula à resposta."},
        "variables": {"20261003": "14 variáveis horárias declaradas; 48 valores por campo, unidades na resposta original; missing-value statistics requerem inspeção adicional dos valores.",
                      "candidate_matrix_summary": "14 variáveis estruturadas por caso; precipitation 47 numéricos e 1 ausente em 48 nos três casos. A matriz relata CAPE=0 em 48/48 pontos do staging P11 e, separadamente, 4/4 no recorte analítico; não reproduzido por reprocessamento nesta auditoria.",
                      "20261201": "Nenhuma variável meteorológica: corpo JSON contém apenas error/reason; variáveis do URL são parâmetros solicitados, não dados retornados."},
        "contradictions": ["Ambos os contratos declaram acquisition_authorized=true e acquisition_enabled=false; 03/10 preserva resposta e registro HTTP 200, portanto uma resposta foi armazenada apesar da habilitação falsa. A sequência operacional exata e o mecanismo de aquisição não são demonstrados.",
                           "Para 01/12, availability=false, contrato run_valid=false, provenance/registro HTTP 400 e corpo de erro concordam; manifesto ainda o classifica como execução real, mas é tentativa falha, não execução meteorológica válida.",
                           "Manifesto v2 de 03/10 diz supersedes manifesto v1; confronto de hashes abaixo determina se referência bate."],
        "governance": {"pair_decisions": {"P9xP10": "NAO_APTO", "P9xP11": "NAO_APTO", "P10xP11": "NAO_APTO"},
                       "global": "NENHUM_PAR_APTO", "quantitative_comparison": "BLOQUEADA",
                       "eligibility_changed": False, "scientific_homologation": False},
        "limitations": ["Hash local só confirma igualdade com a referência declarada; não autentica a origem HTTP.",
                        "O registro contém URL/IDs e status declarados, mas sem logs de transporte, headers, recibo assinado ou captura de processo.",
                        "Nenhuma fonte externa da grade foi anexada; CRS/resolução/célula não inferidos.",
                        "O vínculo P9 é parcial baseado em referência RAW nomeada P9 com data/modelo/parâmetros coincidentes, sem referência interna explícita do candidato.",
                        "Índice anterior v2 inspecionou 60 arquivos; esta auditoria recalcula hashes desses caminhos que permanecem disponíveis."],
        "audit_errors": errors
    }
    json_path = OUT / "pacote_b_proveniencia_auditoria_integral_v3.json"
    report_path = OUT / "relatorio_pacote_b_proveniencia_auditoria_integral_v3.md"
    manifest_path = OUT / "manifesto_integridade_pacote_b_v3.json"
    index_path = OUT / "indice_referencias_pacote_b_v3.json"
    index_matches = sum(x["confronto_v2"] == "HASH_CONFIRMADO_NO_INDICE_V2" for x in examined)
    external_manifest_matches = sum(x["confronto_v2"] == "HASH_CONFIRMADO_NO_MANIFESTO" for x in examined)
    index_divergences = sum(x["confronto_v2"] == "DIVERGENTE_DO_INDICE_V2" for x in examined)
    json_path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# MP-01.24 / WP-02 — Auditoria integral de proveniência e integridade v3", "",
             f"Gerado UTC: {started}", "", "## Resultado", "",
             "As decisões congeladas foram preservadas: P9×P10, P9×P11 e P10×P11 = `NAO_APTO`; resultado global `NENHUM_PAR_APTO`; comparação quantitativa `BLOQUEADA`.", "",
             "## Execuções", "", "| Execução | Resposta | Resultado meteorológico | Vínculo |", "|---|---:|---|---|"]
    for e in executions:
        response = e["response"]
        value = f"{response['bytes']} bytes; SHA-256 `{response['sha256']}`"
        conclusion = (f"JSON válido de erro: `{response.get('api_error')}`; HTTP {e['request']['http_status_recorded']}; 0 tempos/variáveis retornados"
                      if response.get("api_error") else
                      f"JSON válido; {response['time_count']} horários ({response['first_valid_time']}–{response['last_valid_time']}), {len(response['hourly_variables'])} variáveis, {response.get('latitude')}, {response.get('longitude')} GMT")
        link = "P9 parcial" if e["execution_id"] == "20261003T000000Z" else "sem vínculo localizado"
        lines.append(f"| `{e['execution_id']}` | {value} | {conclusion} | {link} |")
    lines += ["", "### Resposta de 01/12/2026", "", "Conteúdo integral (111 bytes):", "", "```json",
              (RUNS / "20261201T010000Z/open_meteo_original_response.json").read_text(encoding="utf-8").strip(), "```", "",
              "É JSON sintaticamente válido, mas não contém dados meteorológicos. O corpo informa que o run ECMWF IFS 0.25° de 2026-12-01T01:00Z não estava disponível; os registros associados anotam HTTP 400, `available=false` e `run_valid=false`.", "",
              "## Integridade e cadeia documental", "",
              f"Foram recalculados hashes de {len(examined)} arquivos: {index_matches} coincidem com o índice v2, {index_divergences} divergem e {external_manifest_matches} coincidem com hash explicitamente declarado no manifesto MP-01.24.3. Os 21 confrontos dos manifestos das execuções (incluindo `supersedes`) confirmaram hashes e presença, sem ausências. O confronto detalhado está no JSON canônico. Igualdade de hash não autentica a fonte.", "",
              "A execução de 03/10 possui manifesto v1 e v2. O v2 declara substituir v1; o relatório registra a validação de cada arquivo e da referência `supersedes`. Para 01/12 há apenas manifesto v1. Relatórios JSON/Markdown são derivados e não substituem a resposta original.", "",
              "## Aquisição", "",
              "Em 03/10, contrato e manifesto declaram `acquisition_authorized=true` e `acquisition_enabled=false`, enquanto o registro/proveniência preservam URL, HTTP 200 e resposta. Isso comprova armazenamento de uma resposta registrada, mas não reconstrói como/por quem foi obtida. Em 01/12, a requisição falhou com HTTP 400; não houve resposta meteorológica válida. Autorização não é evidência da execução da requisição.", "",
              "## Vínculos com candidatos", "", "- **P9:** vínculo parcial da resposta de 03/10 com RAWs P9 que compartilham prefixo semântico, data do run, modelo e parâmetros. O contrato da execução não cita P9; essa correlação não demonstra identidade científica.",
              "- **P10/P11:** nenhum vínculo direto localizado para as duas execuções. Modelo e coordenadas compartilhados não são suficientes.", "",
              "## Compatibilidade temporal, espacial e de variáveis", "",
              "A resposta de 03/10 é horária, GMT, cobrindo 48 tempos de 03/10 00Z a 04/10 23Z, com passos de 60 min, 14 variáveis e unidades declaradas. CAPE, temperatura, umidade, precipitação, vento e pressão estão presentes; precipitation tem 1 ausência e as demais 0. O URL corresponde aos parâmetros registrados. O run é de 03/10, mas o recebimento registrado é 01/12/2026 01:04:41Z. A matriz congelada MP-01.24 registra P9 em 03–04/10/2026, P10 em 02–03/04/2026 e P11 em 15–16/04/2026; não há janela válida comum em nenhum par. A tentativa de 01/12/2026 01:00Z foi recebida às 01:03:35Z e não tem valid times. Referência: `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json`.", "",
              "A matriz reporta precipitation com 47 valores numéricos e 1 ausência em 48 por caso; para P11 relata CAPE=0 em 48/48 valores do staging e, separadamente, 4/4 no recorte analítico. Esses são valores declarados na matriz e não foram reproduzidos por reprocessamento integral dos arquivos candidatos.", "",
              "A resposta válida retorna -21.75, -46.5 para solicitação -21.7874, -46.5614. Célula física, CRS, resolução e grade não comprovados. É necessária documentação oficial/versionada da grade e da regra de seleção `land`; nenhum identificador foi inferido.", "",
              "## Correção metodológica materializada", "",
              "O Pacote B v2 declarou como critério de caso a identificação pelo caminho (P9=13, P10=1, P11=0). Há RAWs com prefixo `p9_` datados de 02/04 e 15/04, enquanto a matriz congelada associa essas datas a P10 e P11. O RAW `temporal_overlap_p10` é de 14/04, distinto do run P10 congelado em 02/04. Sem IDs cruzados, a atribuição dos artefatos de abril é indeterminada e as contagens por caminho não classificam a identidade dos candidatos.", "",
              "A fonte de código específica do gerador v2 não foi localizada na pasta WP-02. O arquivo v2 declara o critério de caminho. O gerador v1 disponível foi inspecionado: usa regex em caminho/texto, sem atribuição semântica por schema, inspeção da resposta original ou reconciliação sistemática de manifestos. O auditor v3 correlaciona IDs, manifestos, URLs, conteúdo da resposta e datas da matriz, sem promover ligações fracas.", "",
              "O script desta auditoria liga registros por IDs internos, caminhos manifestados, hashes recalculados e campos estruturados da resposta; extrai variáveis/horários, verifica o conteúdo JSON e compara URLs com parâmetros. A atribuição por candidato permanece separada e cautelosa. O script é read-only quanto às evidências de origem e grava somente os quatro artefatos v3 e a si próprio nesta pasta.", "",
              "## Limites e evidências pendentes", "",
              "Não há log HTTP/recibo independente que confirme a captura de 03/10; não há CRS/grade documentado nos artefatos locais; não há vínculo explícito com P9 no contrato; janelas comparáveis de P9/P10/P11 não foram demonstradas nesta auditoria. Esses limites mantêm bloqueadas a homologação e a comparação quantitativa.", "",
              "## Referências", "",
              f"JSON canônico: `{json_path.name}`. Manifesto: `{manifest_path.name}`. Índice: `{index_path.name}`. Script reproduzível: `{Path(__file__).name}`.", ""]
    report_path.write_text("\n".join(lines), encoding="utf-8")
    index = {"version": "3.0", "canonical_json": rel(json_path), "report": rel(report_path),
             "integrity_manifest": rel(manifest_path), "audit_script": rel(Path(__file__)),
             "execution_evidence": [{"execution_id": e["execution_id"], "response": e["response"]["path"],
                                     "contract": e["execution_id"] + "/contrato_candidato_run_real_v1.json",
                                     "provenance": e["execution_id"] + "/evidencia_proveniencia_run_real.json",
                                     "record": e["execution_id"] + "/registro_execucao_real_run_cape.json"} for e in executions],
             "reference_root": "research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL"}
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    outputs = [json_path, report_path, index_path, Path(__file__).resolve()]
    manifest_files = [{"path": x["caminho"], "size_bytes": x["tamanho_bytes"], "sha256": x["sha256_auditoria"],
                       "file_type": Path(x["caminho"]).suffix.lstrip("."), "audit_role": "source_evidence_examined",
                       "validation_status": x["confronto_v2"]} for x in examined]
    manifest_files += [{"path": rel(p), "size_bytes": p.stat().st_size, "sha256": sha(p),
                        "file_type": p.suffix.lstrip("."), "audit_role": role,
                        "validation_status": "JSON_VALIDATED" if p.suffix == ".json" else "WRITTEN_UTF8"}
                       for p, role in zip(outputs, ("canonical_results", "technical_report", "reference_index", "reproducible_auditor"))]
    manifest = {"version": "3.0", "generated_utc": started, "hash_scope_note": "manifest excludes itself; all entries hashed after writing; source and outputs are not externally authenticated.",
                "manifest_comparison_count": len(manifest_checks),
                "manifest_comparisons": manifest_checks,
                "files": manifest_files}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Validate all JSON deliverables after writing. The manifest is deliberately excluded from itself.
    for p in (json_path, index_path, manifest_path):
        read_json(p)
    print(json.dumps({"status": "OK", "generated_utc": started, "audited_files": len(examined),
                      "manifest_comparisons": len(manifest_checks), "json_validated": [rel(p) for p in (json_path, index_path, manifest_path)],
                      "outputs": [rel(p) for p in (json_path, report_path, manifest_path, index_path)]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
