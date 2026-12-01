# MP-01.24 / WP-03 — Identidade e equivalência espacial

Gerado UTC: 2026-12-01T14:16:43.802544+00:00

## Resumo

Os três registros primários têm a mesma localização reportada pela API (latitude, longitude, elevação), modelo e seleção `land`, com respostas ligadas aos respectivos staging. A identidade física da célula permanece não comprovada: não há ID/índice de grade. Coordenadas iguais não foram tratadas como ID.

| Candidato | Run UTC | Coordenada solicitada | Centro retornado | CRS documentado | Resolução nominal | Seleção | ID físico |
|---|---|---|---|---|---|---|---|
| P9 | 2026-10-03T00:00 | {'latitude': '-21.7874', 'longitude': '-46.5614'} | {'latitude': -21.75, 'longitude': -46.5} | COMPROVADO WGS84 | COMPROVADO 0.25 degree (~25 km nominal) | land | NAO_LOCALIZADO |
| P10 | 2026-04-02T00:00 | {'latitude': '-21.7874', 'longitude': '-46.5614'} | {'latitude': -21.75, 'longitude': -46.5} | COMPROVADO WGS84 | COMPROVADO 0.25 degree (~25 km nominal) | land | NAO_LOCALIZADO |
| P11 | 2026-04-15T00:00 | {'latitude': '-21.7874', 'longitude': '-46.5614'} | {'latitude': -21.75, 'longitude': -46.5} | COMPROVADO WGS84 | COMPROVADO 0.25 degree (~25 km nominal) | land | NAO_LOCALIZADO |

## Classificação por par

| Par | Localização reportada | Equivalência física | Fundamentação |
|---|---|---|---|
| P9/P10 | EQUIVALENCIA_COMPROVADA | EQUIVALENCIA_NAO_COMPROVADA | CRS/resolução nominal documentados; identificador físico ausente. |
| P9/P11 | EQUIVALENCIA_COMPROVADA | EQUIVALENCIA_NAO_COMPROVADA | CRS/resolução nominal documentados; identificador físico ausente. |
| P10/P11 | EQUIVALENCIA_COMPROVADA | EQUIVALENCIA_NAO_COMPROVADA | CRS/resolução nominal documentados; identificador físico ausente. |

## Evidência e proveniência espacial

### P9

- RAW: `raw/g74_p0/p9_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` — SHA-256 `d06871b6e3221bc993aded15f340ffe9cf5a35552326d7b5408b3b05fcd1b068`.
- Staging: `raw/g74_p0/canonical_staging/regression_ecmwf_ifs025_20261003T0000_20261015T172716Z.json` — SHA-256 `4b245ddf0c223de2b2de6077605b94a675c3cd83078fdd1a6c1dc68c84dd87a6`.
- RAW/staging: `CONTRADITORIO`; vínculo primário: `COMPROVADO`.
- Coordenadas solicitadas: `{'latitude': '-21.7874', 'longitude': '-46.5614'}`; retornadas: `{'latitude': -21.75, 'longitude': -46.5}`; elevação reportada: `1208.0` m.
- CRS: `COMPROVADO` (WGS84); resolução nominal: `COMPROVADO` (0.25 degree (~25 km nominal)).
- Célula física: `NAO_LOCALIZADO`; seleção `land`: `COMPROVADO`; regra exata/índice: `NAO_LOCALIZADO`.

### P10

