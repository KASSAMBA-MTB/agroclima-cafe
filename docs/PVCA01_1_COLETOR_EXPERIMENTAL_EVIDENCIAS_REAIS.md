# Coletor experimental de evidências reais PVCA-01.1

## Escopo e isolamento

`tools/pvca01_1_coletor_evidencias_reais.py` faz requisições GET diretamente ao Open-Meteo Single Runs API. É um utilitário independente: não importa Django, não usa o consumidor operacional, não persiste no banco e não altera RAW/staging/P9/P10/P11 existentes.

O coletor captura novamente quatro inicializações arquivadas: P9 run 2026-10-03, P10 run 2026-04-02, P10 suplementar run 2026-04-14 e P11 run 2026-04-15 (UTC). A aquisição suplementar de 14 de abril é identificada separadamente; ela não é renomeada nem tratada como a captura original do pacote P10.

Para todas as requisições são preservados os parâmetros declarados nos manifests existentes: latitude/longitude solicitadas `-21.7874/-46.5614`, timezone `GMT`, `cell_selection=land`, modelo `ecmwf_ifs025`, `forecast_days=2` e as 14 variáveis horárias. Os tempos e coordenadas retornados pelo provedor são registrados separadamente dos parâmetros solicitados.

## Proveniência e privacidade

O coletor registra endpoint, método, URL e parâmetros exatos, versão do coletor, instante UTC inicial/final da requisição, status HTTP e allowlist de cabeçalhos da resposta. Não envia credenciais, não registra cabeçalhos de autenticação e rejeita nomes de parâmetros que indiquem token, chave, segredo, senha ou credencial.

O corpo de cada resposta é gravado sem reserialização em `raw/*.response.json`; seu SHA-256 é calculado sobre os bytes gravados. Um sidecar registra metadados reportados, unidades, início/fim/frequência, timestamps inválidos/duplicados/lacunas, variáveis ausentes/malformadas e valores `null`. HTTP errors preservam o corpo de erro quando recebido; falhas de transporte ficam registradas sem inventar corpo/resposta.

O identificador nativo de célula/pixel não é retornado pela API. O relatório registra o centro de célula WGS84 retornado, `cell_selection`, modelo e resolução documentada como identidade observável composta, sem afirmar um ID nativo. Coordenadas solicitadas e coordenadas retornadas não são confundidas.

O vínculo de uma nova requisição para o run P11 identifica apenas esta nova captura. Não retroatribui ao RAW histórico do P11 a hora original, o endpoint ou metadados que não constavam nele.

## Execução

Usar sempre um diretório de saída novo sob `research_outputs/PVCA-01.1/EVIDENCIAS_COLETOR_INDEPENDENTE/`. O programa recusa sobrescrever diretório existente e rejeita destinos fora dessa árvore.

```powershell
$runId = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$out = "research_outputs/PVCA-01.1/EVIDENCIAS_COLETOR_INDEPENDENTE/$runId"
.\.venv\Scripts\python.exe tools\pvca01_1_coletor_evidencias_reais.py --output $out --timeout 45
```

Saídas: respostas brutas em `raw/`, um sidecar `.metadata.json` por tentativa, `manifest.json` e `index.json` com hashes verificáveis. Status diferente de sucesso é gravado e causa código de saída não zero; não deve ser tratado como aquisição bem-sucedida.

## Interpretação

O manifesto calcula somente a interseção exata de timestamps UTC entre respostas estruturalmente completas. Não calcula métricas meteorológicas, não qualifica compatibilidade científica e inclui os estados prévios como decisões imutáveis. Qualquer sobreposição nova é uma observação adicional vinculada às capturas identificadas; não altera P9/P10 `NAO_APTO`, P9/P11 `NAO_APTO`, P10/P11 `INDETERMINADO`, `NENHUM_PAR_APTO`, métricas bloqueadas ou autorização pendente.

## Referências do contrato

- [Open-Meteo Single Runs API](https://open-meteo.com/en/docs/single-runs-api): recuperação de runs individuais por parâmetro `run` e endpoint de arquivo.
- [Open-Meteo ECMWF API](https://open-meteo.com/en/docs/ecmwf-api?models=ecmwf_ifs%2Cecmwf_ifs025%2Cecmwf_aifs025_single): variáveis, seleção de modelo e documentação espacial do IFS.
