import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]

SOURCES = {
    "parecer": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PARECER_ELEGIBILIDADE_P9_P10_P11_V2.json",
    "congelamento": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/MARCO_CONGELAMENTO_PARECER_V2.json",
    "elegibilidade_v1_1": BASE / "resultado_elegibilidade_v1_1.json",
}

OUTPUT_JSON = BASE / "matriz_compatibilidade_mp0124_2.json"
OUTPUT_MD = BASE / "relatorio_matriz_compatibilidade_mp0124_2.md"
OUTPUT_MANIFEST = BASE / "manifesto_matriz_compatibilidade_mp0124_2.json"

EXPECTED_PAIRS = {"P9/P10", "P9/P11", "P10/P11"}


def load_json(path):
    with path.open("r", encoding="utf-8-sig") as stream:
        return json.load(stream)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def index_pairs(records, origin):
    if not isinstance(records, list) or not records:
        raise ValueError(f"{origin}: lista de decisões ausente ou vazia")

    indexed = {}
    for item in records:
        if not isinstance(item, dict):
            raise ValueError(f"{origin}: registro de par não é objeto")

        pair = item.get("par")
        decision = item.get("decisao")

        if not pair or not decision:
            raise ValueError(f"{origin}: registro sem par ou decisão")

        if pair in indexed:
            raise ValueError(f"{origin}: par duplicado: {pair}")

        indexed[pair] = item

    return indexed


