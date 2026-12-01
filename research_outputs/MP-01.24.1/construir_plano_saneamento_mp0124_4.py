import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]

SOURCE = BASE / "registro_pendencias_mp0124_3.json"
MATRIX = BASE / "matriz_compatibilidade_mp0124_2.json"

OUT_JSON = BASE / "plano_saneamento_mp0124_4.json"
OUT_MD = BASE / "plano_saneamento_mp0124_4.md"
OUT_MANIFEST = BASE / "manifesto_saneamento_mp0124_4.json"

# Relações semânticas fundamentadas no conteúdo integral dos registros.
# COND-06 é um portão de reavaliação, não uma correção independente.
RELATIONS = {
    "COND-01": {
        "impedimentos": ["IMP-05", "IMP-07", "IMP-08"],
        "natureza": "GOVERNANCA_CIENTIFICA",
        "fundamento": (
            "O desenho, o critério científico e a revisão responsável "
            "respondem à ausência de homologação e de critério externo."
        ),
    },
    "COND-02": {
        "impedimentos": ["IMP-02"],
        "natureza": "SANEAMENTO_DE_PROVENIENCIA",
        "fundamento": (
            "A cadeia de aquisição, os parâmetros, as respostas da origem "
            "e a integridade são o objeto direto desta condição."
        ),
    },
    "COND-03": {
        "impedimentos": ["IMP-03"],
        "natureza": "SANEAMENTO_ESPACIAL",
        "fundamento": (
            "CRS, coordenadas, resolução e identidade de célula "
            "correspondem diretamente à lacuna espacial."
        ),
    },
    "COND-04": {
        "impedimentos": ["IMP-01", "IMP-04"],
        "natureza": "SANEAMENTO_TEMPORAL",
        "fundamento": (
            "A janela comum, os horários de execução e as convenções "
            "de fuso respondem às lacunas temporais."
        ),
    },
    "COND-05": {
        "impedimentos": ["IMP-06"],
        "natureza": "SANEAMENTO_DE_VARIAVEIS",
        "fundamento": (
            "Definições, unidades, disponibilidade e tratamento de "
            "ausências correspondem à lacuna das variáveis."
        ),
    },
    "COND-06": {
        "impedimentos": [
            "IMP-01", "IMP-02", "IMP-03", "IMP-04",
            "IMP-05", "IMP-06", "IMP-07", "IMP-08",
        ],
        "natureza": "PORTAO_FINAL_DE_REAVALIACAO",
        "fundamento": (
            "A reavaliação depende do conjunto das pendências. "
            "Não constitui saneamento autônomo nem aprovação automática."
        ),
    },
}

