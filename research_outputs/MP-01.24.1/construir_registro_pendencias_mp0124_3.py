import json
import hashlib
import re
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]

SOURCES = {
    "parecer": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PARECER_ELEGIBILIDADE_P9_P10_P11_V2.json",
    "congelamento": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/MARCO_CONGELAMENTO_PARECER_V2.json",
    "matriz": BASE / "matriz_compatibilidade_mp0124_2.json",
}

OUTPUT_JSON = BASE / "registro_pendencias_mp0124_3.json"
OUTPUT_MD = BASE / "relatorio_pendencias_mp0124_3.md"
OUTPUT_MANIFEST = BASE / "manifesto_pendencias_mp0124_3.json"

EXPECTED_IMPEDIMENTS = 8
EXPECTED_CONDITIONS = 6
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


def normalize_record(item):
    if isinstance(item, dict):
        return item
    if isinstance(item, list):
        return {"conteudo_original": item}
    return {"conteudo_original": item}


def collect_ids(value, prefix=""):
    found = set()

    if isinstance(value, dict):
        for key, item in value.items():
            key_lower = str(key).lower()
            if isinstance(item, (str, int)):
                if key_lower in {
                    "id", "codigo", "identificador",
                    "impedimento_id", "id_impedimento",
                    "codigo_impedimento",
                }:
                    found.add(str(item))
            found.update(collect_ids(item, key_lower))

    elif isinstance(value, list):
        for item in value:
            found.update(collect_ids(item, prefix))

    return found


def explicit_impediment_references(condition):
    refs = set()

    def walk(value, key=""):
        if isinstance(value, dict):
            for child_key, child in value.items():
                key_lower = str(child_key).lower()
                if "impedimento" in key_lower:
                    if isinstance(child, (str, int)):
                        refs.add(str(child))
                    elif isinstance(child, list):
                        refs.update(str(x) for x in child if isinstance(x, (str, int)))
                walk(child, key_lower)

        elif isinstance(value, list):
            for child in value:
                walk(child, key)

    walk(condition)
    return sorted(refs)