def main():
    for output in (OUTPUT_JSON, OUTPUT_MD, OUTPUT_MANIFEST):
        if output.exists():
            raise FileExistsError(
                f"Saída já existe; preservada para evitar sobrescrita: {output}"
            )

    documents = {}
    for name, path in SOURCES.items():
        if not path.is_file():
            raise FileNotFoundError(f"Fonte obrigatória ausente: {path}")
        documents[name] = load_json(path)

    parecer = documents["parecer"]
    congelamento = documents["congelamento"]
    elegibilidade = documents["elegibilidade_v1_1"]

    parecer_pairs = index_pairs(
        parecer.get("avaliacao_por_par"),
        "parecer.avaliacao_por_par",
    )
    frozen_pairs = index_pairs(
        congelamento.get("decisoes_por_par"),
        "congelamento.decisoes_por_par",
    )

    if set(parecer_pairs) != EXPECTED_PAIRS:
        raise ValueError(
            f"Conjunto de pares do parecer divergente: {sorted(parecer_pairs)}"
        )

    if set(frozen_pairs) != EXPECTED_PAIRS:
        raise ValueError(
            f"Conjunto de pares do congelamento divergente: {sorted(frozen_pairs)}"
        )

    if set(parecer_pairs) != set(frozen_pairs):
        raise ValueError("Parecer e congelamento apresentam pares divergentes")

    for pair in sorted(EXPECTED_PAIRS):
        decision_a = parecer_pairs[pair]["decisao"]
        decision_b = frozen_pairs[pair]["decisao"]
        if decision_a != decision_b:
            raise ValueError(
                f"Decisão divergente para {pair}: parecer={decision_a}; "
                f"congelamento={decision_b}"
            )

    case_evidence = parecer.get("evidencias_por_caso")
    if not isinstance(case_evidence, dict):
        raise ValueError("Parecer sem objeto evidencias_por_caso")

    required_cases = {"P9", "P10", "P11"}
    if not required_cases.issubset(case_evidence):
        raise ValueError("Evidências por caso incompletas no parecer")

    criteria = elegibilidade.get("criterios")
    if not isinstance(criteria, dict):
        raise ValueError("Resultado V1.1 sem objeto criterios")

    matrix_pairs = []

    for pair in sorted(EXPECTED_PAIRS):
        original = parecer_pairs[pair]
        frozen = frozen_pairs[pair]
        cases = pair.split("/")

        matrix_pairs.append({
            "par": pair,
            "decisao_parecer": original["decisao"],
            "decisao_congelamento": frozen["decisao"],
            "decisao_consolidada": original["decisao"],
            "escopo_decisao": original.get("escopo_decisao"),
            "justificativa_original": original.get("justificativa"),
            "sobreposicao_temporal_documentada": original.get(
                "sobreposicao_temporal"
            ),
            "sobreposicao_espacial_documentada": original.get(
                "sobreposicao_espacial"
            ),
            "metricas_calculadas": original.get("metricas_calculadas"),
            "casos_componentes": cases,
            "evidencias_dos_casos": {
                case: case_evidence[case] for case in cases
            },
            "avaliacao_individual_dos_impedimentos": (
                "NAO_INFERIDA_ALEM_DAS_EVIDENCIAS_DO_PARECER"
            ),
        })

    source_manifest = []
    for name, path in SOURCES.items():
        source_manifest.append({
            "identificador": name,
            "caminho": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path),
        })

    result = {
        "etapa": "MP-01.24.2",
        "produto": "Matriz de Compatibilidade Pareada",
        "versao": "consolidada",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "natureza": "Consolidação documental das decisões congeladas",
        "quantidade_pares": len(matrix_pairs),
        "decisao_global": "NENHUM_PAR_APTO",
        "comparacao_quantitativa_autorizada": False,
        "pares": matrix_pairs,
        "criterios_globais_elegibilidade_v1_1": criteria,
        "fontes_e_hashes": source_manifest,
        "governanca": {
            "parecer_original": "FONTE_DAS_DECISOES_PAREADAS",
            "marco_congelamento": "REFERENCIA_DE_GOVERNANCA",
            "resultado_v1_1": "EVIDENCIA_COMPLEMENTAR_DE_ELEGIBILIDADE",
            "decisoes_preservadas_sem_reclassificacao": True,
            "evidencias_globais_nao_projetadas_como_individuais": True,
            "nenhuma_metricas_calculada_ou_recalculada": True,
            "nenhuma_autorizacao_de_comparacao_concedida": True,
        },
    }

    lines = [
        "# MP-01.24.2 — Matriz de Compatibilidade Pareada",
        "",
        f"- Gerado em UTC: {result['gerado_em_utc']}",
        f"- Pares consolidados: {len(matrix_pairs)}",
        "- Decisão global: NENHUM_PAR_APTO",
        "- Comparação quantitativa autorizada: NÃO",
        "",
        "## Decisões preservadas",
        "",
    ]

    for item in matrix_pairs:
        lines.extend([
            f"### {item['par']}",
            "",
            f"- Decisão: **{item['decisao_consolidada']}**",
            f"- Escopo: {item['escopo_decisao']}",
            f"- Justificativa: {item['justificativa_original']}",
            f"- Sobreposição temporal: {item['sobreposicao_temporal_documentada']}",
            f"- Sobreposição espacial: {item['sobreposicao_espacial_documentada']}",
            f"- Métricas calculadas na origem: {item['metricas_calculadas']}",
            "- Evidências associadas: "
              + ", ".join(item["casos_componentes"]),
            "- Avaliação individual de impedimentos: "
              "não inferida além das evidências documentadas.",
            "",
        ])

    lines.extend([
        "## Governança e limites",
        "",
        "- As decisões do parecer original foram preservadas.",
        "- O marco de congelamento foi utilizado para conferência.",
        "- Os critérios V1.1 foram incorporados como avaliação global.",
        "- Evidências de cada caso não foram convertidas automaticamente "
          "em comprovação individual de impedimentos pareados.",
        "- Nenhuma métrica foi calculada ou recalculada.",
        "- Nenhum par foi promovido a APTO.",
        "",
        "## Fontes e hashes SHA-256",
        "",
    ])

    for source in source_manifest:
        lines.append(f"- `{source['caminho']}` — `{source['sha256']}`")

    lines.extend(["", ""])

    # Gravação somente após todas as validações contratuais.
    OUTPUT_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")

    manifest = {
        "etapa": "MP-01.24.2",
        "status": "CONSOLIDACAO_DOCUMENTAL_CONCLUIDA",
        "gerado_em_utc": result["gerado_em_utc"],
        "fontes": source_manifest,
        "saidas": [
            {
                "arquivo": OUTPUT_JSON.name,
                "sha256": sha256(OUTPUT_JSON),
            },
            {
                "arquivo": OUTPUT_MD.name,
                "sha256": sha256(OUTPUT_MD),
            },
        ],
        "quantidade_pares": len(matrix_pairs),
        "pares": sorted(EXPECTED_PAIRS),
        "decisao_global": "NENHUM_PAR_APTO",
        "comparacao_quantitativa_autorizada": False,
    }

    OUTPUT_MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n=== MP-01.24.2 — RESULTADO ===")
    print(f"Pares consolidados: {len(matrix_pairs)}")
    for item in matrix_pairs:
        print(f"  {item['par']}: {item['decisao_consolidada']}")
    print("Decisão global: NENHUM_PAR_APTO")
    print("Comparação quantitativa: NÃO AUTORIZADA")
    print(f"JSON: {OUTPUT_JSON}")
    print(f"Relatório: {OUTPUT_MD}")
    print(f"Manifesto: {OUTPUT_MANIFEST}")
    print("\nCONSOLIDACAO DOCUMENTAL CONCLUIDA.")


if __name__ == "__main__":
    main()
