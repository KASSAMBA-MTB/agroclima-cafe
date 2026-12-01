# Análise integrada pós-V8 — PVCA-01.1

Data da análise: 27/11/2026. Escopo somente leitura, limitado aos caminhos declarados pelo V8 e às evidências documentais diretamente relacionadas. Nenhuma API, aquisição, banco de dados, teste, migração ou alteração de código foi executada.

## 1. Resumo executivo

- **Equivalência documental de `source` entre P10 e P11?** `COMPROVÁVEL` para o significado dos campos declarados: o gerador P10 consulta com `open_meteo_single_runs` e escreve `Open-Meteo Single Runs API`; o contrato G7.5 define o slug canônico; P11 contém esse slug. A cadeia de código produtor do staging P11 até sua fonte de aquisição, porém, não foi encontrada: `INDETERMINADA — EVIDÊNCIA AUSENTE` quanto à procedência upstream do dado.
- **Natureza do bloqueio espacial P9/P10/P11?** `INCOMPATIBILIDADE_COMPROVADA` na chave exata do V8 entre P9 e P10/P11: os pares `latitude/longitude` armazenados diferem. P10/P11 têm correspondência exata dos campos espaciais armazenados. CRS, resolução, extensão geográfica e identificador de célula não constam nos registros; portanto, não se afirma incompatibilidade física/geodésica nem proximidade. O bloqueio é a divergência dos metadados espaciais usados pela chave do V8.
- **Existe subconjunto elegível espacial, temporal e semanticamente por par?** P9/P10: `NÃO EXISTE` sob a chave espacial exata do V8. P9/P11: `INDETERMINADO`, pois a trilha upstream P11 não está documentada; o diagnóstico literal de coordenadas tem interseção zero. P10/P11: `INDETERMINADO` para elegibilidade integral pela mesma lacuna de procedência upstream; há um conjunto diagnóstico de 672 chaves por horizonte, das quais 671 têm valores numéricos em ambos os lados e uma corresponde a `precipitation` ausente. A validade não tem interseção.

O V8 físico e lógico foi confirmado. A inspeção direta resolve a relação entre os literais de `source` como campos; ela não substitui a evidência ausente do produtor upstream de P11. A conclusão científica continua inconclusiva. Não há base para afirmar estabilidade, equivalência de valores, homologação ou autorização operacional.

## 2. Preparação e integridade

O relatório autorizado não existia na verificação inicial. Branch `fix/hail-municipal-last-result-isolation`; HEAD `4f3a77ae2c8585a454ed6f72f4322c8fb9fc2125`. Interpretador: `C:\Users\Walter\agroclima-cafe\.venv\Scripts\python.exe`, Python 3.14.3. O import do reconciliador foi precedido por inspeção AST: imports de biblioteca padrão, constantes, definições e entrada `if __name__ == "__main__"`; não há execução de `main()` nem escrita no import. `PYTHONDONTWRITEBYTECODE=1` foi definido.

Hashes independentes conferidos:

| Verificação | Esperado | Observado | Resultado |
|---|---|---|---|
| V7 físico | `cca7ea64833708f6d17df453a6e9be6bbac40e9b046e0373f31b5e2b72138922` | igual | CONFERE |
| V8 físico | `80f3c8a1304e6065298ec09463a4fc602465804f7aa536a88ba35ead946b4e75` | igual | CONFERE |
| `.sha256` externo do V8 | hash físico do V8 | `80f3c8a1304e6065298ec09463a4fc602465804f7aa536a88ba35ead946b4e75  conciliacao_governanca_v8.json` | CONFERE |
| V8 lógico | `dc38eb61a13293e5b41eb9d3ceeb20d1c13f5f53560e4e17b584d6090017774a` | igual | CONFERE |

