# Acompanhamento executivo — AgroClima Café PVCA-01.1

Atualizado em 2026-12-17. Este é o documento executivo único para acompanhar estabilização local, Dashboard V3 e cadeia científica de granizo. Os relatórios de gate anteriores permanecem como evidência histórica e não foram reescritos.

## Situação geral

- **Recuperação e sincronização — 2026-12-17:** cópia integral dos arquivos modificados e não rastreados criada em `C:\Users\Walter\AppData\Local\Temp\agroclima_recovery_20261217_212805`, mantendo caminhos relativos. Manifesto SHA-256 com 627 arquivos; conferência independente de tamanho e hash: 627 íntegros, zero divergências. Espaço livre em C: 366.787.342.336 bytes. HEAD local e remoto após `fetch`: `d2e3cf1e685753dbbbe86daa816811100b42b296`; branch `fix/hail-municipal-last-result-isolation`; nenhum avanço remoto detectado. A consolidação e publicação desta atividade ainda estão pendentes.

- **Estabilização e reconciliação:** todos os caminhos acessíveis foram inventariados; 91 diretórios retornaram `Permission denied`, conforme inventário prévio, e seu conteúdo interno não foi enumerado nem copiado. Nenhum diretório foi removido ou teve permissões alteradas. A consolidação funcional demonstrada foi publicada; os itens inacessíveis seguem com destinação e dependências funcionais desconhecidas.
- **Dashboard V3:** investigação confirmou que o `DashboardService` constrói contexto regional e mantém `None` quando falta dado em qualquer município, mas `KPIService` substituía `rain_now` e precipitação de 1h pelos valores da observação de um único município. A correção passou nos testes focados e na suíte integrada de disponibilidade/rota.
- **Granizo:** infraestrutura experimental de construção/validação existe. A tentativa real de RUN CAPE em 2026-12-01T01:00Z retornou HTTP 400; disponibilidade está falsa, aquisição desabilitada, homologação não concedida e identidade física da célula não comprovada. P9/P10/P11 continuam sem par apto. Não há validação científica ou operacional aprovada.

## Entrega técnica concluída — consistência regional da chuva

**Problema:** `dashboard/services/dashboard_service.py`, em `_build_canonical_weather_context`, define médias regionais para `precipitation_1h_mm` e `rain_now` e exige disponibilidade de todos os municípios; se faltar informação, o valor canônico fica `None`. `dashboard/services/kpi_service.py` lia esses valores canônicos, mas depois os sobrescrevia com a `WeatherObservation` do município de referência. Assim, uma observação municipal podia ser apresentada no campo de escopo regional e preencher uma lacuna regional.

**Solução aplicada:** `KPIService` preserva o valor canônico, inclusive `None`. A leitura legada da observação ocorre somente quando a chave canônica não está presente, mantendo compatibilidade para consumidores antigos que não fornecem o contrato regional.

**Arquivos alterados nesta entrega:**

- `dashboard/services/kpi_service.py`
- `dashboard/services/tests/test_eto_chart_regression.py`

Foram adicionados casos de regressão para (1) observação municipal divergente do valor regional e (2) valor regional ausente apesar de a observação municipal ter valor. Também foi coberto o fallback legado quando as chaves canônicas não existem. Os cinco testes de `dashboard.services.tests.test_eto_chart_regression` passaram. `git diff --check` nos dois arquivos também passou.

**Critério de aceite:** o payload do dashboard conserva os valores regionais do contexto canônico; ausência regional permanece ausente; o fallback de compatibilidade só atende contextos legados sem a chave. A suíte focada aprova os dois primeiros casos.

### Validação integrada concluída

- Configuração efetiva em `agroclima/settings.py`: alias único `default`, engine PostgreSQL, `NAME=agroclima`, host `127.0.0.1`, porta `5432`; `TEST.NAME` não é definido, então o Django deriva `test_agroclima`. O settings carrega `.env` via `load_dotenv`; `DB_NAME`, `DB_USER` e `DB_PASSWORD` são variáveis obrigatórias. Não há alias de teste separado.
- Antes da criação, foi feita consulta somente leitura em `pg_database` para `test_agroclima_dashv3_kpi_20261217_01`; resultado: ausente. O nome foi configurado exclusivamente para esta execução por `DB_NAME=agroclima_dashv3_kpi_20261217_01`, do qual o Django derivou esse banco de teste.
- Comando integrado: `manage.py test dashboard.services.tests.test_dashboard_kpi_availability --keepdb --noinput --verbosity 2`. O runner aplicou as migrations necessárias e executou **6 testes; 6 passaram**. O banco foi mantido com `--keepdb`; não houve prompt de remoção.
- Verificação posterior somente leitura confirmou o novo banco presente e `test_agroclima` ainda presente. `test_agroclima_test` não apareceu na consulta. Nenhum banco preexistente foi escolhido como destino, removido ou substituído.
- Auditoria da correção: precedência canônica divergente/local coberta; `None` canônico preservado; fallback legado na ausência das chaves coberto pelo quinto teste focado; temperatura, precipitação 24h, ETo e propagação ao mapa cobertos pela integração existente. Suíte focada final: **5/5 aprovados**. Não foram repetidos os 342 testes históricos.

**Conclusão:** correção **validada em nível integrado** para o contrato exercitado: escopo regional, ausência de dado e fallback legado, além da rota real com migrações. A suíte cobre um município no cenário com dados; validação de agregação regional entre múltiplos municípios continua sendo um caso futuro distinto.

## Investigação de `precipitacao_24h_municipios`

- **Origem:** `DashboardService._refresh_current_weather()` inicia um mapa de DTOs por ciclo e armazena o retorno de `WeatherService.update_current_weather()` por município; em exceção, o município fica ausente. `_build_canonical_weather_context()` percorre os municípios cadastrados, seleciona DTOs não nulos e constrói `precipitation_24h_values` a partir de `precipitation_24h_mm`, com alias `precipitacao_24h`. Conversão inválida ou ausência vira `None`; zero é preservado como `0.0`.
- **Regra atual:** `KPIService` define `precipitacao_24h_municipios` como `len(precipitation_24h_values)`. Portanto, o campo conta DTOs não ausentes, inclusive DTOs cuja precipitação de 24h é `None`; exclui municípios sem DTO; conta zero como valor presente. Ele não conta exclusivamente precipitações válidas.
- **Agregação separada:** `DashboardService.aggregate()` devolve média somente se houver um valor para cada município cadastrado e nenhum deles for `None`. Zero participa da média. DTO ausente reduz o comprimento da lista; DTO presente com precipitação ausente gera `None`; ambos deixam a agregação regional indisponível. Essa regra é coerente com o contrato all-or-nothing já documentado e não converte ausência em zero.
- **Semântica confirmada:** `precipitacao_24h_total_municipios` representa municípios cadastrados; `precipitacao_24h_municipios`, apesar do nome, representa municípios com DTO corrente não nulo. Não existe campo separado de contagem de valores válidos de precipitação.
- **Consumidores:** a busca pelo identificador exato encontrou apenas a atribuição em `KPIService` e o default em `_empty()`. `DashboardService` inclui o dicionário no contexto; `DashboardFacade` o transporta; a rota de `dashboard/urls.py` renderiza somente `home_v3.html`. O template usa `kpis.precipitacao` para o valor 24h, mas não consome o contador; JS, gráficos, alertas e explicações não têm referência explícita ao campo. Não foi identificado endpoint JSON ou consumidor backend adicional.
- **Impacto:** embora o nome possa sugerir contagem de leituras válidas, não há impacto funcional ou visual comprovado: o campo não é consumido downstream. A média continua indisponível corretamente se faltar um valor; a mensagem do KPI se baseia no valor `precipitacao`, não nessa contagem. A contagem não foi usada em alertas, cobertura visível ou gráficos.
- **Decisão:** nenhuma inconsistência funcional comprovada; código e componentes permanecem inalterados. Não adicionar campo redundante. Os testes de contrato abaixo foram acrescentados para comprovar a regra regional. Se a cobertura vier a ser exposta ao usuário, definir antes se ela conta DTOs recebidos ou valores válidos e então alinhar o nome/contrato.

