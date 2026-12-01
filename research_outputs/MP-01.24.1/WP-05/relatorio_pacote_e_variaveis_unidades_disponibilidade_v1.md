# MP-01.24.1 / WP-05 — Variáveis, unidades e disponibilidade

Gerado UTC: 2026-12-01T15:20:45.688864+00:00

## Síntese

Os campos observados não foram tratados como requisitos científicos. DM-04, DM-05 e DM-10 permanecem pendentes; não há homologação científica, imputação ou comparação quantitativa.

## Dicionário observado

| Variável | Definição documentada | Unidade P9/P10/P11 | Disponibilidade estrutural | Homologação |
|---|---|---|---|---|
| `cape` | Listed as a surface field and ECMWF native field used by the API; the accessed page does not supply a fuller operational definition. | P9: J/kg; P10: J/kg; P11: J/kg | PRESENTE | Não homologada |
| `dew_point_2m` | 2 m dew point is identified as an ECMWF native field; the page does not provide a fuller operational definition. | P9: °C; P10: °C; P11: °C | PRESENTE | Não homologada |
| `geopotential_height_500hPa` | Geopotential height at an atmospheric pressure level. | P9: m; P10: m; P11: m | PRESENTE | Não homologada |
| `geopotential_height_850hPa` | Geopotential height at an atmospheric pressure level. | P9: m; P10: m; P11: m | PRESENTE | Não homologada |
| `precipitation` | Total precipitation (rain, showers, snow), sum for the preceding hour. | P9: mm; P10: mm; P11: mm | PRESENTE | Não homologada |
| `pressure_msl` | Atmospheric air pressure reduced to mean sea level. | P9: hPa; P10: hPa; P11: hPa | PRESENTE | Não homologada |
| `relative_humidity_2m` | Relative humidity; Open-Meteo describes it as calculated from temperature and 2 m dew point for ECMWF. | P9: %; P10: %; P11: % | PRESENTE | Não homologada |
| `relative_humidity_850hPa` | Relative humidity at the specified atmospheric pressure level. | P9: %; P10: %; P11: % | PRESENTE | Não homologada |
| `surface_pressure` | Actual atmospheric pressure at surface level; Open-Meteo documents it as calculated from mean sea-level pressure, 2 m temperature and terrain elevation. | P9: hPa; P10: hPa; P11: hPa | PRESENTE | Não homologada |
| `temperature_2m` | Air temperature 2 metres above ground. | P9: °C; P10: °C; P11: °C | PRESENTE | Não homologada |
| `temperature_500hPa` | Atmospheric temperature at the 500 hPa pressure level. | P9: °C; P10: °C; P11: °C | PRESENTE | Não homologada |
| `temperature_850hPa` | Atmospheric temperature at the 850 hPa pressure level. | P9: °C; P10: °C; P11: °C | PRESENTE | Não homologada |
| `wind_direction_10m` | Wind direction at 10 metres above ground; API direction is calculated from U and V components. | P9: °; P10: °; P11: ° | PRESENTE | Não homologada |
| `wind_speed_10m` | Wind speed at 10 metres above ground; API wind speed is calculated from U and V components. | P9: km/h; P10: km/h; P11: km/h | PRESENTE | Não homologada |

## Disponibilidade por candidato

Valores disponíveis contam instantes distintos válidos em staging; null permanece ausência, nunca zero.

| Candidato | Variável | Esperados | RAW válidos | Staging válidos | Nulos | Campos ausentes | Inválidos | Ausentes (registros) | Disponibilidade | Ausência | Duplicidades | RAW/staging divergências |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P9 | `cape` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `dew_point_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `geopotential_height_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `geopotential_height_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `precipitation` | 48 | 47 | 47 | 1 | 0 | 0 | 0 | 97.91666666666667% | 2.0833333333333335% | 0 | 0 |
| P9 | `pressure_msl` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `relative_humidity_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `relative_humidity_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `surface_pressure` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `temperature_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `temperature_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `temperature_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `wind_direction_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P9 | `wind_speed_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `cape` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `dew_point_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `geopotential_height_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `geopotential_height_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `precipitation` | 48 | 47 | 47 | 1 | 0 | 0 | 0 | 97.91666666666667% | 2.0833333333333335% | 0 | 0 |
| P10 | `pressure_msl` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `relative_humidity_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `relative_humidity_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `surface_pressure` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `temperature_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `temperature_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `temperature_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `wind_direction_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P10 | `wind_speed_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `cape` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `dew_point_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `geopotential_height_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `geopotential_height_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `precipitation` | 48 | 47 | 47 | 1 | 0 | 0 | 0 | 97.91666666666667% | 2.0833333333333335% | 0 | 0 |
| P11 | `pressure_msl` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `relative_humidity_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `relative_humidity_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `surface_pressure` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `temperature_2m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `temperature_500hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `temperature_850hPa` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `wind_direction_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |
| P11 | `wind_speed_10m` | 48 | 48 | 48 | 0 | 0 | 0 | 0 | 100.0% | 0.0% | 0 | 0 |

