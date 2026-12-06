# PVCA-01.1 — Implementação dos contratos de evidências RUN CAPE V1

## Escopo

Esta entrega adiciona uma camada de validação tipada para evidências locais do RUN CAPE. Não altera os arquivos congelados do Gate CAPE V2, não executa aquisição, não chama serviços externos e não concede homologação científica.

## Arquivos

- `tools/pvca01_1_criar_candidato_run_cape_v1.py`: gera candidato RUN versionado, sem substituir o candidato congelado.\n- `tools/pvca01_1_validar_evidencias_run_cape.py`: validador integrado.\n- `tools/pvca01_1_conciliar_evidencias_gate_cape_v1.py`: conciliação complementar, sem alteração do Gate V2 congelado.
- `tests/test_pvca01_1_validar_evidencias_run_cape.py`: testes com fixtures sintéticas isoladas.\n- `tests/test_pvca01_1_conciliar_evidencias_gate_cape_v1.py`: testes de preservação do Gate V2.
- `docs/IMPLEMENTACAO_EVIDENCIAS_RUN_CAPE_V1.md`: esta documentação.

## Schemas

1. `pvca01_1_cape_run_availability.v1`
   - `kind`: `availability`
   - vínculo com RUN, fonte, modelo, coordenadas solicitadas e seleção de célula
   - `available=true`, `checked_at_utc` e `availability_artifact` (`path`, `sha256`)

2. `pvca01_1_cape_cell_identity.v1`
   - `kind`: `center`
   - `reported_center` com latitude/longitude válidas
   - `physical_cell_identity`: `grid_id`, `cell_id`, `selection_method`, `authoritative_basis`
   - `grid_evidence_artifact` (`path`, `sha256`)

3. `pvca01_1_cape_run_provenance.v1`
   - `kind`: `provenance`
   - `provider`, `retrieved_at_utc`, `artifact_id`, `request_id`, `response_id`
   - `source_response_artifact` (`path`, `sha256`)

A decisão usa `pvca01_1_decisao_cientifica_run_cape.v2` e precisa vincular:
- SHA-256 dos bytes do candidato;
- `run_utc`;
- mapa completo `evidence_sha256` com os hashes dos três JSONs;
- resultado `FAVORAVEL`, responsável, justificativa e `decided_at_utc`.

## Segurança e comportamento

- Todos os caminhos de artefatos comprobatórios são resolvidos dentro de `--root`; caminhos que escapam da raiz são rejeitados.
- Os hashes são calculados sobre os bytes reais dos arquivos.
- Coordenadas booleanas, não finitas ou fora dos limites geográficos são rejeitadas.
- Instantes exigem formato UTC `YYYY-MM-DDTHH:MM:SSZ`.
- Qualquer evidência ausente, divergente ou ilegível bloqueia a avaliação.
- A saída é criada com modo exclusivo (`x`) em `RUN_CAPE_TEMPORAL/EVIDENCIAS_V1`, sem sobrescrever arquivos.
- Mesmo no resultado `VALIDADO_PARA_CONCILIACAO_V2`, `acquisition_enabled`, `acquisition_authorized` e `scientific_homologation_granted` permanecem `false`.

**Atenção:** `VALIDADO_PARA_CONCILIACAO_V2` significa somente que os requisitos documentais e a decisão vinculada passaram neste validador complementar; o resultado ainda precisa ser conciliado no fluxo Gate CAPE V2. Não é autorização de aquisição, recomendação agronômica nem homologação científica.

## Instalação no projeto

Copie o arquivo Python para `tools/` e o teste para `tests/`. O teste importa `tools` como pacote namespace; não exige `__init__.py` em Python 3.

## Execução dos testes (PowerShell)

```powershell
Set-Location "C:\Users\Walter\agroclima-cafe"

.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_pvca01_1_validar_evidencias_run_cape.py" -v
```

Os valores usados pelos testes são fixtures sintéticas em diretório temporário e não representam RUN, disponibilidade, célula ou proveniência meteorológica reais.

## Criação de um novo candidato RUN (sem sobrescrita)

O candidato original em `RUN_CAPE_TEMPORAL/contrato_candidato_run_cape_v1.json` permanece congelado. Para um RUN real selecionado e documentado, gerar um novo candidato versionado:

```powershell
.\.venv\Scripts\python.exe .\tools\pvca01_1_criar_candidato_run_cape_v1.py `
  --root "C:\Users\Walter\agroclima-cafe" `
  --run-utc "AAAA-MM-DDTHH:MM:SSZ"
```

Substitua o valor ilustrativo somente por um RUN UTC cuja disponibilidade tenha sido verificada por fonte primária. A criação do candidato não consulta a fonte e não adquire dados. O arquivo será criado em `RUN_CAPE_TEMPORAL/EVIDENCIAS_V1/` e nunca sobrescreverá o candidato congelado.

## Avaliação de artefatos reais

Quando os três documentos reais e a decisão humana existirem:

```powershell
.\.venv\Scripts\python.exe .\tools\pvca01_1_validar_evidencias_run_cape.py `
  --root "C:\Users\Walter\agroclima-cafe" `
  --candidate ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\contrato_candidato_run_cape_v1.json" `
  --availability ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\availability.json" `
  --center ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\center.json" `
  --provenance ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\provenance.json" `
  --decision ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\decisao_cientifica.json"
```

O comando acima é um modelo de execução; não deve ser executado com placeholders ou documentos sintéticos como se fossem evidências reais. O resultado é gravado em novo arquivo, identificado pelo hash do candidato. O status positivo é `VALIDADO_PARA_CONCILIACAO_V2`; ele não altera o Gate CAPE V2 congelado.

## Limitações explícitas desta entrega

- O validador comprova integridade de arquivo por hash, mas não autentica a autoridade do provedor nem a veracidade científica do conteúdo.
- A identificação física da célula exige fundamento cartográfico/grade autoritativo anexado; o validador verifica presença e integridade, não interpreta sozinho a grade.
- Não há integração automática com API ou aquisição.
- O Gate CAPE V2 congelado não é reescrito. Esta camada produz avaliação complementar versionada.


## Conciliação complementar com o Gate CAPE V2

Depois da avaliação das evidências, a conciliação complementar registra os hashes do Gate V2 congelado, da conciliação V2 congelada e do resultado novo de evidências. Ela nunca modifica os arquivos-base e fixa `original_gate_status_after_conciliation` em `BLOQUEADO`.

Execução:

```powershell
.\.venv\Scripts\python.exe .\tools\pvca01_1_conciliar_evidencias_gate_cape_v1.py `
  --root "C:\Users\Walter\agroclima-cafe" `
  --evidence-result ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\resultado_validacao_evidencias_<hash>.json"
```

O caminho `<hash>` deve ser substituído pelo nome real produzido pelo validador. O complemento será criado como novo arquivo imutável na pasta `EVIDENCIAS_V1`.