### Cobertura regional entre municípios

Antes desta continuidade, não havia teste direto de `_build_canonical_weather_context()` com vários municípios. Os testes de `AgroClimateIndicatorService` cobriam conversão de zero/ausência; o teste de integração do mapa cobria dado municipal ausente; a rota integrada anterior exercitou um município com dados. Nenhum cobria a média regional all-or-nothing.

Foi adicionado `dashboard/services/tests/test_dashboard_regional_precipitation_contract.py`, usando DTOs e municípios em memória, sem banco nem chamadas externas. A agregação existente é **média aritmética**, não soma: só produz valor quando cada município cadastrado tem DTO e precipitação numérica. `None` nunca é substituído por zero. Zero observado é válido e participa da média.

| Cenário | Resultado esperado | Resultado obtido | Municípios recebidos / válidos |
|---|---|---|---|
| Três precipitações positivas: 3, 6, 12 mm | Média 7 mm | 7 mm | 3 / 3 |
| Positiva e zero: 0, 3, 6 mm | Média 3 mm | 3 mm | 3 / 3 |
| DTOs com 3, `None`, 6 mm | Agregado `None`; não ignorar valor ausente | `None`; valores `[3, None, 6]` | 3 / 2 |
| DTO ausente para município C; A=3, B=6 mm | Agregado `None`; não calcular média parcial | `None`; valores `[3, 6]` | 2 / 2, de 3 cadastrados |
| DTO presente, sem campo de precipitação, entre 3 e 6 mm | Agregado `None`; DTO conta como recebido | `None`; valores `[3, None, 6]` | 3 / 2 |
| Três DTOs, todos com precipitação `None` | Agregado `None` | `None`; valores `[None, None, None]` | 3 / 0 |

O campo `municipalities_available` conta DTOs recebidos; valores válidos para precipitação foram contados separadamente nos asserts, sem criar campo de produção. O critério de completude municipal e a coerência da média foram confirmados nos seis casos.

**Validação:** `manage.py test dashboard.services.tests.test_dashboard_regional_precipitation_contract --verbosity 2` — **6 testes aprovados**, verificação de sistema sem issues; o runner confirmou que o alias `default` não era necessário. Nenhum banco foi acessado ou alterado. A integração não foi repetida: não houve alteração funcional e o método testado foi exercitado diretamente; a integração de rota anterior permanece como evidência separada de um município.

**Conclusão da atividade:** a regra atual está correta para os cenários exigidos. Nenhum defeito funcional foi comprovado e nenhum código de produção foi alterado. A cobertura anterior e complementar está agora registrada, mantendo a média regional distinta da soma.

## Validação da agregação regional de temperatura

- **Origem e campos:** `WeatherService.update_current_weather()` retorna `WeatherDTO`; o provider Open-Meteo preenche `temperature` de `current.temperature_2m`. `_refresh_current_weather()` coleta DTO por município em cada ciclo. `_build_canonical_weather_context()` lê primeiro `temperature`, aceitando `temperatura` como alias de compatibilidade.
- **Semântica:** o campo regional é a média aritmética das temperaturas atuais dos municípios monitorados. Não calcula mínima nem máxima regionais. Mínimas históricas usadas em geada são outro indicador. O cartão V3 é rotulado “Temperatura média”; o mapa e a classificação térmica mantêm temperatura municipal.
- **Cobertura:** a média regional exige DTO e temperatura válida para todos os municípios cadastrados; não calcula média de subconjunto. `municipality_count` mede cadastro, `municipalities_available` mede DTOs não nulos e `all_municipalities_available` mede cobertura de DTOs. Temperatura `None` ou inválida pode deixar o indicador indisponível mesmo com DTOs para todos.
- **Validade:** zero Celsius é uma medição válida. `None`, atributo ausente ou valor incompleto não vira zero. A classificação térmica já rejeitava booleanos e valores não finitos; o agregador convertia por `float()` e aceitava `NaN`/infinito, podendo gerar KPI `nan`/`inf`. Esse defeito foi reproduzido e corrigido com validação finita restrita ao agregado regional de temperatura. Outros agregados não foram alterados.
- **Consumidores:** `KPIService` transporta o agregado para `temperatura_media`; o template `home_v3.html` mostra o valor ou `--`; os gráficos usam o KPI diário; a temperatura do mapa continua por município. Os mínimos históricos para geada permanecem separados.

| Cenário | Esperado | Obtido | Cobertura DTO / temperatura válida |
|---|---|---|---|
| Todos válidos: 10, 20, 30 °C | Média 20 °C, diferente de mínimo/máximo | 20 °C | 3/3 |
| Cobertura parcial, dois DTOs válidos de três | `None`; não usar média parcial | `None` | 2/2 DTOs; 2/3 municípios |
| Zero com 10 e 20 °C | Média 10 °C | 10 °C | 3/3; zero contado como válido |
| Um DTO com temperatura `None` | `None`, embora os três DTOs existam | `None` | 3/2 |
| DTO ausente | `None`, cobertura incompleta | `None` | 2/2 DTOs; 2/3 municípios |
| DTO presente sem campo de temperatura | `None`; DTO recebido não equivale a medição válida | `None` | 3/2 |
| Valores válidos junto a município sem informação | `None`; não ocultar a lacuna | `None` | Conforme DTOs recebidos; sem média parcial |
| Todos os DTOs com temperatura `None` | `None`, sem substituição por zero | `None` | 3/0 |
| Nenhum DTO no ciclo | Contexto canônico ausente | `None` | 0/0 |
| `NaN`, `+∞`, `−∞` ou booleano | Inválido para temperatura; agregado `None` | `None` para todos os casos | DTO recebido, leitura inválida |

**Defeito e correção:** antes da correção, teste de regressão falhou nos três casos não finitos (`NaN`, `+∞`, `−∞`), pois o agregador os retornava. `DashboardService` agora exclui booleanos e converte somente valores finitos para a lista de temperaturas; a regra all-or-nothing permanece. Não foram alterados a fonte, o DTO, a regra de precipitação ou os componentes visuais.

**Cobertura anterior:** não existia teste direto com múltiplos municípios para a média de temperatura. Testes prévios cobriam classificação, propagação de um município e disponibilidade geral, mas não cobertura regional parcial.

**Testes focados:** `manage.py test dashboard.services.tests.test_dashboard_regional_temperature_contract --verbosity 2` — **9 testes aprovados**, incluindo todos os cenários acima e os quatro valores não finitos/booleano; alias de banco `default` não utilizado.

**Integração:** `dashboard.services.tests.test_dashboard_kpi_availability` — **6 testes aprovados** em banco exclusivo `test_agroclima_dashv3_temperature_20261217_01`. Consulta prévia read-only confirmou que o nome não existia. Runner com `--keepdb --noinput`; banco dedicado foi mantido. Consulta posterior confirmou `test_agroclima` e o banco dedicado anterior ainda presentes; `test_agroclima_test` continuou ausente. Nenhum banco existente foi removido ou substituído.