O hash lógico foi calculado após ler `logical_report_hash` no reconciliador: remove exclusivamente `metadados_execucao` do primeiro nível; converte valores `Decimal` para texto; serializa UTF-8 com `ensure_ascii=False`, `sort_keys=True`, separadores `(',', ':')` e `allow_nan=False`; calcula SHA256 dos bytes sem newline adicional. O resultado reproduz a referência. A inspeção física abaixo é independente desse cálculo.

Os caminhos das entradas P9/P10/P11 foram obtidos do objeto `entradas` do V8, sem buscar substitutos. Todas as 29 entradas do inventário analítico existiam. Tamanho, SHA256 e `LastWriteTime` são do instante inicial; horários são locais com offset, não `LastAccessTime`.

### Inventário físico inicial dos arquivos relevantes

| Caminho relativo | Git inicial | Bytes | SHA256 | LastWriteTime (ISO local) |
|---|---:|---:|---|---|
| `clima/services/single_run_forecast_query_service.py` | limpo/rastreado | 3540 | `f5c2cb27e2bc61bffc6fac78aa1a722bed5850de8d491e410bbd483529218998` | 2026-10-07T15:29:54.5379414-03:00 |
| `clima/single_runs.py` | limpo/rastreado | 11060 | `ba1c969ccd56a0e6a06cc24514869fabd39b4d09aafe0c16e4a9f8f937503085` | 2026-10-07T12:23:48.0870295-03:00 |
| `clima/views.py` | limpo/rastreado | 3589 | `134e25ce1174951d2c1b7265246122eef665cc02f192b02d0663f715eccdbafe` | 2026-10-07T14:58:56.4963373-03:00 |
| `dashboard/templates/dashboard/components/map_panel.html` | M | 5686 | `294dffed652393ad52ca25c2b228eb47f557485e079b832a49290735bf34cd3d` | 2026-11-11T12:40:25.9573157-03:00 |
| `docs/governance/G7_5_G3_V6_FECHAMENTO_FINAL_ANTES_G4_20261007.txt` | limpo/rastreado | 22734 | `11f186edad2a68fbdd3da9b984d8bb17487ebf6504e71c842382aedaa9cff6c0` | 2026-10-07T15:30:02.0609172-03:00 |
| `raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` | limpo/rastreado | 281881 | `4b245ddf0c223de2b2de6077605b94a675c3cd83078fdd1a6c1dc68c84dd87a6` | 2026-10-15T16:22:44.8613391-03:00 |
| `research_outputs/PVCA-01.1/CONCILIACAO_GOVERNANCA_PVCA01_1.md` | ?? | 14775 | `8c87c6a76a82c1dee4d697adb80c10d6b219b8c0c8f652c19f1f5d872e3070ac` | 2026-11-27T11:22:33.7039122-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v1.json` | ?? | 19449 | `3ee61b09dc24d569150543dcf79a635a2a1d4badea6f59e816ecd50a56e15c9c` | 2026-11-27T10:21:54.6895443-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v2.json` | ?? | 34479 | `0038d33a9c437b22876f837513389f105c215bc63668a3dafab3608f5dbf4045` | 2026-11-27T10:23:46.8941645-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v3.json` | ?? | 34806 | `e5ec888510fcf159e156404e0945df7a8fe164e1ebcd8dda7a06227ae92db776` | 2026-11-27T10:25:37.6847294-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v4.json` | ?? | 37355 | `d8e1a48e5fc12625a2310d8298fd026339e4c4c0c0d2b18202329e15905746cc` | 2026-11-27T10:27:34.3652576-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v5.json` | ?? | 40584 | `f75642bcdfcb67dac4bee97a2c1dd81313dea686aeaf81fd7c6cc6778132eeb0` | 2026-11-27T10:29:24.2817870-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v6.json` | ?? | 49707 | `beaa67e3e3af737182a8b1b574e5174fc79438379e764b590b6ed5a0e8a10d7f` | 2026-11-27T10:40:28.4923537-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v7.json` | ?? | 50612 | `cca7ea64833708f6d17df453a6e9be6bbac40e9b046e0373f31b5e2b72138922` | 2026-11-27T10:41:20.7264036-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v8.json` | ?? | 38402 | `80f3c8a1304e6065298ec09463a4fc602465804f7aa536a88ba35ead946b4e75` | 2026-11-27T11:20:57.7511186-03:00 |
| `research_outputs/PVCA-01.1/conciliacao_governanca_v8.sha256` | ?? | 97 | `b42c2a05b2c4e4bc93862a8c066e6cfe12c9ecb449583d14c45679ad911031b2` | 2026-11-27T11:20:57.7531171-03:00 |
| `research_outputs/PVCA-01.1/P10/staging_p10.json` | ?? | 268615 | `92db6b35d8c64b5117ebbf65182897d7950979da4cb38e46126113742d60f2fc` | 2026-11-26T21:33:22.4564214-03:00 |
| `research_outputs/PVCA-01.1/P10/staging_p10_resultado.json` | ?? | 2792 | `a5b584b09a4ea731d5b0a6c68fb012e327cbbfc8c34f5247e8aa05795c88163f` | 2026-11-26T21:33:22.7264607-03:00 |
| `research_outputs/PVCA-01.1/P11/manifesto_integracao_p11.json` | ?? | 3394 | `cc11e6a2757ad1a6ce0039a59cf83339ddbc3bb76bb8f2f0550e99ea43473347` | 2026-11-27T00:13:53.5970152-03:00 |
| `research_outputs/PVCA-01.1/P11/previsao_temporal_p11.json` | ?? | 94286 | `0879c64a52f49767ccdb16bad83257d6d84439c9cae9734c614b0cba2e6b9f08` | 2026-11-27T00:13:53.5970152-03:00 |
| `research_outputs/PVCA-01.1/P11/staging_p11.json` | ?? | 265797 | `5c7972f9cf9f4e7f467bdfebfd40d2472169b0571c1aaa5008278cf0473b40a4` | 2026-11-27T00:09:40.8626385-03:00 |
| `research_outputs/PVCA-01.1/P11/staging_p11_resultado.json` | ?? | 845 | `688650bb1f4220d5adda4db250a32e4cd4284d3e72379a9a9ed6ae8a6eb995c3` | 2026-11-27T00:13:53.5809282-03:00 |
| `research_outputs/PVCA-01.1/staging_p9_resultado.json` | ?? | 2833 | `565cb08bee2102cbbf5303b7eb219c7c7860fe6f563ac822f43d868c5255324f` | 2026-11-26T16:09:22.4039381-03:00 |
| `tools/g74_p0_probe.py` | limpo/rastreado | 23105 | `efdd2d3c63c6c978eda5c105afc42a8201730a489aab3434ce99440ec1f591cf` | 2026-10-15T16:22:44.6042375-03:00 |
| `tools/pvca01_1_conciliacao_governanca.py` | ?? | 55947 | `d9d04bcf3ee35e181d5d9dc3e533a260f5cc9e7b20edd651c772b752701b8cd7` | 2026-11-27T11:19:20.7617798-03:00 |
| `tools/pvca01_1_gerar_p10.py` | ?? | 2224 | `79cee8edafcaadbfbebddb27bb4a715ea1ec119bf6bad65d8e70990c7a0339ce` | 2026-11-26T21:33:21.7487642-03:00 |
| `tools/pvca01_1_processar_staging.py` | ?? | 5857 | `8e5f2d290c4413d8b229fcb5f414498186dc3d925d7c109ec60fba2f858f99d2` | 2026-11-26T16:09:22.3108539-03:00 |
| `tools/test_pvca01_1_conciliacao_governanca.py` | ?? | 21193 | `fae3b547058d4d5527b6cad1d60ef744f38660b449b42ac4c7b4924580f57016` | 2026-11-27T11:18:44.0670996-03:00 |
| `tools/verify_single_run_forecast_real_g7_5.py` | limpo/rastreado | 4891 | `afe0df17cc4f2a8beb64287f872400a16412f75cef406c727dcc27c58af7d2ce` | 2026-10-07T15:15:00.9129552-03:00 |