def main():
    for output in (OUTPUT_JSON, OUTPUT_MD, OUTPUT_MANIFEST):
        if output.exists():
            raise FileExistsError(
                f"Saída já existente, preservada: {output}"
            )

    documents = {}
    for name, path in SOURCES.items():
        if not path.is_file():
            raise FileNotFoundError(f"Fonte obrigatória ausente: {path}")
        documents[name] = load_json(path)

    parecer = documents["parecer"]
    congelamento = documents["congelamento"]
    matriz = documents["matriz"]

    impediments_raw = parecer.get("impedimentos")
    conditions_raw = parecer.get("condicoes_de_desbloqueio")
    decisions_raw = parecer.get("avaliacao_por_par")
    frozen_raw = congelamento.get("decisoes_por_par")

    if not isinstance(impediments_raw, list):
        raise ValueError("Parecer: campo impedimentos não é uma lista")

    if not isinstance(conditions_raw, list):
        raise ValueError("Parecer: campo condicoes_de_desbloqueio não é uma lista")

    if len(impediments_raw) != EXPECTED_IMPEDIMENTS:
        raise ValueError(
            f"Quantidade de impedimentos divergente: {len(impediments_raw)}"
        )

    if len(conditions_raw) != EXPECTED_CONDITIONS:
        raise ValueError(
            f"Quantidade de condições divergente: {len(conditions_raw)}"
        )

    if not isinstance(decisions_raw, list) or not isinstance(frozen_raw, list):
        raise ValueError("Decisões originais ou congeladas ausentes")

    matrix_pairs = {
        item.get("par"): item.get("decisao_consolidada")
        for item in matriz.get("pares", [])
        if isinstance(item, dict)
    }

    if set(matrix_pairs) != EXPECTED_PAIRS:
        raise ValueError("Matriz MP-01.24.2 não contém exatamente os três pares")

    if any(value != "NAO_APTO" for value in matrix_pairs.values()):
        raise ValueError("A matriz contém decisão diferente de NAO_APTO")

    impediments = []
    impediment_ids = set()

    for index, raw in enumerate(impediments_raw, start=1):
        item = normalize_record(raw)
        identifiers = collect_ids(item)
        impediment_ids.update(identifiers)

        impediments.append({
            "registro": f"IMP-{index:02d}",
            "origem": "parecer.impedimentos",
            "conteudo_original": item,
            "identificadores_documentados": sorted(identifiers),
            "status_saneamento": "PENDENTE_DE_AVALIACAO_DOCUMENTAL",
            "evidencia_de_cumprimento": None,
            "observacao": (
                "Status inicial conservador; não representa conclusão "
                "de auditoria nem comprovação de impedimento individual."
            ),
        })

    conditions = []

    for index, raw in enumerate(conditions_raw, start=1):
        item = normalize_record(raw)
        refs = explicit_impediment_references(item)
        matched = sorted(set(refs) & impediment_ids)

        conditions.append({
            "registro": f"COND-{index:02d}",
            "origem": "parecer.condicoes_de_desbloqueio",
            "conteudo_original": item,
            "referencias_explicitas_extraidas": refs,
            "impedimentos_com_identificador_correspondente": matched,
            "vinculo_documental": (
                "VINCULO_EXPLICITO_POR_IDENTIFICADOR"
                if matched else "VINCULO_NAO_DEMONSTRADO"
            ),
            "status_atendimento": "NAO_AVALIADO",
            "evidencia_de_atendimento": None,
            "observacao": (
                "Nenhuma condição foi considerada cumprida sem evidência "
                "documental específica."
            ),
        })

    sources = []
    for name, path in SOURCES.items():
        sources.append({
            "identificador": name,
            "caminho": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path),
        })

    result = {
        "etapa": "MP-01.24.3",
        "produto": "Registro de Pendências de Elegibilidade",
        "versao": "consolidada",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "natureza": "Registro documental de impedimentos e condições",
        "quantidade_impedimentos": len(impediments),
        "quantidade_condicoes": len(conditions),
        "impedimentos": impediments,
        "condicoes_de_desbloqueio": conditions,
        "decisoes_pareadas_preservadas": matrix_pairs,
        "decisao_global": "NENHUM_PAR_APTO",
        "comparacao_quantitativa_autorizada": False,
        "criterios_de_governanca": {
            "conteudo_original_preservado": True,
            "condicoes_nao_consideradas_cumpridas_sem_evidencia": True,
            "vinculos_sem_identificador_nao_inferidos": True,
            "status_nao_equivale_a_reavaliacao_cientifica": True,
            "decisoes_originais_nao_reclassificadas": True,
        },
        "fontes_e_hashes": sources,
    }

    lines = [
        "# MP-01.24.3 — Registro de Pendências de Elegibilidade",
        "",
        f"- Gerado em UTC: {result['gerado_em_utc']}",
        f"- Impedimentos registrados: {len(impediments)}",
        f"- Condições de desbloqueio: {len(conditions)}",
        "- Decisão global preservada: NENHUM_PAR_APTO",
        "- Comparação quantitativa: NÃO AUTORIZADA",
        "",
        "## 1. Impedimentos documentados",
        "",
    ]

    for item in impediments:
        lines.extend([
            f"### {item['registro']}",
            "",
            "```json",
            json.dumps(item["conteudo_original"], ensure_ascii=False, indent=2),
            "```",
            "",
            f"- Status: `{item['status_saneamento']}`",
            "- Evidência de saneamento: ainda não registrada.",
            "",
        ])

    lines.extend([
        "## 2. Condições de desbloqueio",
        "",
    ])

    for item in conditions:
        lines.extend([
            f"### {item['registro']}",
            "",
            "```json",
            json.dumps(item["conteudo_original"], ensure_ascii=False, indent=2),
            "```",
            "",
            f"- Status: `{item['status_atendimento']}`",
            f"- Vínculo: `{item['vinculo_documental']}`",
            f"- Identificadores correspondentes: "
            f"{', '.join(item['impedimentos_com_identificador_correspondente']) or 'nenhum'}",
            "- Evidência de atendimento: ainda não registrada.",
            "",
        ])

    lines.extend([
        "## 3. Decisões pareadas preservadas",
        "",
    ])

    for pair, decision in sorted(matrix_pairs.items()):
        lines.append(f"- **{pair}:** `{decision}`")

    lines.extend([
        "",
        "## 4. Regras de governança",
        "",
        "- O conteúdo dos impedimentos e condições foi preservado.",
        "- Não houve reclassificação de pares.",
        "- Não houve declaração de atendimento de condições.",
        "- Vínculos só foram registrados quando identificadores explícitos "
        "permitiram correspondência.",
        "- Ausência de vínculo explícito não significa ausência de relação "
        "científica; significa apenas que ela não foi demonstrada no contrato.",
        "- Nenhuma métrica foi calculada.",
        "",
        "## 5. Fontes e hashes SHA-256",
        "",
    ])

    for source in sources:
        lines.append(
            f"- `{source['caminho']}` — `{source['sha256']}`"
        )

    OUTPUT_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "etapa": "MP-01.24.3",
        "status": "REGISTRO_DOCUMENTAL_GERADO",
        "gerado_em_utc": result["gerado_em_utc"],
        "fontes": sources,
        "saidas": [
            {"arquivo": OUTPUT_JSON.name, "sha256": sha256(OUTPUT_JSON)},
            {"arquivo": OUTPUT_MD.name, "sha256": sha256(OUTPUT_MD)},
        ],
        "quantidade_impedimentos": len(impediments),
        "quantidade_condicoes": len(conditions),
        "decisao_global": "NENHUM_PAR_APTO",
    }

    OUTPUT_MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n=== MP-01.24.3 — RESULTADO ===")
    print(f"Impedimentos registrados: {len(impediments)}")
    print(f"Condições registradas: {len(conditions)}")
    print(
        "Condições com vínculo explícito por identificador: "
        f"{sum(x['vinculo_documental'] == 'VINCULO_EXPLICITO_POR_IDENTIFICADOR' for x in conditions)}"
    )
    print(
        "Condições sem vínculo demonstrado: "
        f"{sum(x['vinculo_documental'] == 'VINCULO_NAO_DEMONSTRADO' for x in conditions)}"
    )
    print("Decisão global: NENHUM_PAR_APTO")
    print(f"JSON: {OUTPUT_JSON}")
    print(f"Relatório: {OUTPUT_MD}")
    print(f"Manifesto: {OUTPUT_MANIFEST}")
    print("\nREGISTRO DOCUMENTAL CONCLUIDO.")


if __name__ == "__main__":
    main()