**Decisão:** agregação regional e cobertura parcial estão corretas; foi corrigido somente o tratamento de valores não finitos da temperatura regional. Não foi repetida a suíte histórica de 342 testes. Próxima prioridade de investigação: os campos regionais restantes usam a conversão genérica que aceita `NaN`/infinito; verificar primeiro se umidade, ETo, vento, nebulosidade ou precipitação podem propagar valores não finitos ao Dashboard antes de recomendar novas mudanças. Essa é uma hipótese de risco a validar, não um defeito já declarado.

## Cadeia científica de granizo

- `core/intelligence/hail_scientific_dataset_builder.py` já cruza dados meteorológicos RAW com rótulos independentes por timestamp UTC e coordenada requisitada; exige respostas/variáveis/unidades e preserva rótulos confirmados, controle e incertos.
- `core/intelligence/hail_scientific_validation.py` faz validação descritiva, sem gerar limiar operacional nem homologar o indicador.
- Evidência de RUN: `research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/EXECUCOES_REAL_V1/20261201T010000Z/manifesto_execucao_real_run_cape.json` registra Andradas/IBGE 3102605, RUN solicitado `2026-12-01T01:00:00Z`, HTTP 400, `gate_state=BLOQUEADO`, `acquisition_enabled=false`, `scientific_homologation_granted=false`, erro `HTTPError 400`. A resposta original tem SHA-256 `a7c92cb9c4a38ea06b14de3860198a75cce1287dd8e96a8d2bedb6057dfec85a`.
- `evidencia_disponibilidade_run_real.json` registra `available=false`; `evidencia_identidade_celula_run_real.json` registra `physical_cell_id=PENDENTE_DOCUMENTACAO_DA_GRADE`, coordenadas centrais/CRS/resolução ausentes e `identity_status=NAO_COMPROVADA`.
- Próximo avanço científico depende de RUN CAPE válido com proveniência/identidade espacial verificáveis e conjunto independente de eventos confirmados e controles com adequação temporal/espacial. Não reimplementar os serviços e não alterar P9/P10/P11 congelados.

## Preservação e baseline

- Antes desta entrega, a consulta `git diff --name-only` mostrou quatro caminhos rastreados já modificados: `.gitignore`, `core/intelligence/hail_project_context_contract.py`, `core/intelligence/rules/hail_potential_rule.py` e `core/intelligence/test_hail_potential_rule.py`. Eles foram mantidos intocados.
- Na entrega da precedência canônica foram alterados `dashboard/services/kpi_service.py` e `dashboard/services/tests/test_eto_chart_regression.py`. Na continuidade de precipitação, somente foi acrescentado `dashboard/services/tests/test_dashboard_regional_precipitation_contract.py`. Nesta entrega, a guarda de temperatura foi corrigida em `dashboard/services/dashboard_service.py` e os contratos ficaram registrados em `dashboard/services/tests/test_dashboard_regional_temperature_contract.py`. Os quatro arquivos rastreados anteriores permaneceram intocados. Não foram executados staging, commit, push, merge, rebase, reset, clean, restore ou aplicação de patches.
- Não houve nova enumeração dos 605 caminhos, nem nova classificação dos 160, execução dos verificadores V5/V8 ou dos 342 testes históricos.
- A reconciliação permanece suspensa enquanto o conteúdo dos diretórios inacessíveis, em especial os da área `modo_c`, não puder ser avaliado. Nenhum conteúdo foi descartado.

## Em execução e próximas entregas

| Frente | Estado | Próximo resultado necessário |
|---|---|---|
| Estabilização local | Bloqueada por dependência externa | Responsável confirmar o caminho `modo_c` que falta, se houver, e autorizar leitura/listagem mínima; depois inventariar somente os caminhos liberados e confrontar hashes. |
| Dashboard V3 | Chuva regional validada; média de temperatura validada com 9 testes de contrato e 6 testes integrados; guarda de valores não finitos corrigida | Próximo: auditar valores não finitos nos outros campos regionais; depois FRI/geadas, pressão hídrica, histórico e eventos com origens confirmadas. |
| Granizo | Experimental; gate científico bloqueado | Obter RUN válido e evidência independente pareada; documentar proveniência e identidade espacial antes de qualquer homologação. |

**Decisão executiva:** desenvolvimento funcional avançou com correção de contrato regional no Dashboard. O bloqueio de acesso não impede mudanças independentes e reversíveis; a reconciliação do repositório e a homologação científica continuam condicionadas às evidências externas indicadas.

## Auditoria transversal de valores não finitos nos agregados regionais

Auditoria concentrada nos caminhos numéricos efetivamente usados pelo Dashboard V3 e nas composições agroclimáticas associadas. A regra de temperatura já validada anteriormente foi preservada; as correções desta etapa trataram os demais escalares regionais, os números consumidos pelos gráficos e as entradas climáticas da regra de geada.

| Agregado / serviço | Origem e consumidores verificados | `None`, não finitos, zero e extremos | Cobertura / resultado | Classificação |
|---|---|---|---|---|
| Temperatura regional — `DashboardService._build_canonical_weather_context()` | DTOs de clima corrente; KPI de temperatura média e componentes do Dashboard | A guarda finita já existente rejeita `None`, booleano, NaN e infinitos; zero e números finitos permanecem válidos | Média aritmética exige valor válido em todos os municípios; indisponível para cobertura incompleta | **CORRETO** (correção e cobertura registradas na seção anterior) |
| Precipitação 1h/24h, umidade, ETo, vento e nebulosidade — mesmo agregador | Campos do DTO corrente; KPIs/contexto regional e valores correntes encaminhados aos gráficos | O conversor genérico aceitava NaN/infinito por `float()` e booleano como número; agora rejeita esses valores e preserva zero e valores finitos, inclusive extremos representáveis | Média regional exige valor válido em todos os municípios; qualquer valor inválido deixa apenas o indicador correspondente indisponível, sem média parcial | **DEFEITO COMPROVADO**, corrigido nesta etapa |
| Séries e resumos de gráficos — `ChartService._valid_numbers()` | Observações correntes e dados históricos por meio do `HistoryService`; alimentação das séries e dos resumos de período | O filtro aceitava NaN/infinito e booleano; agora exclui esses valores junto com ausentes/não conversíveis. Zero e números finitos continuam incluídos | O serviço mantém a regra anterior de filtrar observações inválidas; não converte ausência em zero nem impõe completude municipal onde o contrato do gráfico não a exigia | **DEFEITO COMPROVADO**, corrigido nesta etapa |
| Acumulados de precipitação histórica 7d/30d — `HistoryService._precipitation_accumulated_days()` | Médias diárias regionais de `HistoricalWeatherDaily`, somadas em janelas completas; KPI regional de precipitação acumulada | `None` já bloqueava a janela, mas NaN/inf eram somados e retornados; agora qualquer dia inválido ou total não finito torna o indicador indisponível. Zero diário permanece válido | Exige registro para todas as datas; soma médias diárias, sem completar lacunas com zero. Valores diários finitos cuja soma transborde também resultam em indisponibilidade | **DEFEITO COMPROVADO**, corrigido nesta etapa |
| Indicadores agroclimáticos derivados — `AgroClimateIndicatorService` e classificação térmica | Valores numéricos do contexto meteorológico, consumidos pela classificação/indicadores | Validador existente rejeita booleano e não finitos; `None` não produz indicador e zero é tratado como observação válida conforme o indicador | Sem agregação municipal regional própria identificada neste serviço | **CORRETO**; testes existentes de valores não finitos executados |
| FRI e regra de geada — `FrostRule` / `FrostRiskService` | Temperatura, umidade, vento, nebulosidade e altitude no contexto municipal; saída FRI, severidade, confiança e fatores | Antes, `-inf` em temperatura entrava na faixa de geada, NaN/inf eram contados como dados disponíveis e podiam alterar confiança. Agora entradas climáticas não finitas, booleanas ou não conversíveis são tratadas como indisponíveis; zero e extremos finitos mantêm os limiares normais | Regra municipal ponderada; não é média regional. A indisponibilidade de um insumo não reduz a pontuação por esse insumo e também não conta como evidência disponível | **DEFEITO COMPROVADO**, corrigido nesta etapa |
| Frequência e métricas históricas de geada | `HistoricalClimateIndicatorService` valida os números históricos antes de compor as evidências entregues ao contexto | Conversores históricos rejeitam NaN/infinitos; ausências permanecem sem observação válida. A fronteira interna de `_history_score` não tem validação finita própria | Evidência por município, separada da média de temperatura corrente; caminho upstream observado sanitiza os dados | **DEFICIÊNCIA DE COBERTURA DE TESTES** na fronteira da regra; sem propagação comprovada no fluxo atual |
| Pressão hídrica regional | `HydricBalanceService` valida números finitos; `HydricPressureRegionalService` preserva/deduplica resultados municipais categóricos e contabiliza estados, sem calcular média numérica regional | Balanço rejeita entradas não finitas; pressão regional não agrega floats. `None`/resultado incompleto não passa a validação categórica; zero observado é mantido no balanço conforme a regra hidrológica | Composição exige ao menos quatro resultados municipais válidos; não inventa classificação média regional | **CORRETO** |
| Indicadores horários de execução única | `SingleRunHourlyIndicatorService` | `_finite_number` rejeita entradas não finitas e conversão inválida; zero é mantido | Agregação/contagem limita-se às observações válidas daquela execução | **CORRETO** |
| Validação científica de granizo | Validador científico de valores e proveniência, sem KPI/agregado operacional novo nesta trilha | Validação usa `isfinite`; dados ausentes não viram zero | Estatística descritiva separada dos agregados operacionais do Dashboard | **CORRETO** para o escopo numérico desta auditoria; gate científico continua bloqueado pelas evidências já registradas |