WORK_PACKAGES = [
    {
        "id": "WP-01",
        "nome": "Desenho e governança científica",
        "condicoes": ["COND-01"],
        "impedimentos": ["IMP-05", "IMP-07", "IMP-08"],
        "entregaveis": [
            "Documento de desenho da comparação",
            "Critério científico definido previamente",
            "Registro de revisão e manifestação do responsável competente",
            "Referências externas que fundamentam o critério",
        ],
        "aceitacao": [
            "Desenho e critério documentados antes de qualquer comparação",
            "Responsável pela revisão identificado no documento",
            "Manifestação de revisão registrada e rastreável",
            "Nenhum limiar ou critério apresentado como homologado sem aprovação documentada",
        ],
        "dependencias": [],
    },
    {
        "id": "WP-02",
        "nome": "Rastreabilidade da aquisição e proveniência",
        "condicoes": ["COND-02"],
        "impedimentos": ["IMP-02"],
        "entregaveis": [
            "Registro de origem para P9, P10 e P11",
            "Parâmetros de requisição e respostas arquivadas",
            "Identificação de fonte, modelo, execução e cadeia de processamento",
            "Hashes e manifesto de integridade dos artefatos",
        ],
        "aceitacao": [
            "Cada caso possui cadeia de aquisição rastreável",
            "Parâmetros e respostas originais estão vinculados ao caso correspondente",
            "Hashes recalculados coincidem com o manifesto aplicável",
            "Lacunas de proveniência permanecem explicitamente identificadas",
        ],
        "dependencias": ["WP-01"],
    },
    {
        "id": "WP-03",
        "nome": "Identidade e equivalência espacial",
        "condicoes": ["COND-03"],
        "impedimentos": ["IMP-03"],
        "entregaveis": [
            "Metadados CRS por caso",
            "Coordenadas geodésicas verificáveis",
            "Resolução espacial documentada",
            "Identificador ou método verificável de identificação da célula",
            "Demonstração documentada de equivalência espacial",
        ],
        "aceitacao": [
            "CRS e resolução possuem evidência rastreável",
            "Identidade espacial pode ser verificada por método documentado",
            "Equivalência não depende exclusivamente de igualdade numérica de coordenadas",
            "Incertezas e incompatibilidades permanecem explícitas",
        ],
        "dependencias": ["WP-01"],
    },
    {
        "id": "WP-04",
        "nome": "Compatibilidade temporal",
        "condicoes": ["COND-04"],
        "impedimentos": ["IMP-01", "IMP-04"],
        "entregaveis": [
            "Inventário temporal por caso",
            "Convenção de fuso e referência temporal",
            "Registro de run_datetime e forecast_datetime",
            "Demonstração da janela comum conforme desenho aprovado",
        ],
        "aceitacao": [
            "Campos temporais possuem significado e referência documentados",
            "Fuso ou ausência de declaração de fuso está explicitamente registrado",
            "Janela comum é demonstrada a partir dos dados de origem",
            "Adequação da janela é avaliada segundo o desenho aprovado em WP-01",
        ],
        "dependencias": ["WP-01", "WP-02"],
    },
    {
        "id": "WP-05",
        "nome": "Variáveis, unidades e disponibilidade",
        "condicoes": ["COND-05"],
        "impedimentos": ["IMP-06"],
        "entregaveis": [
            "Dicionário de variáveis requeridas",
            "Definições e unidades por fonte e caso",
            "Inventário de disponibilidade e ausências",
            "Protocolo aprovado de tratamento de ausências",
        ],
        "aceitacao": [
            "Variáveis requeridas estão definidas no desenho",
            "Unidades e conversões estão documentadas e justificadas",
            "Ausências estão quantificadas por caso e variável",
            "Tratamento de ausências segue protocolo aprovado, sem imputação presumida",
        ],
        "dependencias": ["WP-01", "WP-02"],
    },
    {
        "id": "WP-06",
        "nome": "Reavaliação documental de elegibilidade",
        "condicoes": ["COND-06"],
        "impedimentos": [
            "IMP-01", "IMP-02", "IMP-03", "IMP-04",
            "IMP-05", "IMP-06", "IMP-07", "IMP-08",
        ],
        "entregaveis": [
            "Dossiê consolidado das evidências produzidas",
            "Matriz de atendimento das seis condições",
            "Nova avaliação por par, com justificativas e referências",
            "Manifestação de revisão responsável, quando aplicável",
        ],
        "aceitacao": [
            "WP-01 a WP-05 avaliados com evidências rastreáveis",
            "Cada condição recebe status fundamentado e referência documental",
            "Cada par recebe decisão própria, justificada e rastreável",
            "Nenhuma aprovação é presumida pelo simples encerramento de tarefas",
            "Comparação quantitativa só ocorre se houver autorização científica expressa",
        ],
        "dependencias": ["WP-01", "WP-02", "WP-03", "WP-04", "WP-05"],
    },
]