### Estado Git inicial

`git status --porcelain=v1 --untracked-files=all`: 292 linhas — 1 arquivo rastreado modificado e 291 arquivos não rastreados. O arquivo rastreado modificado preexistente foi `dashboard/templates/dashboard/components/map_panel.html`; foi preservado. 184 linhas do inventário Git referenciam caminhos PVCA, `g74_p0` ou `map_panel`; a tabela acima detalha os arquivos diretamente usados nesta análise. SHA256 do texto integral inicial de status: `b151c86eac77b5950d6dd0dbe9b5c680844206225565c6ef5f39c63666cc0e36`. Fingerprint do conjunto de linhas ordenado ordinalmente: `e44fba87271f58aa497a7ed963a67099cde4a6ab060bd10df1d356b38e715a3f`.

## 3. Frente A — Proveniência documental

O V8 usa os campos `source`, `model`, `run_datetime`, `forecast_datetime`, `latitude`, `longitude`, `cell_selection`, `variable`, `unit` e `timezone`; sua chave espacial é a tupla de coordenadas e seleção, e as modalidades A/B indexam validade UTC ou horizonte. V8 liga P9 ao raw canônico e liga P10/P11 aos respectivos validadores por SHA256. Os três vínculos de staging conferem. Esses vínculos provam integridade dos bytes de staging; não substituem o registro do processo upstream que produziu P11.

