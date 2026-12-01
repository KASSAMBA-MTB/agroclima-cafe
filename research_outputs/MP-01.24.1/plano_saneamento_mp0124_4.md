# MP-01.24.4 — Plano de Saneamento de Evidências

- Gerado em UTC: 2026-12-01T11:57:17.983250+00:00
- Decisão preservada: NENHUM_PAR_APTO
- Comparação quantitativa: NÃO AUTORIZADA

## Matriz condição × impedimento

| Condição | Impedimento | Natureza | Status |
|---|---|---|---|
| COND-01 | IMP-05 | GOVERNANCA_CIENTIFICA | PENDENTE_DE_EVIDENCIA |
| COND-01 | IMP-07 | GOVERNANCA_CIENTIFICA | PENDENTE_DE_EVIDENCIA |
| COND-01 | IMP-08 | GOVERNANCA_CIENTIFICA | PENDENTE_DE_EVIDENCIA |
| COND-02 | IMP-02 | SANEAMENTO_DE_PROVENIENCIA | PENDENTE_DE_EVIDENCIA |
| COND-03 | IMP-03 | SANEAMENTO_ESPACIAL | PENDENTE_DE_EVIDENCIA |
| COND-04 | IMP-01 | SANEAMENTO_TEMPORAL | PENDENTE_DE_EVIDENCIA |
| COND-04 | IMP-04 | SANEAMENTO_TEMPORAL | PENDENTE_DE_EVIDENCIA |
| COND-05 | IMP-06 | SANEAMENTO_DE_VARIAVEIS | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-01 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-02 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-03 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-04 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-05 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-06 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-07 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |
| COND-06 | IMP-08 | PORTAO_FINAL_DE_REAVALIACAO | PENDENTE_DE_EVIDENCIA |

## Pacotes de trabalho

### WP-01 — Desenho e governança científica

- Condições: COND-01
- Impedimentos: IMP-05, IMP-07, IMP-08
- Dependências: Nenhuma

**Entregáveis**

- Documento de desenho da comparação
- Critério científico definido previamente
- Registro de revisão e manifestação do responsável competente
- Referências externas que fundamentam o critério

**Critérios de aceitação**

- Desenho e critério documentados antes de qualquer comparação
- Responsável pela revisão identificado no documento
- Manifestação de revisão registrada e rastreável
- Nenhum limiar ou critério apresentado como homologado sem aprovação documentada

### WP-02 — Rastreabilidade da aquisição e proveniência

- Condições: COND-02
- Impedimentos: IMP-02
- Dependências: WP-01

**Entregáveis**

- Registro de origem para P9, P10 e P11
- Parâmetros de requisição e respostas arquivadas
- Identificação de fonte, modelo, execução e cadeia de processamento
- Hashes e manifesto de integridade dos artefatos

**Critérios de aceitação**

- Cada caso possui cadeia de aquisição rastreável
- Parâmetros e respostas originais estão vinculados ao caso correspondente
- Hashes recalculados coincidem com o manifesto aplicável
- Lacunas de proveniência permanecem explicitamente identificadas

### WP-03 — Identidade e equivalência espacial

- Condições: COND-03
- Impedimentos: IMP-03
- Dependências: WP-01

**Entregáveis**

- Metadados CRS por caso
- Coordenadas geodésicas verificáveis
- Resolução espacial documentada
- Identificador ou método verificável de identificação da célula
- Demonstração documentada de equivalência espacial

**Critérios de aceitação**

- CRS e resolução possuem evidência rastreável
- Identidade espacial pode ser verificada por método documentado
- Equivalência não depende exclusivamente de igualdade numérica de coordenadas
- Incertezas e incompatibilidades permanecem explícitas

### WP-04 — Compatibilidade temporal

- Condições: COND-04
- Impedimentos: IMP-01, IMP-04
- Dependências: WP-01, WP-02

**Entregáveis**

- Inventário temporal por caso
- Convenção de fuso e referência temporal
- Registro de run_datetime e forecast_datetime
- Demonstração da janela comum conforme desenho aprovado

**Critérios de aceitação**

- Campos temporais possuem significado e referência documentados
- Fuso ou ausência de declaração de fuso está explicitamente registrado
- Janela comum é demonstrada a partir dos dados de origem
- Adequação da janela é avaliada segundo o desenho aprovado em WP-01

### WP-05 — Variáveis, unidades e disponibilidade

- Condições: COND-05
- Impedimentos: IMP-06
- Dependências: WP-01, WP-02

**Entregáveis**

- Dicionário de variáveis requeridas
- Definições e unidades por fonte e caso
- Inventário de disponibilidade e ausências
- Protocolo aprovado de tratamento de ausências

**Critérios de aceitação**

- Variáveis requeridas estão definidas no desenho
- Unidades e conversões estão documentadas e justificadas
- Ausências estão quantificadas por caso e variável
- Tratamento de ausências segue protocolo aprovado, sem imputação presumida

### WP-06 — Reavaliação documental de elegibilidade

- Condições: COND-06
- Impedimentos: IMP-01, IMP-02, IMP-03, IMP-04, IMP-05, IMP-06, IMP-07, IMP-08
- Dependências: WP-01, WP-02, WP-03, WP-04, WP-05

**Entregáveis**

- Dossiê consolidado das evidências produzidas
- Matriz de atendimento das seis condições
- Nova avaliação por par, com justificativas e referências
- Manifestação de revisão responsável, quando aplicável

**Critérios de aceitação**

- WP-01 a WP-05 avaliados com evidências rastreáveis
- Cada condição recebe status fundamentado e referência documental
- Cada par recebe decisão própria, justificada e rastreável
- Nenhuma aprovação é presumida pelo simples encerramento de tarefas
- Comparação quantitativa só ocorre se houver autorização científica expressa

## Governança

- COND-01 deve orientar o desenho e a avaliação das frentes técnicas.
- WP-02 a WP-05 não autorizam comparação por si sós.
- WP-06 só inicia após evidências das frentes anteriores.
- Encerramento operacional não equivale a homologação científica.
- Decisões NAO_APTO permanecem preservadas até nova avaliação formal.

## Fontes e hashes

- `research_outputs/MP-01.24.1/registro_pendencias_mp0124_3.json` — `23b2889d2033dba5bc9cdc68f9aa30f634b1a790d1a48597109233b0cd2dc3c3`
- `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json` — `5e6c776ce6955c0804e0b9fefb4f6f7043a14e542157e04bccb56c9839264242`