def load(path):
    with path.open("r", encoding="utf-8-sig") as stream:
        return json.load(stream)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def text_of(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key, item in value.items():
            found = text_of(item)
            if found:
                return found
    if isinstance(value, list):
        for item in value:
            found = text_of(item)
            if found:
                return found
    return ""


def main():
    for path in (OUT_JSON, OUT_MD, OUT_MANIFEST):
        if path.exists():
            raise FileExistsError(f"Saída já existe e foi preservada: {path}")

    if not SOURCE.is_file() or not MATRIX.is_file():
        raise FileNotFoundError("Registro MP-01.24.3 ou matriz MP-01.24.2 ausente")

    registry = load(SOURCE)
    matrix = load(MATRIX)

    impediments = {
        item["registro"]: text_of(item["conteudo_original"])
        for item in registry.get("impedimentos", [])
    }
    conditions = {
        item["registro"]: text_of(item["conteudo_original"])
        for item in registry.get("condicoes_de_desbloqueio", [])
    }

    expected_impediments = {f"IMP-{i:02d}" for i in range(1, 9)}
    expected_conditions = {f"COND-{i:02d}" for i in range(1, 7)}

    if set(impediments) != expected_impediments:
        raise ValueError("Conjunto de impedimentos não corresponde ao registro")
    if set(conditions) != expected_conditions:
        raise ValueError("Conjunto de condições não corresponde ao registro")

    if set(RELATIONS) != expected_conditions:
        raise ValueError("Matriz de relações não cobre todas as condições")

    for condition, relation in RELATIONS.items():
        if not relation["impedimentos"]:
            raise ValueError(f"{condition}: relação sem impedimentos")
        if not set(relation["impedimentos"]).issubset(impediments):
            raise ValueError(f"{condition}: referência a impedimento inexistente")

    pairs = {
        item["par"]: item["decisao_consolidada"]
        for item in matrix.get("pares", [])
    }
    expected_pairs = {"P9/P10", "P9/P11", "P10/P11"}

    if set(pairs) != expected_pairs:
        raise ValueError("Decisões da matriz anterior estão incompletas")
    if any(value != "NAO_APTO" for value in pairs.values()):
        raise ValueError("A matriz contém decisão diferente de NAO_APTO")

    condition_matrix = []
    for condition in sorted(conditions):
        relation = RELATIONS[condition]
        for impediment in relation["impedimentos"]:
            condition_matrix.append({
                "condicao": condition,
                "impedimento": impediment,
                "natureza": relation["natureza"],
                "fundamento": relation["fundamento"],
                "tipo_vinculo": (
                    "PORTAO_GLOBAL"
                    if condition == "COND-06"
                    else "CORRESPONDENCIA_SEMANTICA_FUNCIONAL"
                ),
                "status": "PENDENTE_DE_EVIDENCIA",
            })

    sources = [
        {
            "arquivo": SOURCE.name,
            "caminho": SOURCE.relative_to(ROOT).as_posix(),
            "sha256": digest(SOURCE),
        },
        {
            "arquivo": MATRIX.name,
            "caminho": MATRIX.relative_to(ROOT).as_posix(),
            "sha256": digest(MATRIX),
        },
    ]

    result = {
        "etapa": "MP-01.24.4",
        "produto": "Plano de Saneamento de Evidencias",
        "versao": "consolidada",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "natureza": "Plano técnico derivado dos registros documentais",
        "impedimentos": impediments,
        "condicoes": conditions,
        "matriz_condicao_impedimento": condition_matrix,
        "pacotes_de_trabalho": WORK_PACKAGES,
        "decisoes_pareadas_preservadas": pairs,
        "decisao_global": "NENHUM_PAR_APTO",
        "comparacao_quantitativa_autorizada": False,
        "regras": [
            "Vinculos semanticos sao fundamentados no texto original.",
            "COND-01 estabelece governanca cientifica para as demais frentes.",
            "COND-06 e portao final de reavaliacao, nao saneamento autonomo.",
            "Nenhum criterio cientifico ou limiar foi inventado.",
            "Nenhuma condicao foi declarada atendida.",
            "Nenhum par foi reclassificado.",
        ],
        "fontes_e_hashes": sources,
    }

    lines = [
        "# MP-01.24.4 — Plano de Saneamento de Evidências",
        "",
        f"- Gerado em UTC: {result['gerado_em_utc']}",
        "- Decisão preservada: NENHUM_PAR_APTO",
        "- Comparação quantitativa: NÃO AUTORIZADA",
        "",
        "## Matriz condição × impedimento",
        "",
        "| Condição | Impedimento | Natureza | Status |",
        "|---|---|---|---|",
    ]

    for item in condition_matrix:
        lines.append(
            f"| {item['condicao']} | {item['impedimento']} | "
            f"{item['natureza']} | {item['status']} |"
        )

    lines.extend(["", "## Pacotes de trabalho", ""])

    for package in WORK_PACKAGES:
        lines.extend([
            f"### {package['id']} — {package['nome']}",
            "",
            f"- Condições: {', '.join(package['condicoes'])}",
            f"- Impedimentos: {', '.join(package['impedimentos'])}",
            f"- Dependências: {', '.join(package['dependencias']) or 'Nenhuma'}",
            "",
            "**Entregáveis**",
            "",
        ])
        lines.extend(f"- {item}" for item in package["entregaveis"])
        lines.extend(["", "**Critérios de aceitação**", ""])
        lines.extend(f"- {item}" for item in package["aceitacao"])
        lines.append("")

    lines.extend([
        "## Governança",
        "",
        "- COND-01 deve orientar o desenho e a avaliação das frentes técnicas.",
        "- WP-02 a WP-05 não autorizam comparação por si sós.",
        "- WP-06 só inicia após evidências das frentes anteriores.",
        "- Encerramento operacional não equivale a homologação científica.",
        "- Decisões NAO_APTO permanecem preservadas até nova avaliação formal.",
        "",
        "## Fontes e hashes",
        "",
    ])
    lines.extend(
        f"- `{item['caminho']}` — `{item['sha256']}`"
        for item in sources
    )

    OUT_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "etapa": "MP-01.24.4",
        "status": "PLANO_DE_SANEAMENTO_GERADO",
        "gerado_em_utc": result["gerado_em_utc"],
        "fontes": sources,
        "saidas": [
            {"arquivo": OUT_JSON.name, "sha256": digest(OUT_JSON)},
            {"arquivo": OUT_MD.name, "sha256": digest(OUT_MD)},
        ],
        "quantidade_impedimentos": len(impediments),
        "quantidade_condicoes": len(conditions),
        "quantidade_vinculos": len(condition_matrix),
        "quantidade_pacotes": len(WORK_PACKAGES),
        "decisao_global": "NENHUM_PAR_APTO",
    }
    OUT_MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n=== MP-01.24.4 — RESULTADO ===")
    print(f"Impedimentos: {len(impediments)}")
    print(f"Condições: {len(conditions)}")
    print(f"Relações condição/impedimento: {len(condition_matrix)}")
    print(f"Pacotes de trabalho: {len(WORK_PACKAGES)}")
    print("Decisão preservada: NENHUM_PAR_APTO")
    print("Comparação quantitativa: NÃO AUTORIZADA")
    print(f"JSON: {OUT_JSON}")
    print(f"Markdown: {OUT_MD}")
    print(f"Manifesto: {OUT_MANIFEST}")
    print("\nPLANO DE SANEAMENTO GERADO.")


if __name__ == "__main__":
    main()