| Fase/literal `source` | Produtor → campo → artefato; evidência | Relação documental e classificação |
|---|---|---|
| P9 — `Open-Meteo Single Runs API` (672 registros) | `tools/g74_p0_probe.py` declara o endpoint single-runs (`SINGLE_RUN_URL`, linha 53), constrói requisição (linha 130), preenche `canonical_record.source` com o literal (linha 256) e inclui registros no fluxo canonical (linhas 334–337). O envelope raw P9 declarado no V8 tem SHA256 `4b245ddf...dd87a6`; o resumo P9 aponta para esse raw e seu hash. | Literal e produtor são `COMPROVÁVEL`. A ponte para o slug canônico é corroborada pelo mesmo literal de P10 e pelo mapeamento explícito do gerador P10; não há slug gravado no construtor P9. A origem está documentada pelo endpoint presente no envelope, sem inferir distância ou grid.
| P10 — `Open-Meteo Single Runs API` (672 registros) | `tools/pvca01_1_gerar_p10.py`: query `source` = `open_meteo_single_runs` (linhas 18–20); envia a consulta à view (linhas 26–31); ao formar cada linha de staging grava `source` = `Open-Meteo Single Runs API` (linhas 51–60); escreve `P10/staging_p10.json` (linhas 67–72). Hash do staging conferido pelo validador declarado no V8. | Ponte documental direta slug de consulta → literal serializado: `COMPROVÁVEL` para o significado do campo P10. O código define o literal, não infere equivalência por semelhança lexical.
| P11 — `open_meteo_single_runs` (672 registros) | O valor está nas linhas do `P11/staging_p11.json`; o validador aponta para o SHA256 efetivo do staging. `manifesto_integracao_p11.json` e `previsao_temporal_p11.json` repetem o slug e o hash de origem. G7.5, seção 2/linha 36 e seção 18/linhas 812–816, define o slug e diz para não usar o nome longo como chave. | Significado canônico do literal como campo: `COMPROVÁVEL`. Não foi encontrado em `tools` código que escreva/produza `staging_p11.json`; manifesto, previsão e validador são declarações/derivados ligados por hash, não evidência independente do produtor upstream. Trilha produtor → origem efetiva: `INDETERMINADA — EVIDÊNCIA AUSENTE`.

