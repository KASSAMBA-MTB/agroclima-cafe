import importlib.util
import json
import sys
import unittest

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location(
    "evaluator_v1",
    OUT / "avaliador_elegibilidade_v1.py"
)
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)


def collect_references(documents):
    found = {}

    def visit(obj):
        if isinstance(obj, dict):
            path = obj.get("caminho")
            digest = obj.get("sha256")

            if isinstance(path, str) and isinstance(digest, str):
                key = (path, digest.lower())
                found[key] = {
                    "arquivo": path,
                    "hash_esperado": digest.lower()
                }

            for value in obj.values():
                visit(value)

        elif isinstance(obj, list):
            for value in obj:
                visit(value)

    for document in documents.values():
        visit(document)

    results = []

    for item in found.values():
        path = ROOT / item["arquivo"]

        if not path.is_file():
            results.append({
                **item,
                "status": "AUSENTE"
            })
            continue

        actual = v1.sha256(path)

        results.append({
            **item,
            "hash_calculado": actual,
            "status": "CONFERE" if actual == item["hash_esperado"] else "DIVERGENTE"
        })

    return results


def parse_timestamp(value):
    if not value:
        return None

    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None or result.utcoffset() is None:
            return None
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def evaluate_temporal_v11(cases):
    intervals = {}
    evidence = []
    missing_timezone = []

    for name, case in cases.items():
        coverage = case.get("cobertura_temporal", {})
        start_raw = coverage.get("inicio")
        end_raw = coverage.get("fim")

        start = parse_timestamp(start_raw)
        end = parse_timestamp(end_raw)

        evidence.append({
            "caso": name,
            "inicio_original": start_raw,
            "fim_original": end_raw,
            "fuso_declarado": coverage.get("fuso"),
            "inicio_utc": start.isoformat() if start else None,
            "fim_utc": end.isoformat() if end else None
        })

        if start is None or end is None:
            missing_timezone.append(name)
            continue

        if end < start:
            return {
                "status": "INVALIDA",
                "evidencias": evidence,
                "intersecoes": [],
                "limitacao": f"Intervalo invertido em {name}."
            }

        intervals[name] = (start, end)

    if missing_timezone:
        return {
            "status": "INCONCLUSIVA",
            "evidencias": evidence,
            "intersecoes": [],
            "limitacao": (
                "Não foi possível calcular a interseção de todos os casos. "
                "Data/fuso não comprovados em: "
                + ", ".join(missing_timezone)
            )
        }

    intersections = []
    names = list(intervals)

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            start = max(intervals[a][0], intervals[b][0])
            end = min(intervals[a][1], intervals[b][1])

            intersections.append({
                "par": f"{a}/{b}",
                "inicio_intersecao_utc": start.isoformat() if start <= end else None,
                "fim_intersecao_utc": end.isoformat() if start <= end else None,
                "possui_intersecao": start <= end
            })

    return {
        "status": (
            "INTERSECAO_ENCONTRADA"
            if intersections and all(x["possui_intersecao"] for x in intersections)
            else "SEM_INTERSECAO_EM_UM_OU_MAIS_PARES"
        ),
        "evidencias": evidence,
        "intersecoes": intersections,
        "limitacao": None
    }


def evaluate_spatial_v11(documents):
    fields = {
        "crs": ("crs", "srid", "spatial_reference"),
        "resolucao": (
            "spatial_resolution", "grid_resolution",
            "resolution", "cell_size"
        ),
        "identidade_celula": (
            "cell_id", "grid_id", "cell_index",
            "grid_cell_id"
        ),
        "coordenadas": ("latitude", "longitude")
    }

    evidence = {}
    for dimension, names in fields.items():
        evidence[dimension] = []

        for doc_name, document in documents.items():
            for item in v1.find_key(document, names):
                evidence[dimension].append({
                    "documento": doc_name,
                    "campo": item["key"],
                    "caminho": item["path"],
                    "valor": item["value"]
                })

    missing = [
        dimension for dimension, items in evidence.items()
        if not items
    ]

    return {
        "status": (
            "METADADOS_PARCIAIS"
            if missing
            else "METADADOS_LOCALIZADOS_EQUIVALENCIA_NAO_COMPROVADA"
        ),
        "evidencias": evidence,
        "dimensoes_sem_evidencia": missing,
        "equivalencia_geografica": "NAO_COMPROVADA",
        "limitacao": (
            "Localizar metadados não demonstra que as células "
            "representam a mesma área geográfica."
        )
    }