### Defeitos reproduzidos e mudanças

1. `DashboardService.dto_value()` aceitava `NaN`, `+inf`, `-inf` e booleanos nos agregados de precipitação, umidade, ETo, vento e nebulosidade. A conversão foi endurecida no ponto comum, mantendo o contrato all-or-nothing por indicador. A média continua aritmética, com escala intermediária para evitar transbordamento quando o resultado matemático ainda é representável. Não houve mudança nos campos, aliases ou critério de cobertura.
2. `ChartService._valid_numbers()` admitia os mesmos valores inválidos, que podiam contaminar médias e resumos de gráficos. Agora somente números finitos não booleanos são enviados ao cálculo. A filtragem de amostras e o comportamento de dados incompletos permanecem como antes.
3. `HistoryService._precipitation_accumulated_days()` somava médias diárias sem validar finitude. A janela 7d/30d agora retorna `None` se um dia não for finito ou se a soma transbordar, em conformidade com a regra existente de janela completa e ausência de estimativas.
4. `FrostRule.evaluate()` pontuava `-inf` como temperatura abaixo de zero e aumentava a confiança por entradas não finitas. As cinco entradas climáticas numéricas da regra agora passam por validação finita antes da pontuação e da contagem de disponibilidade. Pesos, faixas, classificação e contrato de saída não foram alterados.

Zero continua válido nos agregados e nas regras. Ausência, valor inválido e dado não conversível não são substituídos por zero. Valores extremos finitos não são limitados artificialmente por esta correção; as regras existentes continuam aplicando seus próprios limiares. Não foi identificada soma regional de precipitação: a composição corrente usa média aritmética sob cobertura completa, conforme contrato registrado anteriormente.

### Testes e integração

- Adicionado `dashboard/services/tests/test_dashboard_non_finite_aggregates.py`: cobre NaN, sinais de infinito e booleano nos seis agregados escalares, zero, valores extremos finitos (incluindo média de valores máximos representáveis) e o filtro dos números dos gráficos.
- Adicionado `clima/services/tests/test_history_precipitation_finite.py`: cobre NaN e infinitos nas janelas 7d/30d, zero e transbordamento da soma de valores diários finitos.
- Adicionado `core/intelligence/test_frost_rule_finite_inputs.py`: cobre NaN e os dois infinitos nas entradas climáticas do FRI, exclusão da confiança/disponibilidade, `-inf` sem pontuação artificial de geada, zero e número extremo finito.
- Execução focada consolidada: `clima.services.tests.test_history_precipitation_finite`, `dashboard.services.tests.test_dashboard_non_finite_aggregates`, `dashboard.services.tests.test_eto_chart_regression`, `dashboard.services.tests.test_agroclimate_indicator_service` e `core.intelligence.test_frost_rule_finite_inputs` — **30 testes aprovados**, sem issues no system check.
- Integração pertinente: `dashboard.services.tests.test_dashboard_kpi_availability` — **6 testes aprovados** em `test_agroclima_dashv3_nonfinite_20261217_01`, criado após consulta read-only confirmar a inexistência do nome. A execução subsequente reutilizou e preservou esse banco isolado. Nenhum banco preexistente foi removido ou substituído.
- Não foi repetida a suíte histórica de 342 testes nem as validações já aprovadas de temperatura e precipitação. Não houve operações Git de escrita.

### Decisão e próxima prioridade

Os agregados numéricos operacionais auditados não apresentam mais caminho conhecido de propagação de NaN/infinito pelos pontos corrigidos. Indicadores agroclimáticos, balanço/pressão hídrica e validação científica de granizo já possuem guardas finitas nos serviços de origem. O FRI recebeu correção para os insumos climáticos municipais. A fronteira de métricas históricas dentro de `FrostRule._history_score` ainda depende da sanitização feita por `HistoricalClimateIndicatorService`; não foi reproduzida propagação no fluxo atual e não se alterou essa semântica nesta etapa.

**Próxima prioridade funcional:** validar o caminho paralelo de evidência histórica em `KPIService._get_historical_frost_context()`. A auditoria da fronteira com o FRI foi concluída abaixo e encontrou defeitos reproduzíveis nos componentes efetivamente usados pelo mapa.

## Validação da fronteira histórica de geadas com o FRI

### Contrato e origem efetivos

A inspeção confirmou que **não existe uma transferência direta** dos campos de geada de `HistoricalClimateIndicatorService` para `FrostRule._history_score`.

- `HistoricalClimateIndicatorService.calculate()` recebe séries diárias do `HistoryService`; `_valid_series()` converte e retém somente temperaturas finitas não booleanas. Seus indicadores de frequência crítica usam temperaturas em °C e retornam percentual (0–100), com `None`/zero dias válidos quando não há amostra válida. O resultado é anexado como `map_point["historical_indicators"]` e não é a fonte dos campos quantitativos de geada usados pelo FRI.
- O FRI recebe `historical_frost`, `historical_total_days`, `historical_frost_days`, `historical_frost_frequency`, `historical_frost_episodes` e `historical_min_temperature` no contexto montado por `DashboardService._attach_frost_intelligence()`.
- A fonte real desses seis campos é o resumo separado que `DashboardService._attach_climate_data()` monta a partir de `HistoricalWeatherDaily.temperatura_minima`, agrupando registros por município. Temperaturas mínimas válidas em °C com valor `<= 0` contam como dias com geada. `total_days` e `frost_days` são contagens inteiras; `frequency` é fração adimensional `frost_days / total_days`, no intervalo `[0,1]`; `episodes` é contagem inteira de episódios consecutivos; a mínima histórica é °C e serve à explicabilidade.
- Ausência de qualquer mínima válida significa histórico desconhecido: os seis campos permanecem `None`. Com observação válida sem geada, `historical_frost=False`, `total_days > 0`, `frost_days=0` e `frequency=0.0` são evidência observada de ausência de geada, distinta de desconhecido.

