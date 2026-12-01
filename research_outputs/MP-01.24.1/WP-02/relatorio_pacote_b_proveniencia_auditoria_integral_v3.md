# MP-01.24 / WP-02 — Auditoria integral de proveniência e integridade v3

Gerado UTC: 2026-12-01T13:16:40.597419+00:00

## Resultado

As decisões congeladas foram preservadas: P9×P10, P9×P11 e P10×P11 = `NAO_APTO`; resultado global `NENHUM_PAR_APTO`; comparação quantitativa `BLOQUEADA`.

## Execuções

| Execução | Resposta | Resultado meteorológico | Vínculo |
|---|---:|---|---|
| `20261003T000000Z` | 5319 bytes; SHA-256 `24c9d18193dda53bffad6506908ab1d266984e34180f5852fc77ddd4e35fe3fd` | JSON válido; 48 horários (2026-10-03T00:00–2026-10-04T23:00), 14 variáveis, -21.75, -46.5 GMT | P9 parcial |
| `20261201T010000Z` | 111 bytes; SHA-256 `a7c92cb9c4a38ea06b14de3860198a75cce1287dd8e96a8d2bedb6057dfec85a` | JSON válido de erro: `The requested model run is not available. Model: ecmwf_ifs025, run: 2026-12-01T01:00Z`; HTTP 400; 0 tempos/variáveis retornados | sem vínculo localizado |

### Resposta de 01/12/2026

Conteúdo integral (111 bytes):

```json
{"error":true,"reason":"The requested model run is not available. Model: ecmwf_ifs025, run: 2026-12-01T01:00Z"}
```

É JSON sintaticamente válido, mas não contém dados meteorológicos. O corpo informa que o run ECMWF IFS 0.25° de 2026-12-01T01:00Z não estava disponível; os registros associados anotam HTTP 400, `available=false` e `run_valid=false`.

## Integridade e cadeia documental

Foram recalculados hashes de 63 arquivos: 60 coincidem com o índice v2, 0 divergem e 1 coincidem com hash explicitamente declarado no manifesto MP-01.24.3. Os 21 confrontos dos manifestos das execuções (incluindo `supersedes`) confirmaram hashes e presença, sem ausências. O confronto detalhado está no JSON canônico. Igualdade de hash não autentica a fonte.

A execução de 03/10 possui manifesto v1 e v2. O v2 declara substituir v1; o relatório registra a validação de cada arquivo e da referência `supersedes`. Para 01/12 há apenas manifesto v1. Relatórios JSON/Markdown são derivados e não substituem a resposta original.

## Aquisição

Em 03/10, contrato e manifesto declaram `acquisition_authorized=true` e `acquisition_enabled=false`, enquanto o registro/proveniência preservam URL, HTTP 200 e resposta. Isso comprova armazenamento de uma resposta registrada, mas não reconstrói como/por quem foi obtida. Em 01/12, a requisição falhou com HTTP 400; não houve resposta meteorológica válida. Autorização não é evidência da execução da requisição.

## Vínculos com candidatos

- **P9:** vínculo parcial da resposta de 03/10 com RAWs P9 que compartilham prefixo semântico, data do run, modelo e parâmetros. O contrato da execução não cita P9; essa correlação não demonstra identidade científica.
- **P10/P11:** nenhum vínculo direto localizado para as duas execuções. Modelo e coordenadas compartilhados não são suficientes.

## Compatibilidade temporal, espacial e de variáveis

A resposta de 03/10 é horária, GMT, cobrindo 48 tempos de 03/10 00Z a 04/10 23Z, com passos de 60 min, 14 variáveis e unidades declaradas. CAPE, temperatura, umidade, precipitação, vento e pressão estão presentes; precipitation tem 1 ausência e as demais 0. O URL corresponde aos parâmetros registrados. O run é de 03/10, mas o recebimento registrado é 01/12/2026 01:04:41Z. A matriz congelada MP-01.24 registra P9 em 03–04/10/2026, P10 em 02–03/04/2026 e P11 em 15–16/04/2026; não há janela válida comum em nenhum par. A tentativa de 01/12/2026 01:00Z foi recebida às 01:03:35Z e não tem valid times. Referência: `research_outputs/MP-01.24.1/matriz_compatibilidade_mp0124_2.json`.

A matriz reporta precipitation com 47 valores numéricos e 1 ausência em 48 por caso; para P11 relata CAPE=0 em 48/48 valores do staging e, separadamente, 4/4 no recorte analítico. Esses são valores declarados na matriz e não foram reproduzidos por reprocessamento integral dos arquivos candidatos.

A resposta válida retorna -21.75, -46.5 para solicitação -21.7874, -46.5614. Célula física, CRS, resolução e grade não comprovados. É necessária documentação oficial/versionada da grade e da regra de seleção `land`; nenhum identificador foi inferido.

## Correção metodológica materializada

O Pacote B v2 declarou como critério de caso a identificação pelo caminho (P9=13, P10=1, P11=0). Há RAWs com prefixo `p9_` datados de 02/04 e 15/04, enquanto a matriz congelada associa essas datas a P10 e P11. O RAW `temporal_overlap_p10` é de 14/04, distinto do run P10 congelado em 02/04. Sem IDs cruzados, a atribuição dos artefatos de abril é indeterminada e as contagens por caminho não classificam a identidade dos candidatos.

A fonte de código específica do gerador v2 não foi localizada na pasta WP-02. O arquivo v2 declara o critério de caminho. O gerador v1 disponível foi inspecionado: usa regex em caminho/texto, sem atribuição semântica por schema, inspeção da resposta original ou reconciliação sistemática de manifestos. O auditor v3 correlaciona IDs, manifestos, URLs, conteúdo da resposta e datas da matriz, sem promover ligações fracas.

O script desta auditoria liga registros por IDs internos, caminhos manifestados, hashes recalculados e campos estruturados da resposta; extrai variáveis/horários, verifica o conteúdo JSON e compara URLs com parâmetros. A atribuição por candidato permanece separada e cautelosa. O script é read-only quanto às evidências de origem e grava somente os quatro artefatos v3 e a si próprio nesta pasta.

## Limites e evidências pendentes

Não há log HTTP/recibo independente que confirme a captura de 03/10; não há CRS/grade documentado nos artefatos locais; não há vínculo explícito com P9 no contrato; janelas comparáveis de P9/P10/P11 não foram demonstradas nesta auditoria. Esses limites mantêm bloqueadas a homologação e a comparação quantitativa.

## Referências

JSON canônico: `pacote_b_proveniencia_auditoria_integral_v3.json`. Manifesto: `manifesto_integridade_pacote_b_v3.json`. Índice: `indice_referencias_pacote_b_v3.json`. Script reproduzível: `auditar_proveniencia_integral_v3.py`.