def execute():
    documents = {
        name: v1.load_json(path)
        for name, path in v1.INPUTS.items()
    }

    references = collect_references(documents)
    failures = [x for x in references if x["status"] != "CONFERE"]

    cases = v1.get_cases(documents["modo_c"])

    criteria = {
        "integridade_documental": {
            "status": "APROVADA" if not failures else "REPROVADA",
            "total_referencias": len(references),
            "coincidentes": len(references) - len(failures),
            "falhas": len(failures),
            "detalhes": references
        },
        "proveniencia": v1.evaluate_provenance(cases),
        "identidade_espacial": evaluate_spatial_v11(documents),
        "compatibilidade_temporal": evaluate_temporal_v11(cases),
        "compatibilidade_variaveis": v1.evaluate_variables(cases)
    }

    original_pairs = documents["parecer"].get("decisoes_por_par", [])
    pairs = [
        {
            "par": item.get("par"),
            "decisao_original": item.get("decisao"),
            "decisao_preservada": item.get("decisao"),
            "promocao_automatica": False
        }
        for item in original_pairs
    ]

    report = {
        "etapa": "MP-01.24.1",
        "versao_avaliador": "1.1",
        "natureza": "avaliacao documental automatizada",
        "criterios": criteria,
        "decisoes_preservadas": pairs,
        "governanca": {
            "arquivos_originais_alterados": False,
            "aquisicao_executada": False,
            "homologacao_concedida": False,
            "promocao_automatica_a_APTO": False
        }
    }

    report_path = OUT / "resultado_elegibilidade_v1_1.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    lines = [
        "# MP-01.24.1 — Avaliador V1.1",
        "",
        "## Integridade documental",
        "",
        f"- Referências encontradas: {len(references)}",
        f"- Hashes coincidentes: {len(references) - len(failures)}",
        f"- Falhas: {len(failures)}",
        "",
        "## Critérios",
        "",
        "| Critério | Resultado |",
        "|---|---|"
    ]

    for name, item in criteria.items():
        lines.append(
            f"| {name} | {item.get('status', 'VERIFICAR')} |"
        )

    lines.extend([
        "",
        "## Interseções temporais",
        ""
    ])

    for item in criteria["compatibilidade_temporal"].get("intersecoes", []):
        lines.append(
            f"- {item['par']}: "
            f"{'SIM' if item['possui_intersecao'] else 'NÃO'}"
        )

    lines.extend([
        "",
        "## Decisões preservadas",
        ""
    ])

    for item in pairs:
        lines.append(
            f"- {item['par']}: {item['decisao_preservada']}"
        )

    markdown_path = OUT / "relatorio_elegibilidade_v1_1.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "etapa": "MP-01.24.1",
        "versao": "1.1",
        "arquivos": []
    }

    for path in (report_path, markdown_path):
        manifest["arquivos"].append({
            "arquivo": path.name,
            "sha256": v1.sha256(path),
            "bytes": path.stat().st_size
        })

    manifest_path = OUT / "manifesto_mp0124_1_v1_1.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("MP-01.24.1 V1.1 CONCLUIDA")
    print(f"Referencias encontradas: {len(references)}")
    print(f"Hashes coincidentes: {len(references) - len(failures)}")
    print(f"Falhas: {len(failures)}")

    for name, item in criteria.items():
        print(f"{name}: {item.get('status')}")

    print("\nArquivos gerados:")
    print(report_path)
    print(markdown_path)
    print(manifest_path)


class V11Tests(unittest.TestCase):

    def test_timezone_missing_blocks_intersection(self):
        result = evaluate_temporal_v11({
            "P9": {
                "cobertura_temporal": {
                    "inicio": "2026-10-03T00:00:00",
                    "fim": "2026-10-04T23:00:00",
                    "fuso": "SEM_OFFSET"
                }
            }
        })
        self.assertEqual(result["status"], "INCONCLUSIVA")

    def test_non_overlapping_periods_are_detected(self):
        result = evaluate_temporal_v11({
            "P10": {
                "cobertura_temporal": {
                    "inicio": "2026-04-02T00:00:00+00:00",
                    "fim": "2026-04-03T23:00:00+00:00"
                }
            },
            "P11": {
                "cobertura_temporal": {
                    "inicio": "2026-04-15T00:00:00+00:00",
                    "fim": "2026-04-16T23:00:00+00:00"
                }
            }
        })
        self.assertEqual(
            result["status"],
            "SEM_INTERSECAO_EM_UM_OU_MAIS_PARES"
        )

    def test_spatial_metadata_does_not_prove_equivalence(self):
        result = evaluate_spatial_v11({
            "teste": {
                "crs": "EPSG:4326",
                "latitude": -22.0,
                "longitude": -46.5
            }
        })
        self.assertEqual(
            result["equivalencia_geografica"],
            "NAO_COMPROVADA"
        )


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(V11Tests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        sys.exit(0 if result.wasSuccessful() else 1)
    execute()