### Auditoria e decisão por componente

| Componente / caminho | Verificação | Classificação e decisão |
|---|---|---|
| `HistoricalClimateIndicatorService._valid_series()` | Rejeita `None`, booleano, não conversível, NaN e ±inf; zero e valores finitos são mantidos. Seus indicadores são separados dos campos quantitativos históricos do FRI. | **CORRETO**; teste direto acrescentado para amostra mista e frequência crítica. |
| `DashboardService._attach_climate_data()` — montagem da evidência de geada | Antes, o total era incrementado antes da conversão finita. Um registro com mínima NaN podia virar contagem total 1, zero geadas e frequência 0, isto é, uma falsa observação sem geada; registros somente não finitos não preservavam desconhecido. | **DEFEITO COMPROVADO**, corrigido: só mínimas finitas entram em contagens/mínimas/eventos; se nenhuma mínima finita existir, os campos de geada retornam `None`. |
| `FrostRule._history_score()` — proteção de entrada direta | NaN/inf em `frost_days` podiam ser interpretados como contagem positiva e causar erro ao formatar detalhes; `frequency=+inf` era limitado a 1 e podia produzir a pontuação histórica máxima. Flags não booleanas, como NaN, também eram contadas como evidência disponível na confiança geral. | **DEFEITO COMPROVADO**, corrigido: validação finita de métricas, contagens não negativas inteiras, frequência limitada ao domínio `[0,1]`, consistência `frost_days <= total_days` e flag histórica estritamente booleana. Entradas inválidas viram indisponíveis; contagens válidas permitem derivar a frequência quando a frequência fornecida é inválida. |

A regra preserva a distinção semântica: histórico ausente não produz fator de geada nem aumenta confiança; `historical_frost=False` continua sendo evidência válida de que houve observação sem ocorrência e conta como disponibilidade; `historical_frost=True` continua sendo evidência válida de ocorrência. Métricas quantitativas válidas podem compor pontuação conforme a regra atual. Campos inválidos não criam ocorrência, fator, pontos ou confiança. A arquitetura, os nomes e o formato de saída foram preservados.

### Cenários e validação

Os testes diretos cobrem histórico inteiramente ausente; dados finitos coerentes; zero observado; NaN, +inf e -inf em contagens/frequência; combinações de campo válido com inválido; frequência fora de `[0,1]`; contagens booleanas, fracionárias ou contraditórias; mínima finita em °C; sinalizador histórico não booleano; e efeito separado na pontuação histórica e na confiança.

Também se testou o fluxo real de montagem do `map_point`: amostra apenas com mínimas não finitas permanece desconhecida; numa amostra com registros inválidos e uma mínima válida de `-1 °C`, somente a observação válida conta como dia de geada, com total 1, geadas 1 e frequência 1.0.

- `dashboard.services.tests.test_frost_history_boundary` — **8 testes aprovados**.
- `dashboard.services.tests.test_dashboard_service_indicadores_fase2_integracao` — **6 testes aprovados**, validando a integração de enriquecimento e fluxo dos pontos do Dashboard.
- `dashboard.services.tests.test_dashboard_kpi_availability` — **6 testes aprovados** em banco dedicado. A consulta read-only confirmou previamente que `test_agroclima_frost_history_20261217_01` não existia; o banco foi criado para a execução e preservado. Nenhum banco anterior foi removido ou substituído.
- Total desta atividade: **20 execuções de teste aprovadas**. Não foram repetidos os 342 testes históricos nem os 36 testes focados/integrados da auditoria anterior.

### Resultado

**DECISÃO: DEFEITO COMPROVADO E CORRIGIDO.** A sanitização de `HistoricalClimateIndicatorService` é suficiente para suas próprias séries, mas não era a proteção da evidência de geada consumida pelo FRI, pois ela vem de um resumo independente em `DashboardService`. A regra agora também se protege contra chamadas diretas com valores inválidos. Os dois pontos efetivos estão cobertos por regressões.

Arquivos funcionais alterados: `dashboard/services/dashboard_service.py` e `core/intelligence/rules/frost_rule.py`. Arquivo de testes acrescentado: `dashboard/services/tests/test_frost_history_boundary.py`. Este acompanhamento é o único documento atualizado. Não houve operação Git de escrita; as demais alterações locais e os quatro arquivos rastreados anteriormente modificados foram preservados.

**Próxima prioridade técnica:** esclarecer se frequências e contagens históricas municipais devem representar registros válidos ou datas únicas quando há mais de uma estação/provedor no mesmo município. O banco consultado não apresentou datas duplicadas entre estações; o esquema permite múltiplas estações por município, então não foi alterada a semântica de contagem nesta etapa.

## Auditoria de `KPIService._get_historical_frost_context()`

### Origem, contrato e consumidores

`KPIService._get_historical_frost_context(municipio)` consulta os registros persistidos de `HistoricalWeatherDaily` associados ao município, ordenados por data. Não consulta `HistoricalClimateIndicatorService`, não compartilha o resumo produzido por `DashboardService._attach_climate_data()` e não é a fonte dos campos de geada enviados pelo mapa à `FrostRule`. É uma composição independente usada por `KPIService.get_kpis()`.

O método conta registros com mínima válida, em °C. Cada registro com `temperatura_minima <= 0` conta como observação de geada; acima de zero conta como observação válida sem geada. `historical_frost_frequency` é fração entre 0 e 1; `historical_frost_episodes` conta datas de geada agrupadas por continuidade diária; `historical_min_temperature` é a menor mínima válida em °C. `None` não entra no denominador. Se nenhum registro válido existir, todos os seis campos permanecem `None`. Se houver dados válidos e nenhum dia com geada, o resultado é `False`, contagens zero e frequência `0.0`, representando ausência observada, não ausência de informação.

`get_kpis()` transporta esses seis campos sem conversão adicional para seu dicionário de retorno. A busca por consumidores encontrou esses campos no serviço e em testes, sem referência direta nos templates ou JavaScript de apresentação dos KPIs. O cartão de geadas atual usa o resumo do gráfico; o popup municipal usa o resumo paralelo de `DashboardService` e renderiza histórico indisponível quando `historical_total_days` não é finito ou positivo. Portanto, não foi comprovado impacto visual direto desses seis campos do payload KPI; eles continuam parte do contrato de retorno do backend. O resultado da correção protege esse contrato e seus consumidores backend.

### Achados e classificação

| Achado | Evidência | Classificação e decisão |
|---|---|---|
| `None` e mínimas ausentes | Já eram ignoradas. Sem qualquer mínima válida, os campos retornam `None`; um dia válido acima de 0 °C produz `False`, total positivo, zero dias de geada e frequência 0.0. | **CORRETO**; sem alteração semântica. |
| Zero observado | `0 °C` satisfaz o critério documentado `temperatura_minima <= 0 °C` e conta como geada. | **CORRETO**; coberto diretamente. |
| NaN, `+inf`, `-inf` e booleanos | `_to_float()` converte NaN/inf sem erro e não rejeita booleanos. Esses valores entravam em `total_days`; `-inf` também satisfazia `<= 0` e podia criar ocorrência, enquanto a série somente inválida podia resultar em `historical_frost=True`. | **DEFEITO COMPROVADO**, corrigido localmente: a mínima precisa ser numérica finita e não booleana antes de entrar em contagens, frequência, episódios ou mínima histórica. O conversor global não foi alterado. |
| Propagação ao retorno KPI | `get_kpis()` copia os seis valores calculados para o payload. O teste com registros inválidos confirma que o payload agora preserva `None`, sem inventar dia sem geada. | **CORRETO** após a correção; contrato de retorno preservado. |
| Contagem de registros versus datas únicas | A constraint do modelo é única por estação/data e há uma estação por município/provedor; o método consulta todos os provedores. O banco consultado retornou zero combinações município/data com mais de uma estação contendo mínima válida, mas o esquema permite essa situação. | **NECESSITA INVESTIGAÇÃO** quanto à semântica futura de “dias” sob múltiplos provedores; não há duplicidade observada no banco e a documentação atual descreve contagem de registros. Não foi alterada a regra. |

