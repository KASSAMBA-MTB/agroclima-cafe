import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]

FILES = {
    "resultado_v1_1": BASE / "resultado_elegibilidade_v1_1.json",
    "parecer": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/PARECER_ELEGIBILIDADE_P9_P10_P11_V2.json",
    "congelamento": ROOT / "research_outputs/PVCA-01.1/avaliacao_elegibilidade/MARCO_CONGELAMENTO_PARECER_V2.json",
}

def load(path):
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)

def inspect(obj, path="$"):
    if isinstance(obj, dict):
        for key, value in obj.items():
            current = f"{path}.{key}"
            if isinstance(value, list):
                print(f"LISTA: {current} ({len(value)} itens)")
                if value and isinstance(value[0], dict):
                    print("CAMPOS DO PRIMEIRO ITEM:", list(value[0].keys()))
            elif isinstance(value, dict):
                print(f"OBJETO: {current}")
            inspect(value, current)
    elif isinstance(obj, list):
        for i, value in enumerate(obj[:3]):
            inspect(value, f"{path}[{i}]")

documents = {}

for name, path in FILES.items():
    if not path.is_file():
        raise FileNotFoundError(f"{name}: {path}")
    documents[name] = load(path)

print("\n=== CONTRATOS REAIS ===")

for name, document in documents.items():
    print(f"\n--- {name} ---")
    print("CAMPOS PRINCIPAIS:", list(document.keys()))
    inspect(document)

parecer = documents["parecer"]

print("\n=== DECISÕES ORIGINAIS ===")

def find_decisions(obj, path="$"):
    if isinstance(obj, dict):
        for key, value in obj.items():
            current = f"{path}.{key}"
            if isinstance(value, list) and value:
                if all(isinstance(x, dict) for x in value):
                    serialized = json.dumps(value, ensure_ascii=False).upper()
                    if "P9" in serialized and ("P10" in serialized or "P11" in serialized):
                        print("LOCALIZAÇÃO:", current)
                        print(json.dumps(value, ensure_ascii=False, indent=2))
            find_decisions(value, current)
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            find_decisions(value, f"{path}[{i}]")

find_decisions(parecer)

print("\nRECONCILIACAO DOCUMENTAL CONCLUIDA.")
print("Nenhum arquivo original foi alterado.")