## Unidades e conversões

As unidades literais foram comparadas entre hourly_units do RAW e unit do staging. Nenhuma transformação foi identificada ou aplicada; unidade padronizada permanece indefinida.

## Governança e ausências

- Protocolo de ausência: `PROTOCOLO_NAO_APROVADO`.
- COND-05: `PENDENTE_DE_EVIDENCIA_E_APROVACAO`.
- IMP-06: `CONFIRMADO_E_QUANTIFICADO`.
- Decisões por par: `{'P10/P11': 'NAO_APTO', 'P9/P10': 'NAO_APTO', 'P9/P11': 'NAO_APTO'}`; global `NENHUM_PAR_APTO`; quantitativo `BLOQUEADA`.
- Proposta pendente: preservar null como MISSING e explicitar denominadores; não imputar, interpolar ou tratar como zero.

## Fontes e integridade

- `raw/g74_p0/p9_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` — PRESENTE; SHA-256 `d06871b6e3221bc993aded15f340ffe9cf5a35552326d7b5408b3b05fcd1b068`.
- `raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` — PRESENTE; SHA-256 `4b245ddf0c223de2b2de6077605b94a675c3cd83078fdd1a6c1dc68c84dd87a6`.
- `raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json` — PRESENTE; SHA-256 `554d6e40954bb684b368319b1c55d50aba4ca753788af32d2eef4fcc1ba2a314`.
- `research_outputs/PVCA-01.1/P10/staging_p10.json` — PRESENTE; SHA-256 `92db6b35d8c64b5117ebbf65182897d7950979da4cb38e46126113742d60f2fc`.
- `raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json` — PRESENTE; SHA-256 `aa1be4dfd2c4bbd8b61c0fa6ce9d15f64f3eb6440423276a0b604802ff70d285`.
- `research_outputs/PVCA-01.1/P11/staging_p11.json` — PRESENTE; SHA-256 `5c7972f9cf9f4e7f467bdfebfd40d2472169b0571c1aaa5008278cf0473b40a4`.
- `research_outputs/MP-01.24.1/WP-01/desenho_governanca_cientifica_v1.md` — PRESENTE; SHA-256 `3a9fdb3aedd42ae3b7faea9aa949433189dacd6fa9c8b46321187d90f86516d1`.
- `research_outputs/MP-01.24.1/WP-01/pacote_a_governanca_v1.json` — PRESENTE; SHA-256 `9891337e8d70ee4572e8a18695370d99c4ba3f33cb1c66248ac31b5f8cd50ee3`.
- `research_outputs/MP-01.24.1/WP-01/registro_decisoes_metodologicas_v1.json` — PRESENTE; SHA-256 `36230fc5d6a50c4b990aa47f34c9276545f758485bb463ada38607148bced250`.
- `research_outputs/MP-01.24.1/WP-02/indice_referencias_pacote_b_v3.json` — PRESENTE; SHA-256 `1be4defc47e6e332e5ed26a65d2185dab8528fda4bb3cdc5010c18626e606f6a`.
- `research_outputs/MP-01.24.1/WP-02/manifesto_integridade_pacote_b_v3.json` — PRESENTE; SHA-256 `85d34997e0e8d3d5bdca562198b63d39e98bbde4d7e6e63c6902beb358a8677c`.
- `research_outputs/MP-01.24.1/WP-02/pacote_b_proveniencia_auditoria_integral_v3.json` — PRESENTE; SHA-256 `b0c345731954adf3063842f984f840295a27f3ec07512d3ef7ddfe2a83d0bdc6`.
- `research_outputs/MP-01.24.1/WP-02/relatorio_pacote_b_proveniencia_auditoria_integral_v3.md` — PRESENTE; SHA-256 `797fb586998a92ac2c5d2c9b97ea706b1c39388e0929c44bb8e020fb67bc3109`.
- `research_outputs/MP-01.24.1/WP-03/evidencia_execucao_wp03_v1.json` — PRESENTE; SHA-256 `694b5d2feb8ac9e7191e86a27de3328e4a1fda24582d60b3711a42b77643c824`.
- `research_outputs/MP-01.24.1/WP-03/indice_referencias_pacote_c_v1.json` — PRESENTE; SHA-256 `3596e2e6db36172318008aa6427ca27bcc1527517b9d027b54ab13f1085f43cd`.
- `research_outputs/MP-01.24.1/WP-03/manifesto_integridade_pacote_c_v1.json` — PRESENTE; SHA-256 `43632d2f4398a248d8efd742dde27429cac13cee1ec073c29db437a28d9062a0`.
- `research_outputs/MP-01.24.1/WP-03/pacote_c_identidade_equivalencia_espacial_v1.json` — PRESENTE; SHA-256 `2f8d8bba88b933b9ce62dd772a48a3985b7d576c9530b23d77518f7e2a45ab7f`.
- `research_outputs/MP-01.24.1/WP-03/relatorio_pacote_c_identidade_equivalencia_espacial_v1.md` — PRESENTE; SHA-256 `f110340159ef2cb57d275ab364f9133744dcc71908b7753d31cc8d6ba70cf7d2`.
- `research_outputs/MP-01.24.1/WP-04/evidencia_execucao_wp04_v1.json` — PRESENTE; SHA-256 `70f1d47e082e051e2eb66eae525e637185dfef2e2943591af69790c493bd4af5`.
- `research_outputs/MP-01.24.1/WP-04/indice_referencias_pacote_d_v1.json` — PRESENTE; SHA-256 `cb8b8dc3c67af9ea015b18833d1d53355d73a1d11be5c5d5e7409bf78e9cfde7`.
- `research_outputs/MP-01.24.1/WP-04/manifesto_integridade_pacote_d_v1.json` — PRESENTE; SHA-256 `03644ca076d5f70aab1b32344b0c5eeb7afb8180aa5a5e7ed0daedd2097c260a`.
- `research_outputs/MP-01.24.1/WP-04/pacote_d_compatibilidade_temporal_v1.json` — PRESENTE; SHA-256 `cef209b6245bbfa04b65d74687e7967877d2a799b65a2e8f8575d69070a4f0f0`.
- `research_outputs/MP-01.24.1/WP-04/relatorio_pacote_d_compatibilidade_temporal_v1.md` — PRESENTE; SHA-256 `f207e2e96d74637ce74257cf42f4374bf3ee96d8428cce58b49364554f368c9b`.
- `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json` — PRESENTE; SHA-256 `5e6c776ce6955c0804e0b9fefb4f6f7043a14e542157e04bccb56c9839264242`.
- `research_outputs/MP-01.24.1/plano_saneamento_mp0124_4.json` — PRESENTE; SHA-256 `0af236b65e2d35114b02b65ca460a1f04920ba5396ffa2aebb96c427a0bc2cac`.
- `research_outputs/MP-01.24.1/registro_pendencias_mp0124_3.json` — PRESENTE; SHA-256 `23b2889d2033dba5bc9cdc68f9aa30f634b1a790d1a48597109233b0cd2dc3c3`.
- `research_outputs/PVCA-01.1/ANALISE_INTEGRADA_POS_V8.md` — PRESENTE; SHA-256 `83976598409297cbc36df4c73701d076643b3bff7a654778e759f0110b3b2719`.
- `research_outputs/PVCA-01.1/MANIFESTO_INTEGRACAO_P9.json` — PRESENTE; SHA-256 `13682174bad9dae32bbf0f62d020be3bd12acd652650db928ee15a441c869885`.
- `research_outputs/PVCA-01.1/MANIFESTO_VINCULACAO_RAW_STAGING_P10_P11_V1_20261128.json` — PRESENTE; SHA-256 `f8ccdddba455652fbf5148a82ff049d353445b829df56422a6e4a972742222b8`.
- `research_outputs/PVCA-01.1/P10/manifesto_integracao_p10.json` — PRESENTE; SHA-256 `a1b42e7073bd11f312de01bb7a7933eff29cefac8b00964e64af3af4c36ecb44`.
- `research_outputs/PVCA-01.1/P10/staging_p10_resultado.json` — PRESENTE; SHA-256 `a5b584b09a4ea731d5b0a6c68fb012e327cbbfc8c34f5247e8aa05795c88163f`.
- `research_outputs/PVCA-01.1/P11/manifesto_integracao_p11.json` — PRESENTE; SHA-256 `cc11e6a2757ad1a6ce0039a59cf83339ddbc3bb76bb8f2f0550e99ea43473347`.
- `research_outputs/PVCA-01.1/P11/staging_p11_resultado.json` — PRESENTE; SHA-256 `688650bb1f4220d5adda4db250a32e4cd4284d3e72379a9a9ed6ae8a6eb995c3`.
- `research_outputs/PVCA-01.1/RELATORIO_EVIDENCIAS_PRIMARIAS_P10_P11_20261128_190411.json` — PRESENTE; SHA-256 `438f9ee2d6bf1cb07271d993c92389a28ff993bd15ec16169b153c42de178227`.
- `research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V3_20261128.json` — PRESENTE; SHA-256 `bcfcf229ae526fe9a4fdbc4677f37cdefb09303b7306f4812eaa24fe6ebde76b`.
- `research_outputs/PVCA-01.1/RELATORIO_EVIDENCIA_SPACIAL_TEMPORAL_PARES_V4_20261128.json` — PRESENTE; SHA-256 `56077f0edf00ca446b90d88c4aa0119efe7d54e796304b88c34f17cda8a967b2`.
- `research_outputs/PVCA-01.1/marco_comparativo_p9_p10_v3.json` — PRESENTE; SHA-256 `33221581085c8d305b4bfb431cd37e00b43812e089f93a189a1c6a011fa49b6e`.
- `research_outputs/PVCA-01.1/marco_portal_consolidado_p9_p10_p11_v4_1.json` — PRESENTE; SHA-256 `f4abdfa886b26a351ae3c526bd34cec44618bd1714f5b4f89518b80ee9df1ee1`.
- `research_outputs/PVCA-01.1/matriz_evidencias_consolidada.json` — PRESENTE; SHA-256 `e1ebd2282a06af14103fcdc4731f2f5db3ec9cf26d8de36b250a7a49b7efd7a3`.
- `research_outputs/PVCA-01.1/staging_p9_resultado.json` — PRESENTE; SHA-256 `565cb08bee2102cbbf5303b7eb219c7c7860fe6f563ac822f43d868c5255324f`.
- `tools/pvca01_1_conciliacao_governanca.py` — PRESENTE; SHA-256 `d44942252e4fba3d58da7ef788e9264e4c2e1fb68b753f63f4c54c903a25f8e6`.
- `tools/test_pvca01_1_conciliacao_governanca.py` — PRESENTE; SHA-256 `0f863501ad6edfb8b8a4012b98aa4ebba9d2b4afc4c15fdebfeec9e50ed1ff57`.

## Testes

- `wp05_especifica`: **PASSOU** (Ran 19 tests in 0.001s).
- `focada_reconciliador`: **PASSOU** (Ran 116 tests in 30.189s).
- `regressao_PVCA01_1`: **FALHOU** (Ran 164 tests in 30.152s).

## Limitações

- The 14 observed variables are not automatically the methodologically required variable set; WP-01 DM-04 is pending.
- Equal identifier and literal unit establish only structural alignment; they do not homologate scientific meaning or comparability.
- The Open-Meteo documentation describes API fields and units but does not approve the project's scientific definitions or use.
- A null precipitation value is a missing observation, not zero precipitation and not evidence of absence of a weather phenomenon.
- No conversion, imputation, interpolation, extrapolation, or quantitative comparison was performed.