O ajuste não duplica a sanitização da regra FRI: `KPIService` filtra o valor persistido antes de compor suas próprias evidências, enquanto `FrostRule` continua protegendo sua fronteira direta de entrada. `None` só vira `False` quando existe ao menos uma mínima finita observada acima de 0 °C.

### Testes e preservação

- Antes da correção, `dashboard.services.tests.test_kpi_frost_history_integrity` falhou em dois casos: registros só com valores não finitos criavam `historical_frost=True`, e a amostra mista contava cinco entradas em vez das duas mínimas finitas. Isso reproduziu o defeito.
- Após a correção, o mesmo módulo aprovou **6 testes**: histórico vazio/invalidado, zero e valores finitos, amostra mista, dia válido sem geada, preservação de `None` no payload e efeito dos inválidos no payload efetivo de `get_kpis()`.
- Integração pertinente: `dashboard.services.tests.test_frost_data_availability` e `dashboard.services.tests.test_dashboard_kpi_availability` — **12 testes aprovados** em conjunto. O banco exclusivo `test_agroclima_kpi_frost_integrity_20261217_01` foi confirmado ausente por consulta read-only antes da execução e presente depois; foi preservado. Nenhum banco existente foi removido ou substituído.
- Total após a correção: **18 testes aprovados**. Não foram repetidos os 342 testes históricos, os 36 testes da auditoria transversal nem a suíte de 8 testes da fronteira anterior. Não houve operação Git de escrita.

### Resultado

**DECISÃO: DEFEITO COMPROVADO E CORRIGIDO.** A deficiência era local ao filtro deste método. Alterado somente `dashboard/services/kpi_service.py` na produção; acrescentado `dashboard/services/tests/test_kpi_frost_history_integrity.py`; este acompanhamento foi o único documento atualizado. As alterações locais anteriores, inclusive os quatro arquivos rastreados preexistentes, foram preservadas.

**Próxima prioridade técnica:** validar o contrato de contagem por data quando fontes múltiplas coexistirem para o mesmo município. O esquema admite mais de uma estação/provedor, mas a consulta read-only ao banco corrente não encontrou datas repetidas; definir essa semântica antes de mudar contagens ou frequências.

## Consolidação e validação — 2026-12-17

- SHA anterior: `d2e3cf1e685753dbbbe86daa816811100b42b296`. SHA da branch remota após `fetch`: idêntico; nenhum commit remoto novo.
- Preservação: 627 arquivos copiados com caminhos relativos. Manifesto `MANIFEST_SHA256.json`; verificação independente confirmou 627 tamanhos e SHA-256 válidos, zero divergências. Cópia em `%TEMP%\agroclima_recovery_20261217_212805`.
- Arquivos incluídos: `.gitignore`; correções em `clima/services/history_service.py`, `core/intelligence/hail_project_context_contract.py`, `core/intelligence/rules/frost_rule.py`, `core/intelligence/rules/hail_potential_rule.py`, `dashboard/services/chart_service.py`, `dashboard/services/dashboard_service.py` e `dashboard/services/kpi_service.py`; regressões diretamente associadas; `dashboard/migrations/0001_initial.py` (necessária, `makemigrations --check --dry-run` sem alterações); este documento.
- Validação executada: `manage.py check` sem issues; `manage.py makemigrations --check --dry-run` sem alterações; 49 testes focados aprovados com `--keepdb --noinput`; `git diff --cached --check` sem erros. Nenhum banco existente foi removido ou substituído.
- Artefatos não funcionais, backups e evidências foram preservados fora do commit na cópia integral.
- Commit funcional de consolidação publicado: `2c47f529e0309832de244dc0beff07fedde40c2e`. SHA remoto verificado após push: idêntico. O HEAD local após esta atualização documental será o commit seguinte, também publicado na mesma branch.
- **Limitação externa:** o inventário legível registrou 91 diretórios inacessíveis; seus arquivos internos não podem ser classificados nem ter recuperação confirmada até existir acesso de leitura/listagem. A cópia em `%TEMP%\agroclima_recovery_20261217_212805` cobre 627 arquivos acessíveis e verificados, não o conteúdo oculto desses diretórios. Permanecem 401 entradas untracked visíveis no workspace, preservadas fora dos commits; sua classificação completa não foi concluída.
- **Inicialização local:** `manage.py check` passou. O servidor foi iniciado para validação HTTP, mas `127.0.0.1:8765` recusou conexão no sandbox; não foi possível confirmar a resposta HTTP. Nenhum processo servidor foi deixado em execução.

## Validação operacional e dependências locais — 2026-12-17

### Rotas e execução HTTP

- `agroclima/urls.py` inclui `dashboard.urls` na raiz e `clima.urls` em `clima/`. `dashboard/urls.py` mapeia `""` para `dashboard.views.home`, portanto a rota do Dashboard é `GET /`. `clima/urls.py` mapeia `single-run/forecast/` para `clima.views.single_run_forecast`, portanto a rota real é `GET /clima/single-run/forecast/`.
- Antes da inicialização, `127.0.0.1:8765` estava livre. O servidor foi iniciado nesta execução com `.venv\Scripts\python.exe -u manage.py runserver 127.0.0.1:8765 --noreload`. Log: system check sem issues; Django 6.0.6; servidor anunciou `http://127.0.0.1:8765/`.
- As duas requisições foram tentadas. `GET /`: sem código HTTP; conexão recusada pelo ambiente (`Impossível conectar-se ao servidor remoto`). `GET /clima/single-run/forecast/`: mesmo resultado. Não houve registros de requisição no log Django porque as conexões não chegaram ao servidor.
- O startup avisou que existe uma migration não aplicada para `dashboard`. Nenhuma migration foi executada e o banco não foi alterado. O processo iniciado nesta execução foi encerrado por Ctrl+C; a verificação posterior confirmou a porta livre.

### Dependências e demais untracked examinados

- **Dependência de renderização confirmada:** `dashboard/templates/dashboard/home_v3.html` inclui `dashboard/components/hydric_pressure_panel.html` e aponta para `dashboard/css/hydric_pressure_panel.css`. O componente e a folha de estilo estão untracked. O template é necessário para a renderização do Dashboard; a ausência dele causa falha de template. O CSS é necessário para a apresentação do painel. O template consome o contexto regional que `DashboardService` já monta.
- **Schemas CAPE:** os quatro JSON schemas em `schemas/pvca01-1-cape/` definem contratos para validação científica e ferramentas de governança. Não foram identificados como imports ou arquivos carregados pelo caminho HTTP do Dashboard ou de `single_run_forecast`; classificá-los como artefatos desse fluxo, não como dependências das duas rotas testadas.
- **Backups, fixtures, testes, documentação e evidências:** não são carregados pelas rotas verificadas; permanecem preservados sem staging ou alteração. Não foi feita nova varredura geral.

**Resultado:** a inicialização do Django ocorreu, mas a validação funcional HTTP ficou bloqueada pelo isolamento de rede local do sandbox. A rota principal tem dependências locais untracked identificadas; não foram adicionadas ao Git nesta atividade, conforme a instrução de não alterar Git. A migration pendente também permanece sem aplicação para respeitar a proibição de alteração do banco.
## Resolução do bloqueio de conexão local — 2026-12-17