- RAW: `raw/g74_p0/p9_ecmwf_ifs025_20260402T0000_20261015T172714Z.json` — SHA-256 `554d6e40954bb684b368319b1c55d50aba4ca753788af32d2eef4fcc1ba2a314`.
- Staging: `research_outputs/PVCA-01.1/P10/staging_p10.json` — SHA-256 `92db6b35d8c64b5117ebbf65182897d7950979da4cb38e46126113742d60f2fc`.
- RAW/staging: `COMPROVADO`; vínculo primário: `COMPROVADO`.
- Coordenadas solicitadas: `{'latitude': '-21.7874', 'longitude': '-46.5614'}`; retornadas: `{'latitude': -21.75, 'longitude': -46.5}`; elevação reportada: `1208.0` m.
- CRS: `COMPROVADO` (WGS84); resolução nominal: `COMPROVADO` (0.25 degree (~25 km nominal)).
- Célula física: `NAO_LOCALIZADO`; seleção `land`: `COMPROVADO`; regra exata/índice: `NAO_LOCALIZADO`.

### P11

- RAW: `raw/g74_p0/p9_ecmwf_ifs025_20260415T0000_20261015T172715Z.json` — SHA-256 `aa1be4dfd2c4bbd8b61c0fa6ce9d15f64f3eb6440423276a0b604802ff70d285`.
- Staging: `research_outputs/PVCA-01.1/P11/staging_p11.json` — SHA-256 `5c7972f9cf9f4e7f467bdfebfd40d2472169b0571c1aaa5008278cf0473b40a4`.
- RAW/staging: `COMPROVADO`; vínculo primário: `COMPROVADO`.
- Coordenadas solicitadas: `{'latitude': '-21.7874', 'longitude': '-46.5614'}`; retornadas: `{'latitude': -21.75, 'longitude': -46.5}`; elevação reportada: `1208.0` m.
- CRS: `COMPROVADO` (WGS84); resolução nominal: `COMPROVADO` (0.25 degree (~25 km nominal)).
- Célula física: `NAO_LOCALIZADO`; seleção `land`: `COMPROVADO`; regra exata/índice: `NAO_LOCALIZADO`.

## Fonte técnica oficial

- [ECMWF Forecast API](https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single) (acesso 2026-12-01): ecmwf_ifs025 is IFS Open-Data at 0.25 degree (~25 km); API output latitude/longitude are WGS84 coordinates of the grid-cell center.
- [Weather Forecast API documentation](https://open-meteo.com/en/docs) (acesso 2026-12-01): cell_selection=land prefers a suitable land cell with similar elevation; API response latitude/longitude denote the center of the selected grid cell.
- [Single Runs API](https://open-meteo.com/en/docs/single-runs-api) (acesso 2026-12-01): run is the UTC model initialization time; a requested archived run may return an error if unavailable.

A documentação explica a semântica geral. A associação a cada candidato foi feita somente quando o modelo e os campos correspondentes estão presentes em RAW primário ligado por hash/conteúdo ao staging.

## Governança e pendências

- Decisões preservadas: `{'P10/P11': 'NAO_APTO', 'P9/P10': 'NAO_APTO', 'P9/P11': 'NAO_APTO'}`.
- Resultado global: `NENHUM_PAR_APTO`.
- Comparação quantitativa: `BLOQUEADA`.
- COND-03: PARCIALMENTE_ATENDIDA: API CRS WGS84 e resolução nominal do modelo documentados; ID físico/equivalência da célula não demonstrados.
- IMP-03: PARCIALMENTE_REDUZIDO: CRS e resolução nominal disponíveis por documentação oficial; identificador da célula, transformação e equivalência física continuam ausentes.

Nenhum par foi declarado apto. A localização reportada equivalente não demonstra identidade física da grade nem altera a governança.

## Testes

- `focada`: **PASSOU** (sem resumo).
- `regressao_PVCA01_1`: **FALHOU** (sem resumo).

## Limitações

- Official API documentation defines general field semantics; it does not supply the cell index for these individual runs.
- CRS/resolution values are documentation-derived and cross-referenced to the linked model/request; they are not fields stored in the original response JSON.
- The reported center coordinates, elevation and `land` selection agree across these linked records, but do not establish physical cell identity.
- No external grid file, per-run cell identifier, or deterministic cell-selection index was located.
- No geometric or quantitative comparison was performed; no pair eligibility was changed.
