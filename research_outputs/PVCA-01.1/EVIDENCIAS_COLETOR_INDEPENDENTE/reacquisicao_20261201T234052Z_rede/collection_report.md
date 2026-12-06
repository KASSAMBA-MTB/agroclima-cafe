# Relatório da coleta experimental de runs reais — PVCA-01.1

## Escopo

Captura independente, efetuada em 2026-12-01, do arquivo Single Runs do Open-Meteo. São requisições novas realizadas nesta data para runs arquivados; não se afirma que a captura ocorreu originalmente no horário de inicialização e não se reescrevem respostas históricas.

Endpoint e método: `GET https://single-runs-api.open-meteo.com/v1/forecast`. O coletor usado foi `tools/pvca01_1_coletor_evidencias_reais.py`, versão `pvca01_1_independent_single_runs_collector.v1`. Os parâmetros exatos de cada requisição, timestamps UTC de envio/recepção, cabeçalhos de resposta permitidos e erros estão nos sidecars `.metadata.json` e no `manifest.json`. Nenhuma credencial ou cabeçalho de autenticação foi enviado.

Parâmetros comuns: latitude `-21.7874`, longitude `-46.5614`, `timezone=GMT`, `cell_selection=land`, `models=ecmwf_ifs025`, `forecast_days=2`, `hourly=temperature_2m,relative_humidity_2m,dew_point_2m,precipitation,wind_speed_10m,wind_direction_10m,pressure_msl,surface_pressure,cape,temperature_850hPa,relative_humidity_850hPa,geopotential_height_850hPa,temperature_500hPa,geopotential_height_500hPa`; o parâmetro `run` varia conforme a tabela. API documenta runs individuais pelo parâmetro `run`; o modelo usado está documentado como IFS 0.25°. CRS/resolução vêm da documentação, não são declarados como campos retornados pela resposta.

## Respostas e integridade

Todas as respostas foram HTTP 200. Cada série tem 48 timestamps horários, sem lacunas. Cada resposta contém exatamente um valor ausente em `precipitation`, preservado como `null`; por isso o estado é `COMPLETA_COM_VALORES_AUSENTES`, não uma série sem ausências. O provedor reportou centro de célula `(-21.75, -46.5)`, timezone GMT e localização correspondente para as quatro requisições. O identificador nativo de célula/pixel não é retornado.

| Alvo separado | Run UTC solicitado | HTTP | Série | Ausências | SHA-256 do corpo bruto | SHA-256 do sidecar |
|---|---|---:|---|---|---|---|
| P9_RUN_20261003T0000 | `2026-10-03T00:00` | 200 | 48; `COMPLETA_COM_VALORES_AUSENTES` | precipitation=1; lacunas 0 | `7bd714a1a8b0c88e9326facf4510ed2e87c40131ea04452092020f59debd17dd` | `04477c05ad7d331198799c35f3d8637f2fe50da3404f0df2adb514acd86a06e7` |
| P10_RUN_20260402T0000 | `2026-04-02T00:00` | 200 | 48; `COMPLETA_COM_VALORES_AUSENTES` | precipitation=1; lacunas 0 | `87f0617308cb49702e3ab2f3722a7c1dd53515c21419dd18bd6959558af2d370` | `6fc38d73f9e8516bef2efe269d8115a581cca098ae1b684a982aa83fdd1330d1` |
| P10_SUPPLEMENTAL_RUN_20260414T0000 | `2026-04-14T00:00` | 200 | 48; `COMPLETA_COM_VALORES_AUSENTES` | precipitation=1; lacunas 0 | `9b355d3a6b1348d08338e5922e26fcb6dd1c9868610ce861595bd46eac90906e` | `698d308d9fe5665f0a6ef722cfcbdc9eb71255c8d3e186aef56864250c25bb32` |
| P11_RUN_20260415T0000 | `2026-04-15T00:00` | 200 | 48; `COMPLETA_COM_VALORES_AUSENTES` | precipitation=1; lacunas 0 | `5cb3b110358fd6d4ac654104da40de415c0eb2b4b90d535603581dff4fde8e15` | `43ff93c5da67c377e116b057cf3db58cbf66dcebb24d016f32b898b9aa7e8c34` |

## Interseção de timestamps UTC

A comparação usa apenas a interseção exata de timestamps; não calcula métricas meteorológicas nem altera elegibilidade científica.

