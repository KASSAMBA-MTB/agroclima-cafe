# Implementação MP-01.16 — Qualificação das Evidências

## Escopo

A MP-01.16 consume diretamente a matriz da MP-01.15 em `research_outputs/PVCA-01.1/MP-01.15/matriz_consolidada_evidencias_pvca01_1_v1.json`. Não recria nem altera essa matriz.

O qualificador identifica categorias técnicas, associa candidatos aos quatro contratos CAPE, registra lacunas e gera artefatos rastreáveis. Não realiza aquisição, não cria decisão científica automática e não altera o Gate.

## Componentes

- `tools/pvca01_1_qualificar_evidencias_mp0116.py`: classificação, cruzamentos e inventário de candidatos.
- `tools/pvca01_1_executar_mp0116.py`: execução, relatórios, manifesto SHA256 e ZIP.
- `tests/test_pvca01_1_mp0116.py`: testes específicos.

## Categorias

- `EVIDENCIA_DOCUMENTAL`
- `DADO_METEOROLOGICO_DE_MODELO`
- `OBSERVACAO_FACTUAL`
- `REGISTRO_DE_EXECUCAO`
- `REFERENCIA_DE_PROVENIENCIA`
- `EVIDENCIA_INCOMPLETA`
- `EVIDENCIA_NAO_CLASSIFICADA`

Dados P9/P10/P11 são classificados como dados meteorológicos de modelo e nunca como observação física factual.

## Contratos

A. Disponibilidade real: separa disponibilidade documentada, declarada e efetivamente comprovada. No estado atual, não há prova efetiva de uma execução RUN real.

B. Identidade física da célula: usa coordenadas solicitadas e retornadas existentes, mas não presume município, IBGE ou identidade física.

C. Proveniência autenticada: exige fonte, arquivo, hash, modelo, método e cadeia verificável. O material local é declarado ou rastreável, não plenamente autenticado como evidência RUN.

D. Decisão científica: exige documento com autoria, hashes das evidências e escopo. Nenhuma decisão automática é emitida.

## Lacunas

O relatório separa pendências:

- A — Resolvíveis por documentação já existente.
- B — Resolvíveis por recuperação de arquivos ou referências locais.
- C — Dependentes de nova aquisição de dados.
- D — Dependentes de observação factual independente.
- E — Dependentes de avaliação e decisão científica humana.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0116.py
py -3.14 -m unittest tests.test_pvca01_1_mp0116
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos gerados

Em `research_outputs/PVCA-01.1/MP-01.16/`:

- `relatorio_qualificacao_evidencias_mp0116.json`
- `relatorio_qualificacao_evidencias_mp0116.md`
- `inventario_evidencias_candidatas_mp0116.json`
- `manifesto_sha256_mp0116.json`
- `MP-01.16_instalavel.zip`

## Preservação

A matriz MP-01.15, os artefatos congelados V1/V2 e os componentes protegidos não são modificados. O resultado não concede autorização científica, aquisição ou homologação.

## Resultados reais

- Registros processados: 2020.
- Registros classificados: 2020.
- Evidências candidatas: 2020.
- Evidências incompletas: 6 segundo o estado de qualificação; a categoria registrou 7 registros por conter categoria incompleta ou duplicada.
- Evidências incompatíveis: 0 por arquivo-fonte ausente.
- Duplicidades: 1.
- Contrato A — disponibilidade não comprovada.
- Contrato B — identidade física não comprovada.
- Contrato C — proveniência declarada/rastreável, sem autenticação RUN completa.
- Contrato D — decisão científica ausente.
- Testes específicos MP-01.16 e integração: 23 aprovados.
- Regressão PVCA-01.1: 63 aprovados.