### Causa comprovada e execução Windows

- O executável confirmado foi `C:\Users\Walter\agroclima-cafe\.venv\Scripts\python.exe` (`sys.executable` apontou para o mesmo caminho). Antes da nova tentativa, não havia listener em `127.0.0.1:8765`.
- Na tentativa anterior, o executor anunciou o servidor, mas a porta não aparecia para o cliente Windows separado e as duas conexões foram recusadas. A causa foi o isolamento de rede/processo entre o servidor iniciado pelo executor sandbox e o cliente local; não foi demonstrado bloqueio de firewall nem conflito de porta. Os processos da tentativa foram identificados pela linha de comando exata do runserver, encerrados, e a porta foi confirmada livre.
- Para a execução confirmatória, servidor e cliente foram iniciados no mesmo processo Windows local, sem gravar logs em arquivos. O Django abriu `127.0.0.1:8765`, e o cliente conseguiu receber resposta HTTP. Isso confirma que o bind e a aplicação funcionam no ambiente Windows local quando ambos compartilham o mesmo contexto de rede. Nenhuma configuração, firewall ou arquivo além deste acompanhamento foi alterado.

### Forecast: inspeção e resultado HTTP

- `clima/views.py` valida os parâmetros e chama `SingleRunForecastQueryService`; este usa `SingleRunDomainService` e `SingleRunReadService`. A leitura executa consultas `get()`/`filter()` sobre `ClimateModelRun` e `ClimateForecastRecord`, sem coleta externa ou gravação. A chamada realizada usou uma identidade de RUN inexistente, portanto não causou efeito colateral.
- `GET /clima/single-run/forecast/?source=OPEN_METEO&model=IFS&run_datetime=2026-12-01T00%3A00%3A00Z&lat=-22&lon=-46&cell_selection=nearest` retornou **404** com corpo `{"error": "RUN não encontrado."}`. A rota, o banco de leitura e a serialização JSON responderam pelo cliente local.

### Rota principal e restrição de banco

- `GET /` mapeia para `dashboard.views.home`. A cadeia chama `DashboardFacade` e `DashboardService._refresh_current_weather()`. O banco contém seis municípios. Para cada município, `WeatherService.update_current_weather()` pode chamar Open-Meteo, criar/reativar `WeatherStation`, gravar cache e persistir `WeatherObservation`.
- **`GET /` não foi enviado.** Embora solicitado como teste, seu comportamento observado no código pode coletar dados externos e gravar no banco, o que conflita com a proibição explícita de alterar banco de dados e de executar efeitos colaterais sem autorização. Não há código HTTP para essa rota nesta validação; ela permanece não aprovada. Nenhuma migration foi aplicada.

### Logs e estado final

```text
Performing system checks...
System check identified no issues (0 silenced).
You have 1 unapplied migration(s) ... dashboard.
Django version 6.0.6, using settings 'agroclima.settings'
Starting development server at http://127.0.0.1:8765/
Not Found: /clima/single-run/forecast/
[17/Dec/2026 22:16:03] "GET /clima/single-run/forecast/?... HTTP/1.1" 404 37
```

O subprocesso Python criado pela validação foi encerrado pelo próprio harness após a requisição; não houve traceback Django. Verificação final: processo de servidor encerrado e porta `8765` livre. O código de saída reportado pelo subprocesso após `terminate()` foi `1`; a resposta HTTP 404 e o log de requisição foram recebidos antes do encerramento.

**Conclusão:** a conexão recusada anterior foi resolvida para execução e cliente no mesmo contexto Windows local. A rota forecast foi validada com resposta HTTP real 404 e sem efeitos colaterais. A rota `/` permanece deliberadamente não testada por seu efeito de coleta/gravação incompatível com as restrições desta execução.
## Diagnóstico read-only do HTTP 404 — origem do RUN — 2026-12-17

### Fluxo e identidade consultada

1. `agroclima/urls.py` monta `clima.urls` sob `clima/`; `clima/urls.py` associa `single-run/forecast/` à view `clima.views.single_run_forecast`.
2. A view exige os parâmetros `source`, `model`, `run_datetime`, `lat`, `lon` e `cell_selection`. Converte `run_datetime` ISO-8601 para datetime timezone-aware e `lat`/`lon` para `Decimal`.
3. `SingleRunForecastQueryService.get_forecast()` encaminha os seis valores para `SingleRunDomainService.get_context()`.
4. `SingleRunDomainService` chama `SingleRunReadService.get_run()`, que executa `ClimateModelRun.objects.get()` com igualdade exata nos seis campos. Não procura por PK, não faz fallback por data/modelo/coordenadas aproximadas e não adquire RUN.
5. A identidade única é armazenada em `ClimateModelRun` (`clima_climatemodelrun`), pela constraint `climate_model_run_identity_uniq`. As observações horárias ficam em `ClimateForecastRecord` (`clima_climateforecastrecord`), ligadas por FK `model_run`; sua constraint é RUN + forecast_datetime + variable.
6. Se o `.get()` não encontra exatamente uma linha, Django levanta `ClimateModelRun.DoesNotExist`; a view captura a exceção e devolve JSON 404 `{"error": "RUN não encontrado."}`. Parâmetro ausente ou datetime/coordenada inválidos retornam 400 antes da consulta.

### Consulta ao banco e resultado

Foi usado `manage.py shell` apenas para consultas ORM de leitura (`COUNT`, `GROUP BY` por source, filtro de identidade e listagem de campos de identidade). Não houve INSERT, UPDATE, DELETE, migration ou nova chamada HTTP.

- Tabelas consultadas: `clima_climatemodelrun` e `clima_climateforecastrecord`.
- RUNs persistidos: **3**. Registros de forecast: **2.016**. Cada RUN listado possui **672** registros.
- Agrupamento por source: somente `open_meteo_single_runs` (3 RUNs).
- Identidade da requisição que produziu o 404 real: `source=OPEN_METEO`, `model=IFS`, `run_datetime=2026-12-01T00:00:00Z`, `lat=-22`, `lon=-46`, `cell_selection=nearest`. Filtro exato: **0 linhas**; também não há RUN em 2026-12-01.
- Registros existentes:

| ID | source | model | run_datetime UTC | lat | lon | cell_selection | registros |
|---:|---|---|---|---:|---:|---|---:|
| 3 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-04-02 00:00 | -21.750000 | -46.500000 | `land` | 672 |
| 4 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-04-15 00:00 | -21.750000 | -46.500000 | `land` | 672 |
| 1 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-10-03 00:00 | -21.750000 | -46.500000 | `land` | 672 |

Logo, há RUNs persistidos que atendem ao contrato, mas nenhum atende à identidade da URL anterior. O RUN id 1, por exemplo, é identificado pela chave composta `open_meteo_single_runs / ecmwf_ifs025 / 2026-10-03T00:00:00Z / -21.750000 / -46.500000 / land`. A view não aceita o ID `1` isoladamente.

### Causa comprovada e correção mínima recomendada

O 404 foi causado por identidade incompatível com a persistência, e não por ausência total de RUNs, coleta externa, falha de serialização ou tabela inexistente. A URL anterior usou `OPEN_METEO` em vez do valor de escolha persistido `open_meteo_single_runs`; `IFS` em vez de `ecmwf_ifs025`; data sem RUN; coordenadas `-22/-46` em vez da célula persistida `-21.750000/-46.500000`; e `nearest` em vez de `land`. A consulta exige igualdade exata em todos os seis campos.

