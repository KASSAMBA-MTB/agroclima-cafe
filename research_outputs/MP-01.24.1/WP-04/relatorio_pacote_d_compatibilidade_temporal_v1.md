# MP-01.24 / WP-04 — Compatibilidade temporal

Gerado UTC: 2026-12-01T14:49:54.908413+00:00

## Resumo

As janelas foram calculadas com forecast_datetime efetivamente presente em RAW e staging vinculados. A ausência de interseção refere-se somente a estes registros e não implica incompatibilidade permanente. Nenhuma métrica foi calculada e as decisões de elegibilidade foram preservadas.

| Candidato | Run UTC | Janela válida UTC | Instantes | Registros | Cadência | Horizonte (h) | Integridade temporal |
|---|---|---|---:|---:|---|---|---|
| P9 | 2026-10-03T00:00:00+00:00 | 2026-10-03T00:00:00+00:00 – 2026-10-04T23:00:00+00:00 | 48 | 672 | 3600 s | 0.0–47.0 | COMPROVADO |
| P10 | 2026-04-02T00:00:00+00:00 | 2026-04-02T00:00:00+00:00 – 2026-04-03T23:00:00+00:00 | 48 | 672 | 3600 s | 0.0–47.0 | COMPROVADO |
| P11 | 2026-04-15T00:00:00+00:00 | 2026-04-15T00:00:00+00:00 – 2026-04-16T23:00:00+00:00 | 48 | 672 | 3600 s | 0.0–47.0 | COMPROVADO |

## Compatibilidade entre pares

| Par | Interseção | Duração | Run (segundos, lado esquerdo − direito) | Horizonte (diferença em horas) | Decisão científica |
|---|---|---:|---:|---|---|
| P9/P10 | SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA (None – None) | None | 15897600.0 | {'start_left_minus_right': 0.0, 'end_left_minus_right': 0.0} | NAO_APTO |
| P9/P11 | SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA (None – None) | None | 14774400.0 | {'start_left_minus_right': 0.0, 'end_left_minus_right': 0.0} | NAO_APTO |
| P10/P11 | SEM_SOBREPOSICAO_NA_JANELA_DOCUMENTADA (None – None) | None | -1123200.0 | {'start_left_minus_right': 0.0, 'end_left_minus_right': 0.0} | NAO_APTO |

## Evidência por candidato

### P9

- RAW `raw/g74_p0/p9_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` SHA-256 `d06871b6e3221bc993aded15f340ffe9cf5a35552326d7b5408b3b05fcd1b068`.
- Staging `raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` SHA-256 `4b245ddf0c223de2b2de6077605b94a675c3cd83078fdd1a6c1dc68c84dd87a6`.
- Vínculo primário: `COMPROVADO`; conciliação temporal RAW/staging: `COMPROVADO`.
- Run RAW: `2026-10-03T00:00`; staging: `['2026-10-03T00:00']`; UTC: `2026-10-03T00:00:00+00:00`.
- Representação forecast RAW: sem offset explícito; timezone `GMT`, offset `0` s.
- Registros staging: 672; instantes válidos comprovados: 48; duplicidades: `{'raw_time_values': 0, 'staging_timestamp_variable_keys': 0}`; lacunas: `[]`.
- Classificações: `temporal_integrity=COMPROVADO`; `temporal_provenance=COMPROVADO`; `timestamp_validity=COMPROVADO`; `timezone_declaration=PARCIALMENTE_COMPROVADO`; `temporal_coverage=COMPROVADO`; `forecast_horizon=COMPROVADO`; `raw_staging_consistency=COMPROVADO`

### P10

