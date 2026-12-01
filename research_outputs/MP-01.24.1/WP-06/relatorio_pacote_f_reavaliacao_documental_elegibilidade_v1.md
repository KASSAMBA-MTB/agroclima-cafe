# MP-01.24.1 / WP-06 — Reavaliação documental de elegibilidade

Gerado UTC: 2026-12-01T15:49:58.556715+00:00

## Conclusão

A consolidação documental da MP-01.24.1 foi concluída. Isso não homologa cientificamente os candidatos nem autoriza comparação quantitativa.

Decisão global: **NENHUM_PAR_APTO**. Comparação quantitativa: **BLOQUEADA**.

## Integridade dos pacotes anteriores

| Pacote | Situação do pacote | Validação de integridade | Arquivos verificados | Referências ausentes |
|---|---|---|---:|---:|
| WP-01 | VALIDO | VALIDADO_POR_PRESENCA_E_JSON | 2 | 0 |
| WP-02 | VALIDO | INTEGRIDADE_CONFIRMADA | 4 | 0 |
| WP-03 | VALIDO | VALIDO | 5 | 0 |
| WP-04 | VALIDO | VALIDO | 5 | 0 |
| WP-05 | VALIDO | VALIDO | 5 | 0 |

## Matriz de condições

| Condição | Status | Fundamento | Impedimentos | Encaminhamento |
|---|---|---|---|---|
| COND-01 | PENDENTE | WP-01 documenta o desenho e suas pendências, mas não contém aprovação do critério científico nem manifestação homologadora responsável. | IMP-05, IMP-07, IMP-08 | MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL |
| COND-02 | PARCIALMENTE_ATENDIDA | WP-02 v3 e seus hashes confirmam a rastreabilidade documental dos artefatos e registros avaliados; a origem/aquisição externa não está integralmente comprovada para todos os candidatos. | IMP-02 | MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL |
| COND-03 | PARCIALMENTE_ATENDIDA | WP-03 documenta coordenadas reportadas, CRS WGS84 e resolução nominal; não comprova identidade física de célula nem equivalência espacial. | IMP-03 | MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL |
| COND-04 | PENDENTE | WP-04 confirmou que as três janelas arquivadas têm 48 instantes horários e não se intersectam; adequação de janela e convenção temporal seguem sem aprovação metodológica. | IMP-01, IMP-04 | MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL |
| COND-05 | PARCIALMENTE_ATENDIDA | WP-05 inventariou variáveis, unidades e ausências; a lista requerida, homologação científica e protocolo aprovado de ausências permanecem pendentes. | IMP-06 | MANTER_PENDENTE_ATE_EVIDENCIA_E_APROVACAO_APLICAVEL |
| COND-06 | ATENDIDA | A reavaliação documental dos cinco pacotes, seis condições, oito impedimentos e três pares foi concluída. Este status encerra apenas o portão documental e não muda elegibilidade científica. | IMP-01, IMP-02, IMP-03, IMP-04, IMP-05, IMP-06, IMP-07, IMP-08 | ENCERRADA_NO_ESCOPO_DOCUMENTAL; sem homologação/aptidão |

## Matriz de impedimentos

| Impedimento | Situação anterior | Situação atual | Evidência nova / redução da incerteza | O que falta |
|---|---|---|---|---|
| IMP-01 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | CONFIRMADO_NAS_JANELAS_DOCUMENTADAS | WP-04 verificou ausência de interseção nas janelas arquivadas, sem implicar incompatibilidade permanente. (NAO_ELIMINADA) | Definir e aprovar janela comparativa apropriada e obter execuções que a cubram. |
| IMP-02 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | PARCIALMENTE_REDUZIDO | WP-02 v3 reforça a cadeia local, os parâmetros, respostas arquivadas e integridade; persistem limitações de vínculo/autenticação da origem externa em candidatos. (PARCIAL) | Obter evidência autoritativa da aquisição externa e vínculo científico da fonte para cada candidato. |
| IMP-03 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | PARCIALMENTE_REDUZIDO | WP-03 documenta semântica do CRS e resolução nominal, mas não localiza ID/índice de célula nem prova equivalência física. (PARCIAL) | Fornecer identidade autoritativa da célula ou evidência equivalente ligada às respostas primárias. |
| IMP-04 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | PARCIALMENTE_REDUZIDO | WP-04 liga run e forecast_datetime aos registros; representação temporal e decisões DM-06/DM-07 ainda impedem homologação uniforme. (PARCIAL) | Aprovar convenção de run, fuso, forecast_datetime e janela no WP-01. |
| IMP-05 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | MANTIDO_SEM_PROMOCAO | A caracterização V3 e os pacotes subsequentes são descritivos; nenhum promove candidato ou par a APTO. (NAO_ELIMINADA) | Definir e aprovar critério científico e escopo de elegibilidade. |
| IMP-06 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | CONFIRMADO_E_QUANTIFICADO | WP-05 encontrou 47/48 valores válidos de precipitation por candidato, um null por candidato, sem imputação; adequação das variáveis/unidades segue não homologada. (NAO_ELIMINADA) | Definir variáveis requeridas, homologar definições/unidades e aprovar protocolo de ausências. |
| IMP-07 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | MANTIDO_INCONCLUSIVO | WP-03 a WP-05 reduzem incertezas descritivas, mas não produzem equivalência científica nem aprovação responsável. (NAO_ELIMINADA) | Obter manifestação científica expressa após resolver os requisitos metodológicos. |
| IMP-08 | PENDENTE_DE_AVALIACAO_DOCUMENTAL | PENDENTE | Nenhum dos cinco pacotes apresenta critério externo aprovado que sane as lacunas científicas. (NAO_ELIMINADA) | Definir, justificar e aprovar critérios externos por responsável científico competente. |