A cadeia de implementação que sustenta a ponte P10 é: `gerar_p10.py` → query `source=open_meteo_single_runs` → `clima.views.single_run_forecast` passa `request.GET['source']` → `SingleRunForecastQueryService` consulta esse valor → o serializador P10 grava o rótulo longo. `clima/single_runs.py` declara `SOURCE = 'open_meteo_single_runs'`. O staging P11 contém o slug canônico, mas o código que o produziu não foi localizado na árvore `tools`. Os arquivos e seus hashes constam no inventário físico; posições lógicas foram inspecionadas diretamente.

Separação dos conceitos: `source` identifica o produto/canal declarado; `model` é `ecmwf_ifs025` em todas as fases; `run_datetime` identifica runs distintos; `forecast_datetime` identifica validade; horizonte é a diferença UTC validade menos run; `variable` e `unit` são os 14 campos meteorológicos e suas unidades literais. P9 tem run sem offset (`2026-10-03T00:00`) e timezone declarado `GMT`; P10/P11 têm run com offset `+00:00`. Datas válidas com offset ou GMT declarado foram normalizadas para UTC conforme a rotina V8. Nenhum valor ausente foi substituído.

### Unidades observadas

| Variável | Unidade literal (P9=P10=P11) |
|---|---|
| `cape` | `J/kg` |
| `dew_point_2m` | `°C` |
| `geopotential_height_500hPa` | `m` |
| `geopotential_height_850hPa` | `m` |
| `precipitation` | `mm` |
| `pressure_msl` | `hPa` |
| `relative_humidity_2m` | `%` |
| `relative_humidity_850hPa` | `%` |
| `surface_pressure` | `hPa` |
| `temperature_2m` | `°C` |
| `temperature_500hPa` | `°C` |
| `temperature_850hPa` | `°C` |
| `wind_direction_10m` | `°` |
| `wind_speed_10m` | `km/h` |

A igualdade das strings de unidade foi comprovada nos artefatos. Não se aplicou conversão. P9/P10 compartilham o mesmo literal de `source`. Para pares com P11, o significado do campo slug é documentado, mas a ausência de produtor upstream mantém incompleta a procedência exigida para declarar elegibilidade integral.

## 4. Frente B — Caracterização espacial

Método M2: as três listas foram lidas dos caminhos V8 em UTF-8 por `json.loads(..., parse_float=Decimal, parse_int=Decimal)`. Cada ponto foi representado como `(latitude, longitude, cell_selection)`. Foram comparados separadamente o literal textual de `Decimal` (`str(value)`) e a igualdade numérica exata de `Decimal`; não houve arredondamento, distância, tolerância ou transformação.

| Conjunto | Coordenada literal única | Contagem de pontos únicos | Campos disponíveis |
|---|---|---:|---|
| P9 | `(-21.7874, -46.5614)` | 1 | `latitude`, `longitude`, `cell_selection=land` |
| P10 | `(-21.75, -46.5)` | 1 | `latitude`, `longitude`, `cell_selection=land` |
| P11 | `(-21.75, -46.5)` | 1 | `latitude`, `longitude`, `cell_selection=land` |

| Par/conjunto | Interseção literal da tupla | Interseção numérica exata | Classificação da chave espacial V8 | Resultado geográfico físico |
|---|---:|---:|---|---|
| P9/P10 | 0 | 0 | `INCOMPATIBILIDADE_COMPROVADA` | `METADADOS_INSUFICIENTES` |
| P9/P11 | 0 | 0 | `INCOMPATIBILIDADE_COMPROVADA` | `METADADOS_INSUFICIENTES` |
| P10/P11 | 1 | 1 | `CORRESPONDÊNCIA_EXATA_COMPROVADA` | `METADADOS_INSUFICIENTES` |
| P9/P10/P11 | 0 | 0 | `INCOMPATIBILIDADE_COMPROVADA` | `METADADOS_INSUFICIENTES` |