**Recomendação mínima, não executada:** para consultar um RUN já persistido, construir a URL a partir da identidade canônica completa retornada/armazenada para aquele RUN, preservando source, model, datetime com timezone, coordenadas da célula e cell_selection. Não trocar por um PK, por coordenadas requisitadas aproximadas, nem por aliases como `OPEN_METEO` sem mudar formalmente o contrato. A request correta para o RUN id 1 usaria os seis valores listados acima.

### Testes existentes e contrato

- `clima/test_views_G7_5_CONSUMIDOR_OPERACIONAL_V1.py`, classe `SingleRunForecastViewTests`: cria fixture com source `open_meteo_single_runs`, model `ecmwf_ifs025`, RUN `2026-10-03T00:00:00Z`, coordenadas Decimal e `land`; testa HTTP 200 e preservação do contrato. O teste `test_unknown_run_returns_404` altera a data para 2026-10-04 e espera 404; parâmetros ausentes esperam 400 e POST espera 405.
- `clima/test_single_run_forecast_query_service.py`: verifica repasse da identidade e preservação/ordenação do payload pelo serviço.
- `clima/test_single_run_forecast_query_integration_G7_5_V1.py`: cria RUN e 672 forecast records e confere contagens, variáveis, provenance e `MISSING` sem converter para zero.

Esses testes confirmam o contrato da implementação: RUN existente com identidade exata resulta em 200; identidade não persistida resulta em 404. Não foram executados testes nesta etapa nem reexecutada a rota.
## Investigação do consumidor e identidade canônica — 2026-12-17

### Chamador da rota

Busca literal por `single-run/forecast/` em `dashboard` e `clima` encontrou somente a declaração em `clima/urls.py` e chamadas nos testes de view. A busca no código de produção por `single_run_forecast`, `cell_selection` e pelos valores canônicos não encontrou frontend, serviço, template ou outro chamador montando essa URL. Portanto, não há arquivo/função de produção responsável por transmitir os seis parâmetros de forma incorreta.

A URL que produziu o 404 em 2026-12-17 foi montada manualmente pelo diagnóstico anterior, não por um consumidor da aplicação: `source=OPEN_METEO`, `model=IFS`, `run_datetime=2026-12-01T00:00:00Z`, `lat=-22`, `lon=-46`, `cell_selection=nearest`. O filtro exato não encontra linha porque essa identidade não corresponde às identidades persistidas.

### Consulta de confirmação, somente leitura

Consulta ORM em `ClimateModelRun` com `Count('records')`; nenhuma escrita. Resultado atual: três RUNs e 2.016 registros, 672 por RUN. As identidades completas continuam:

| id (metadado; a rota não consulta por PK) | source | model | run_datetime UTC | lat | lon | cell_selection | registros |
|---:|---|---|---|---:|---:|---|---:|
| 3 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-04-02T00:00:00Z | -21.750000 | -46.500000 | `land` | 672 |
| 4 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-04-15T00:00:00Z | -21.750000 | -46.500000 | `land` | 672 |
| 1 | `open_meteo_single_runs` | `ecmwf_ifs025` | 2026-10-03T00:00:00Z | -21.750000 | -46.500000 | `land` | 672 |

A consulta usa a chave composta exata `source + model + run_datetime + lat + lon + cell_selection`. Não há seleção automática, alias, busca aproximada ou fallback.

### Comparação e decisão de correção

| Campo | URL manual que retornou 404 | RUN persistido selecionável (exemplo id 1) |
|---|---|---|
| `source` | `OPEN_METEO` | `open_meteo_single_runs` |
| `model` | `IFS` | `ecmwf_ifs025` |
| `run_datetime` | `2026-12-01T00:00:00Z` | `2026-10-03T00:00:00Z` |
| `lat` | `-22` | `-21.750000` |
| `lon` | `-46` | `-46.500000` |
| `cell_selection` | `nearest` | `land` |

A identidade canônica utilizável deve vir do RUN explicitamente escolhido, por exemplo os seis valores do id 1 acima; datas/coordenadas não devem ser fixadas em código. **Não foi feita correção funcional:** o repositório não contém o consumidor de produção a alterar. Criar um novo seletor ou escolher um dos três RUNs sem requisito de produto seria inventar comportamento, contrariando a seleção explícita solicitada. A view e sua igualdade exata permaneceram intactas. Correção mínima recomendada ao responsável pelo consumidor ainda não identificado: obter a identidade completa do RUN escolhido na origem operacional já prevista e transmitir os seis campos sem aliases/conversões que mudem a identidade.

### Testes e integridade

- `clima/test_views_G7_5_CONSUMIDOR_OPERACIONAL_V1.py`, classe `SingleRunForecastViewTests`, constrói URL e fixture com a identidade canônica (`open_meteo_single_runs`, `ecmwf_ifs025`, `2026-10-03T00:00:00Z`, coordenadas Decimal e `land`). O teste de identidade existente espera 200; `test_unknown_run_returns_404` muda a data para 2026-10-04 e espera 404. Também cobre 400 para parâmetros ausentes e 405 para POST.
- `clima/test_single_run_forecast_query_service.py` cobre repasse dos campos e serialização do serviço; `clima/test_single_run_forecast_query_integration_G7_5_V1.py` cobre RUN e registros persistidos em fixture.
- Os testes foram inspecionados, mas não executados nesta atividade para evitar que o runner crie ou altere bancos de teste. Nenhum RUN ou forecast record foi modificado. A consulta final confirmou novamente 3 RUNs e 2.016 registros.
- Alteração desta atividade: somente este acompanhamento executivo. Nenhum arquivo funcional, configuração, migration ou referência Git foi alterado.
## Validação final do endpoint Single-Run — 2026-12-17

- Consulta ORM somente leitura antes do GET confirmou `ClimateModelRun` id `1`: `source=open_meteo_single_runs`, `model=ecmwf_ifs025`, `run_datetime=2026-10-03T00:00:00+00:00`, `lat=-21.750000`, `lon=-46.500000`, `cell_selection=land`; existem 672 `ClimateForecastRecord` relacionados.
- Executável do cliente e servidor: `C:\Users\Walter\agroclima-cafe\.venv\Scripts\python.exe`. A porta `127.0.0.1:8765` estava livre antes da execução.
- Foi feita exatamente uma requisição GET local, sem acessar `/`:
  `/clima/single-run/forecast/?source=open_meteo_single_runs&model=ecmwf_ifs025&run_datetime=2026-10-03T00%3A00%3A00Z&lat=-21.750000&lon=-46.500000&cell_selection=land`
- Resposta: **HTTP 200**, 57.143 bytes. JSON: `contract_version=1.0`, `frequency=HOURLY`, RUN id `1` com os seis campos da identidade correspondentes; `forecast_count=48`, `record_count=672`, 14 variáveis. O primeiro horário é `2026-10-03T00:00:00Z`; precipitação está `value=null`, `value_status=MISSING`, coerente com os registros persistidos. Último horário: `2026-10-04T23:00:00Z`.
- Log Django: system check sem issues; Django 6.0.6; servidor iniciou em `http://127.0.0.1:8765/`; uma linha de acesso para o GET acima com `200 57143`. O startup avisou sobre migration pendente de `dashboard`; nenhuma migration foi aplicada.
- O processo temporário foi encerrado pelo harness após a resposta. O código de saída `1` decorre do encerramento solicitado via `terminate()`, sem traceback ou erro Django. Verificação final: processo `26444` encerrado e porta `8765` livre.
- Nenhum teste automatizado, GET `/`, coleta externa, escrita no banco ou alteração de Git/configuração foi realizado nesta validação.

**Critério de aceite atendido:** o endpoint devolveu HTTP 200 para a identidade confirmada no banco e a resposta correspondeu aos 48 horários/672 registros persistidos.
