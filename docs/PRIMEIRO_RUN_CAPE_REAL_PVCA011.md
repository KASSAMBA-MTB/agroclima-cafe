# Primeiro RUN CAPE Real — PVCA-01.1

## Autorização

A execução foi autorizada para obter e registrar evidências reais necessárias aos contratos A, B e C. A autorização não concedeu homologação científica, liberação do Gate ou alteração arquitetural.

## Resultado

- RUN UTC registrado: `2026-10-03T00:00:00Z`
- Município: Andradas
- IBGE: `3102605`
- Fonte: Open-Meteo Single Runs API
- Modelo: `ecmwf_ifs025`
- Coordenadas solicitadas: `-21.7874, -46.5614`
- Coordenadas retornadas: `-21.75, -46.5`
- HTTP: `200`
- Recebido em UTC: `2026-12-01T01:04:41Z`
- Cobertura: 48 timestamps e 14 variáveis
- SHA256 da resposta: `24c9d18193dda53bffad6506908ab1d266984e34180f5852fc77ddd4e35fe3fd`

## Contratos

- A — Disponibilidade real: efetivamente demonstrada pela resposta HTTP 200.
- B — Identidade física da célula: não comprovada; a resposta fornece centro retornado, mas não grade, CRS, resolução ou identificador físico.
- C — Proveniência: documento preservado e hashes verificados; autenticidade externa independente não foi demonstrada.
- D — Decisão científica: pendente.

O Gate permanece BLOQUEADO, a aquisição permanece DESABILITADA e não houve homologação científica.

## Evidências

Diretório:

`research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/EXECUCOES_REAL_V1/20261003T000000Z/`

O diretório contém a resposta original, contrato candidato, evidências A-C, registro de execução, relatório JSON/Markdown e manifestos V1/V2.

Também foi preservada a primeira tentativa real com RUN `2026-12-01T01:00:00Z`, que recebeu HTTP 400 porque o modelo informou que o RUN não estava disponível.

## Testes

- Testes específicos do primeiro RUN real: 7 aprovados.
- Regressão PVCA-01.1: 118 aprovados.