## Reavaliação por par

| Par | Proveniência | Espacial | Temporal | Variáveis / ausências | Decisão | Quantitativo |
|---|---|---|---|---|---|---|
| P9/P10 | WP-02: INTEGRIDADE_CONFIRMADA | WP-03: EQUIVALENCIA_NAO_COMPROVADA | WP-04: SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA | WP-05: 14 variáveis; precipitação 47/48 por candidato; protocolo pendente | NAO_APTO | BLOQUEADA |
| P9/P11 | WP-02: INTEGRIDADE_CONFIRMADA | WP-03: EQUIVALENCIA_NAO_COMPROVADA | WP-04: SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA | WP-05: 14 variáveis; precipitação 47/48 por candidato; protocolo pendente | NAO_APTO | BLOQUEADA |
| P10/P11 | WP-02: INTEGRIDADE_CONFIRMADA | WP-03: EQUIVALENCIA_NAO_COMPROVADA | WP-04: SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA | WP-05: 14 variáveis; precipitação 47/48 por candidato; protocolo pendente | NAO_APTO | BLOQUEADA |

### P9/P10

A rastreabilidade dos artefatos locais não equivale à comprovação integral da aquisição/origem externa.
A identidade física da célula permanece não comprovada.
A conclusão limita-se às janelas arquivadas e não afirma incompatibilidade permanente.
Limitações metodológicas: Critério científico e conjunto de variáveis requeridas não aprovados.; Não há homologação de equivalência científica.; Nenhuma métrica comparativa foi calculada.
Condições não plenamente atendidas: COND-01, COND-02, COND-03, COND-04, COND-05
Fonte da decisão congelada: `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json` (NAO_APTO).

### P9/P11

A rastreabilidade dos artefatos locais não equivale à comprovação integral da aquisição/origem externa.
A identidade física da célula permanece não comprovada.
A conclusão limita-se às janelas arquivadas e não afirma incompatibilidade permanente.
Limitações metodológicas: Critério científico e conjunto de variáveis requeridas não aprovados.; Não há homologação de equivalência científica.; Nenhuma métrica comparativa foi calculada.
Condições não plenamente atendidas: COND-01, COND-02, COND-03, COND-04, COND-05
Fonte da decisão congelada: `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json` (NAO_APTO).

### P10/P11

A rastreabilidade dos artefatos locais não equivale à comprovação integral da aquisição/origem externa.
A identidade física da célula permanece não comprovada.
A conclusão limita-se às janelas arquivadas e não afirma incompatibilidade permanente.
Limitações metodológicas: Critério científico e conjunto de variáveis requeridas não aprovados.; Não há homologação de equivalência científica.; Nenhuma métrica comparativa foi calculada.
Condições não plenamente atendidas: COND-01, COND-02, COND-03, COND-04, COND-05
Fonte da decisão congelada: `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json` (NAO_APTO).

## Pendências científicas para eventual fase posterior

| ID | Pendência | Condição | Evidência necessária |
|---|---|---|---|
| PEND-01 | Aprovar desenho, critério científico e revisão responsável. | COND-01 | Decisão metodológica aprovada e manifestação do responsável competente. |
| PEND-02 | Definir as variáveis efetivamente requeridas. | COND-05 | Registro aprovado de variáveis requeridas e justificativas. |
| PEND-03 | Homologar definições e unidades. | COND-05 | Dicionário científico aprovado, unidades de destino e conversões fundamentadas se aplicáveis. |
| PEND-04 | Aprovar tratamento de ausências. | COND-05 | Protocolo aprovado, denominadores e consequências metodológicas definidos. |
| PEND-05 | Definir referência temporal e janela comparativa. | COND-04 | Convenção temporal/run e janela adequada aprovadas e cobertas por evidência. |
| PEND-06 | Comprovar equivalência espacial. | COND-03 | ID/índice autoritativo de célula ou evidência espacial equivalente ligada aos RAWs. |
| PEND-07 | Obter manifestação do responsável científico competente. | COND-01 | Registro explícito de aprovação científica no WP-01. |
| PEND-08 | Definir critérios externos e justificativas científicas. | COND-01 | Critério externo documentado, justificativa e aprovação. |

## Decisões de governança

- Decisões por par: `{'P9/P10': 'NAO_APTO', 'P9/P11': 'NAO_APTO', 'P10/P11': 'NAO_APTO'}`.
- Decisão global: `NENHUM_PAR_APTO`.
- Comparaçao quantitativa: `BLOQUEADA`.
- Aprovação científica: não concedida.
- Protocolo de ausências: `PROTOCOLO_NAO_APROVADO`.
- Homologação de variáveis/unidades: não realizada.
- Métricas calculadas: não.

## Testes

- `wp06_especifica`: **PASSOU** — Ran 15 tests in 0.067s
- `focada_reconciliador`: **PASSOU** — Ran 131 tests in 30.077s
- `regressao_PVCA01_1`: **FALHOU** — Ran 179 tests in 30.141s

## Limitações

- WP-01 não possui manifesto de integridade próprio; os arquivos são validados por presença, hash observado e sintaxe JSON.
- A integridade de pacotes não prova a completude científica da aquisição, identidade espacial, comparabilidade temporal ou adequação de variáveis.
- As janelas temporais se referem somente aos registros arquivados.
- A COND-06 é atendida apenas como reavaliação documental concluída; as demais condições científicas permanecem parciais ou pendentes.
- Nenhuma métrica, correlação, erro, viés ou indicador de concordância foi calculado.