P9 versus P10/P11 tem diferença numérica efetiva nas duas coordenadas: P9 menos P10/P11 = latitude `-0.0374`, longitude `-0.0614`. P10/P11 têm literais idênticos nos artefatos. Esses valores comparam somente os campos guardados; não representam distância nem comprovam proximidade.

CRS, unidade/datum de coordenadas, resolução, extensão espacial de grade e identificador de célula não estão presentes nos registros usados. `cell_selection=land` identifica modo de seleção, não uma célula única. Cada artefato contém um único par de coordenadas repetido nos 672 registros; isso não fornece extensão ou resolução. Portanto, a divergência espacial do V8 é comprovada para sua chave exata de metadados, mas a incompatibilidade ou equivalência de grids físicos permanece `METADADOS_INSUFICIENTES`.

## 5. Frente B — Caracterização temporal e conjunto conjunto

Método M3: timestamps processados por `timestamp_info` do reconciliador V8; offsets explícitos convertidos para UTC e datas sem offset aceitas somente com timezone declarado no registro (`GMT` em P9). Horizonte calculado com `_hours`, usando microssegundos inteiros e `Decimal`, sem float. Interseções são conjuntos exatos de instantes UTC ou horas desde o run.

| Fase | Registros | Run | Validade UTC (48 instantes) | Horizontes | Ausentes |
|---|---:|---|---|---|---:|
| P9 | 672 | `2026-10-03T00:00` (GMT declarado) | `2026-10-03T00:00Z` a `2026-10-04T23:00Z` | 0–47 h | 1 `precipitation` |
| P10 | 672 | `2026-04-02T00:00:00+00:00` | `2026-04-02T00:00Z` a `2026-04-03T23:00Z` | 0–47 h | 1 `precipitation` |
| P11 | 672 | `2026-04-15T00:00:00+00:00` | `2026-04-15T00:00Z` a `2026-04-16T23:00Z` | 0–47 h | 1 `precipitation` |

| Par/conjunto | Interseção de validade | Interseção de horizonte | Diagnóstico por horizonte sem source literal | Chaves conjuntas por validade/horizonte com source literal |
|---|---:|---:|---:|---:|
| P9/P10 | 0 | 48 (`0–47 h`) | 0 por grade coordenada | 0 / 0 |
| P9/P11 | 0 | 48 (`0–47 h`) | 0 por grade coordenada | 0 / 0 |
| P10/P11 | 0 | 48 (`0–47 h`) | 672 chaves, 671 pares numéricos, 1 par com ausência | 0 / 0 antes da relação documental de source |
| P9/P10/P11 | 0 | 48 (`0–47 h`) | 0 por grade coordenada | 0 / 0 |

Para P10/P11, ao comparar pelo modo B e ignorar apenas para diagnóstico a diferença literal de `source`, há 672 chaves formadas por modelo, tupla espacial, variável, unidade e horizonte. 671 chaves têm valores numéricos nos dois lados; a chave restante é `precipitation` no horizonte 0, ausente em ambos os artefatos. Isso não substitui o requisito de proveniência upstream ausente para P11. Pelo modo A, as janelas de validade P10 e P11 não se sobrepõem. P9/P10 e P9/P11 têm horizontes comuns, mas não possuem ponto comum na chave espacial exata.

O V8 classificou P10/P11 como `INDETERMINADO` nos modos A e B por diferença de source sem alias documental. A inspeção do gerador P10 documenta a relação dos literais; a inspeção P11 não encontra o produtor upstream. O motivo de alias literal fica esclarecido para o campo, mas a conclusão de elegibilidade conjunta continua `INDETERMINADO` até que a cadeia upstream P11 seja verificável. Não se altera o V8.

### Matriz de elegibilidade por par