- RAW `raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json` SHA-256 `554d6e40954bb684b368319b1c55d50aba4ca753788af32d2eef4fcc1ba2a314`.
- Staging `research_outputs/PVCA-01.1/P10/staging_p10.json` SHA-256 `92db6b35d8c64b5117ebbf65182897d7950979da4cb38e46126113742d60f2fc`.
- Vínculo primário: `COMPROVADO`; conciliação temporal RAW/staging: `COMPROVADO`.
- Run RAW: `2026-04-02T00:00`; staging: `['2026-04-02T00:00:00+00:00']`; UTC: `2026-04-02T00:00:00+00:00`.
- Representação forecast RAW: sem offset explícito; timezone `GMT`, offset `0` s.
- Registros staging: 672; instantes válidos comprovados: 48; duplicidades: `{'raw_time_values': 0, 'staging_timestamp_variable_keys': 0}`; lacunas: `[]`.
- Classificações: `temporal_integrity=COMPROVADO`; `temporal_provenance=COMPROVADO`; `timestamp_validity=COMPROVADO`; `timezone_declaration=PARCIALMENTE_COMPROVADO`; `temporal_coverage=COMPROVADO`; `forecast_horizon=COMPROVADO`; `raw_staging_consistency=COMPROVADO`

### P11

- RAW `raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json` SHA-256 `aa1be4dfd2c4bbd8b61c0fa6ce9d15f64f3eb6440423276a0b604802ff70d285`.
- Staging `research_outputs/PVCA-01.1/P11/staging_p11.json` SHA-256 `5c7972f9cf9f4e7f467bdfebfd40d2472169b0571c1aaa5008278cf0473b40a4`.
- Vínculo primário: `COMPROVADO`; conciliação temporal RAW/staging: `COMPROVADO`.
- Run RAW: `2026-04-15T00:00`; staging: `['2026-04-15T00:00:00+00:00']`; UTC: `2026-04-15T00:00:00+00:00`.
- Representação forecast RAW: sem offset explícito; timezone `GMT`, offset `0` s.
- Registros staging: 672; instantes válidos comprovados: 48; duplicidades: `{'raw_time_values': 0, 'staging_timestamp_variable_keys': 0}`; lacunas: `[]`.
- Classificações: `temporal_integrity=COMPROVADO`; `temporal_provenance=COMPROVADO`; `timestamp_validity=COMPROVADO`; `timezone_declaration=PARCIALMENTE_COMPROVADO`; `temporal_coverage=COMPROVADO`; `forecast_horizon=COMPROVADO`; `raw_staging_consistency=COMPROVADO`

## Documentação oficial

- [Open-Meteo Single Runs API](https://open-meteo.com/en/docs/single-runs-api) (acesso 2026-12-01): run identifies the UTC initialization datetime; valid forecast outputs are distinct from initialization time.

## Governança

- Decisões por par: `{'P10/P11': 'NAO_APTO', 'P9/P10': 'NAO_APTO', 'P9/P11': 'NAO_APTO'}`.
- Global: `NENHUM_PAR_APTO`; quantitativo: `BLOQUEADA`.
- COND-04: PENDENTE_NAO_SATISFEITA: as três janelas atuais não se intersectam; adequação da janela requer desenho e aprovação metodológica WP-01.
- IMP-01: As janelas verificadas não se sobrepõem; esta conclusão é limitada aos registros atuais e não implica incompatibilidade permanente.
- IMP-04: run e forecast_datetime são parseáveis e ligados aos registros; representação sem offset no RAW e DM-06 pendente impedem homologar convenção temporal.

## Testes

- `wp04_especifica`: **PASSOU** — Ran 12 tests in 0.389s
- `focada_reconciliador`: **PASSOU** — Ran 97 tests in 30.023s
- `regressao_PVCA01_1`: **FALHOU** — Ran 145 tests in 30.129s

## Limitações

- Current valid-time windows are only 48 hourly instants per candidate and span 2 days; the report does not generalize beyond these archived runs.
- The RAW stores forecast timestamps without explicit ISO offset and declares GMT with UTC offset zero; run uses the documented UTC run parameter semantics.
- WP-01 DM-06 and DM-07 remain pending, so this audit does not approve the scientific temporal convention or comparison window.
- No interpolation, artificial window, timestamp shift, or comparative metrics were used.
