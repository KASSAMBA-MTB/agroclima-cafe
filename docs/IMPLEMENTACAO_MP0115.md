# Implementação MP-01.15 — Consolidação e Integração de Evidências

## Escopo

A MP-01.15 integra o fluxo local PVCA-01.1 sem adquirir dados, habilitar aquisição ou conceder decisão científica. Ela reutiliza o validador RUN CAPE, o conciliador Gate CAPE V2, os quatro schemas complementares e os artefatos congelados V1/V2.

## Arquitetura efetiva

1. `pvca01_1_consolidar_evidencias_mp0115.py` lê o RAW P9, os stagings P10/P11 e os documentos RUN CAPE.
2. `pvca01_1_integrar_validadores_contratos_cape_v1.py` carrega os quatro schemas JSON e classifica `CONTRATO_VALIDO`, `CONTRATO_INVALIDO`, `EVIDENCIA_AUSENTE` ou `EVIDENCIA_INSUFICIENTE`.
3. `pvca01_1_validar_evidencias_run_cape.py` recebe os resultados complementares no campo `complementary_contracts`.
4. `pvca01_1_conciliar_evidencias_gate_cape_v2.py` recebe o resultado do validador e preserva o estado BLOQUEADO.
5. `pvca01_1_executar_mp0115.py` orquestra matriz, contratos, validadores, reconciliação, relatório, manifesto e ZIP.

## Arquivos principais

Novos scripts:

- `tools/pvca01_1_consolidar_evidencias_mp0115.py`
- `tools/pvca01_1_integrar_validadores_contratos_cape_v1.py`
- `tools/pvca01_1_executar_mp0115.py`

Novo teste:

- `tests/test_pvca01_1_mp0115.py`

Artefatos gerados em `research_outputs/PVCA-01.1/MP-01.15/`:

- `matriz_consolidada_evidencias_pvca01_1_v1.json`
- `resultado_validacao_evidencias_mp0115.json`
- `conciliacao_complementar_gate_cape_v2_mp0115.json`
- `relatorio_integrado_mp0115.json`
- `relatorio_integrado_mp0115.md`
- `manifesto_sha256_mp0115.json`
- `MP-01.15_instalavel.zip`

Arquivos modificados para integração:

- `tools/pvca01_1_validar_evidencias_run_cape.py`
- `tools/pvca01_1_conciliar_evidencias_gate_cape_v2.py`

Nenhum artefato congelado foi alterado.

## Contratos integrados

Os quatro contratos são carregados de `schemas/pvca01-1-cape/`:

1. disponibilidade do RUN CAPE;
2. identidade física da célula;
3. proveniência dos dados;
4. decisão científica explícita.

A validação estrutural não autoriza aquisição nem demonstra validade científica dos dados meteorológicos.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0115.py
py -3.14 -m unittest tests.test_pvca01_1_mp0115
py -3.14 -m unittest tests.test_pvca01_1_validar_evidencias_run_cape tests.test_pvca01_1_conciliar_evidencias_gate_cape_v2 tests.test_pvca01_1_schemas_contratos_cape_v1
```

## Integração com o validador

O resultado pode ser fornecido ao validador por `--contract-results`. O conciliador pode receber o mesmo resultado por `--contract-results`.

Exemplo reproduzível com artefatos gerados:

```powershell
py -3.14 tools/pvca01_1_validar_evidencias_run_cape.py --candidate research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/contrato_candidato_run_cape_v1.json --contract-results research_outputs/PVCA-01.1/MP-01.15/relatorio_integrado_mp0115.json
py -3.14 tools/pvca01_1_conciliar_evidencias_gate_cape_v2.py --evidence-result research_outputs/PVCA-01.1/MP-01.15/resultado_validacao_evidencias_mp0115.json --contract-results research_outputs/PVCA-01.1/MP-01.15/relatorio_integrado_mp0115.json
```

## Limitações

- Os documentos RUN CAPE atuais continuam sem RUN real, evidências contratuais preenchidas e decisão científica favorável.
- Por isso, os quatro contratos estão classificados como evidências ausentes no estado atual.
- A consolidação preserva valores ausentes e não presume município, IBGE ou célula física quando esses dados não existem nas fontes.
- Os registros P9/P10/P11 são consolidados por fonte e hora; a checagem científica permanece fora do escopo.

## Resultados reais executados

- Fluxo integrado executado em 2026-11-30.
- Fontes processadas: 7.
- Evidências consolidadas: 2020.
- Registros duplicados: 1.
- Contratos válidos: 0.
- Contratos inválidos: 0.
- Evidências ausentes: 4.
- Evidências insuficientes: 0.
- Validador RUN CAPE: BLOQUEADO.
- Conciliador complementar V2: COMPLEMENTO_BLOQUEADO.
- Gate CAPE original: preservado e BLOQUEADO.
- Aquisição: desabilitada.
- Testes específicos MP-01.15 e integração: 21 aprovados.
- Regressão PVCA-01.1 descoberta: 54 aprovados.
- Integridade de presença V1/V2: preservada.