| Par | Modo A — validade | Modo B — horizonte | Existência conjunta elegível | Impedimento atual | Próximo impedimento mesmo com source mapeado |
|---|---|---|---|---|---|
| P9/P10 | `NÃO EXISTE` | `NÃO EXISTE` | `NÃO EXISTE` na chave espacial exata V8 | Coordenadas sem interseção; validade também sem interseção | Metadados de CRS/resolução/célula para interpretar grid fisicamente |
| P9/P11 | `INDETERMINADO` | `INDETERMINADO` | `INDETERMINADO` | Trilha upstream de P11 ausente; coordenadas exatas sem interseção | Diferença da tupla espacial; A ainda não tem validade comum |
| P10/P11 | `INDETERMINADO` | `INDETERMINADO` | `INDETERMINADO` sob requisito de proveniência | Produtor/upstream P11 não identificado; chaves diagnósticas B são 672 | A: validade sem interseção. B: 1 valor ausente e CRS/resolução não documentados |

A/B são modalidades separadas; o conjunto por horizonte não é promovido a conjunto por validade. O rótulo `INDETERMINADO` para P10/P11 reflete a exigência de procedência da fase P11, não a ausência de correspondências nos campos declarados.

## 6. Frente C — Alternativas de desenvolvimento, sem execução

Critérios reproduzíveis: (1) número e natureza dos bloqueios atuais; (2) evidência documental disponível; (3) dependência de decisão científica/metodológica do proprietário; (4) necessidade de nova aquisição.

| Ordem atual | Caminho | Evidência favorável | Impedimentos e risco | Pré-condições / invalidação | Responsável |
|---:|---|---|---|---|---|
| 1 | Harmonização formal futura | Há 672 chaves diagnósticas P10/P11 por horizonte; o alias do campo P10 está documentado; staging/validadores têm hashes íntegros. Não exige aquisição imediata. | Falta produtor/upstream P11; CRS, resolução e identidade de célula ausentes; qualquer preenchimento de falta ou conclusão de estabilidade seria indevido. | Recuperar fonte/artefato produtor P11 e sua ligação por hash; documentar CRS/célula ou decidir que a chave textual V8 é suficiente para análise técnica. Invalida-se se a origem real de P11 divergir ou as coordenadas/unidades forem inconsistentes. | Proprietário do projeto decide suficiência e método; responsável técnico recupera e registra evidência. |
| 2 | Reutilizar subconjunto existente P10/P11 por horizonte | 48 horizontes comuns; 672 chaves diagnósticas; 671 pares numéricos e uma ausência explícita. Menor necessidade de dados. | Hoje não é elegível integralmente pela trilha P11; não compara a mesma validade; falta CRS para interpretar correspondência geográfica; não existe limiar científico autorizado. | Só avançar após recuperar trilha P11 e decisão explícita do proprietário sobre CRS/grade e tratamento como ausente. Invalida-se se a cadeia falhar ou a coordenada não representar a mesma grade física. | Proprietário do projeto. |
| 3 | Nova aquisição controlada | Pode ser desenhada para cobrir uma grade e uma proveniência comum, se essa for a necessidade científica definida. | Requer aquisição, protocolo, parâmetros ainda não definidos e novas validações; custo e risco superiores. | Decisão científica explícita, contrato de CRS/grid, fonte/modelo/run/validade, timezone, variáveis/unidades, regras para MISSING e método de análise. Invalida-se se qualquer parâmetro do protocolo não for satisfeito. | Proprietário do projeto define protocolo; equipe técnica executa somente após autorização. |

A ordem não é uma autorização. O caminho 1 (harmonização) é o melhor próximo passo documental; o caminho 2 não pode ser tratado como dataset elegível até suas pré-condições. O caminho 3 fica condicionado à impossibilidade de recuperar a evidência ou à necessidade de observações com validade/grade comuns.

### Frente D — especificação futura de aquisição