| Run esquerdo | Run direito | Instantes comuns | Janela comum UTC |
|---|---|---:|---|
| `P9_RUN_20261003T0000` | `P10_RUN_20260402T0000` | 0 | — |
| `P9_RUN_20261003T0000` | `P10_SUPPLEMENTAL_RUN_20260414T0000` | 0 | — |
| `P9_RUN_20261003T0000` | `P11_RUN_20260415T0000` | 0 | — |
| `P10_RUN_20260402T0000` | `P10_SUPPLEMENTAL_RUN_20260414T0000` | 0 | — |
| `P10_RUN_20260402T0000` | `P11_RUN_20260415T0000` | 0 | — |
| `P10_SUPPLEMENTAL_RUN_20260414T0000` | `P11_RUN_20260415T0000` | 24 | 2026-04-15T00:00:00.000Z a 2026-04-15T23:00:00.000Z |

O run suplementar P10 de 2026-04-14 e o run P11 de 2026-04-15 compartilham 24 horários, de 2026-04-15 00:00Z a 23:00Z. Isso é observado somente para esta comparação suplementar. O estado científico permanece: P9/P10 `NAO_APTO`, P9/P11 `NAO_APTO`, P10/P11 `INDETERMINADO`, global `NENHUM_PAR_APTO`, métricas bloqueadas e homologação/autorização pendentes.

## Reaquisição frente aos arquivos históricos

`historical_payload_comparison.json` compara cada payload da API reacquirido com o campo `payload` do RAW histórico correspondente. Nos quatro casos, todos os campos meteorológicos e demais campos estruturais coincidem; a única diferença é `generationtime_ms`, uma medição volátil do tempo de processamento. Isso confirma que a resposta arquivada atual reproduz o conteúdo histórico estável. Não retroatribui timestamp original de coleta nem metadados ausentes ao RAW P11 original.

No registro histórico, a origem declarada no RAW P11 continua `INDETERMINADO`. Nesta nova captura, endpoint, parâmetros e resposta têm ligação HTTP direta e timestamps próprios; trata-se de evidência independente, não de alteração da proveniência histórica.

## Saídas verificáveis

- Corpos brutos, gravados sem reserialização: `raw/*.response.json`.
- Parâmetros e metadados por tentativa: `*.metadata.json`.
- Manifesto: `manifest.json` (SHA-256 `0F59026D2AF80D89191C9E52F3857D82EC621DE14C1C99A0C1C528E29C3468DC`).
- Índice: `index.json`.
- Comparação de conteúdo histórico: `historical_payload_comparison.json` (SHA-256 `c5d6e0c79da58fcee790b640922eed1e6633e0674eadf88d761a00971ef5d338`).

Referências oficiais: https://open-meteo.com/en/docs/single-runs-api ; https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single .

## Testes e falhas registradas

- `PYTHONDONTWRITEBYTECODE=1 .venv\Scripts\python.exe -m unittest discover -s tests -p 'test_pvca01_1_coletor_evidencias_reais.py' -v`: 7 testes sintéticos, todos aprovados. Cobrem parâmetros, bloqueio de credenciais, payload válido/incompleto, nulos, timestamps/lacunas, respostas HTTP/transporte e interseção temporal. Nenhum fixture sintético é registrado como evidência real.
- Uma tentativa inicial de testar a escrita em `TemporaryDirectory` foi bloqueada por ACL (`PermissionError`); ela não foi contada como aprovação e não foram alteradas permissões. A persistência real foi validada pela execução do coletor autorizada, seguida de verificação de bytes e hashes do manifesto/índice.
- A tentativa de coleta dentro do sandbox terminou `FALHA_DE_TRANSPORTE` nos quatro alvos, sem respostas. O registro está preservado em `../reacquisicao_20261201T234052Z/` e não é considerado evidência meteorológica. A segunda execução autorizada fora do sandbox produziu as quatro respostas HTTP 200 descritas acima.
- Não foi executada regressão Django: o coletor é independente e a suíte CI de aplicação envolve banco/migrations, proibidos nesta missão.

Nenhuma métrica comparativa foi calculada. Não houve mudança de código operacional, aquisições operacionais, decisões científicas, arquivos P9/P10/P11 originais ou pacotes WP-01 a WP-06.