`NÃO APLICÁVEL` nesta recomendação: não se recomenda aquisição agora; a ação imediata é esclarecer a proveniência P11 e o contrato espacial. Se o proprietário selecionar posteriormente o caminho 3, run/data, coordenadas/grade, CRS, resolução, identificação da célula, timezone, source/model, variáveis/unidades e regras de ausência serão `PARÂMETRO_A_DEFINIR` antes de qualquer coleta. Nenhum valor foi proposto ou executado nesta análise.

## 7. Riscos, decisão pendente e próxima ação única

Riscos: tomar alinhamento de horizonte como validade comum; tratar igualdade da tupla P10/P11 como prova de CRS ou célula física; promover 671 valores numéricos a estabilidade sem método/limiar; usar o literal P11 como prova autônoma de sua aquisição upstream; preencher a ausência de `precipitation`.

**Ação recomendada:** o proprietário do projeto deve autorizar a recuperação documental, somente leitura, do produtor/upstream de P11 e de sua ligação com `staging_p11.json`; em conjunto, decidir se os campos exatos `latitude/longitude/cell_selection` são suficientes sem CRS para uma análise por horizonte. Pré-condições verificáveis: produtor ou registro upstream identificado; SHA256 ligando-o ao staging; definição/decisão explícita sobre metadados espaciais e manutenção do valor `MISSING`. Até essa decisão, não promover P10/P11 de indeterminado nem emitir conclusão científica.

## 8. Comandos, método e limites

1. Preparação: `git branch --show-current`; `git rev-parse HEAD`; `git status --porcelain=v1 --untracked-files=all`; `Test-Path` do relatório; `Get-FileHash -Algorithm SHA256` e `Get-Item | Select-Object Length,LastWriteTime` para os arquivos inventariados.
2. Hash lógico: PowerShell define `PYTHONDONTWRITEBYTECODE=1`; Python importa o módulo após inspeção de efeitos colaterais e avalia `logical_report_hash(json.loads(Path(...).read_text(encoding='utf-8')))`. Código e regras de serialização descritos na seção 2.
3. Dados: caminhos lidos exclusivamente de `V8.entradas`; UTF-8, `parse_float=Decimal`, `parse_int=Decimal`; pontos como tupla literal/numericamente exata; timestamps pela `timestamp_info`; duração pela `_hours`; chaves A `(source, model, lat, lon, cell_selection, variable, unit, valid_utc)` e B com `horizon_hours` no lugar de validade. Diagnóstico adicional remove `source` somente para medir a sensibilidade e não é apresentado como conjunto elegível.
4. Fechamento: repetir `git status --porcelain=v1 --untracked-files=all`, hashes, tamanhos e LastWriteTime. Não foram executados testes, serviços, APIs, banco ou aquisição.

## 9. Inventário final e proteção

O inventário final dos mesmos 29 arquivos relevantes deve manter bytes, SHA256 e LastWriteTime da tabela da seção 2. A única diferença esperada em Git é o arquivo deste relatório: 293 linhas de status (1 modificado preexistente, 292 não rastreados), conjunto inicial preservado e mais `?? research_outputs/PVCA-01.1/ANALISE_INTEGRADA_POS_V8.md`. Fingerprint previsto do conjunto final ordenado: `4d0e4aa4ffb71c5070fc07e062b4f8bdccdedf6eedb62e37f46dd9ec362184c9`; após remover a linha do relatório, deve coincidir com o fingerprint inicial `e44fba87271f58aa497a7ed963a67099cde4a6ab060bd10df1d356b38e715a3f`. Os nomes não rastreados preexistentes foram protegidos pela comparação integral das listas, não apenas pelo subconjunto de arquivos analisados.

Temporários exclusivos desta análise: `git_status_initial.txt` e `inventory_initial.json` no diretório `pvca_postv8_analysis_1e8b19fc320b40a19cdc38432d822b6c` sob `$env:TEMP`. Serão removidos após a verificação final; nenhuma cópia ou arquivo auxiliar foi criado no repositório. A única diferença persistente permitida é este relatório.