# PVCA-01.1 — Verificação independente de integridade CAPE V1

## Objetivo

Verificar, em modo somente leitura, os hashes registrados no manifesto de governança, a presença dos cinco artefatos congelados, a preservação do Gate CAPE V2 e os controles que mantêm aquisição/homologação desabilitadas.

## Saídas possíveis

- `APROVADO`: hashes e controles válidos e inventário completo.
- `APROVADO_COM_PENDENCIA_DE_INVENTARIO`: hashes e controles válidos, mas há componente esperado não listado no manifesto.
- `REPROVADO`: hash divergente, arquivo ausente, Gate promovido, controle inseguro ou artefato congelado ausente.

A versão do manifesto gerada em 30/11/2026 não lista o próprio gerador de manifesto. O verificador aponta essa omissão como pendência de inventário, sem invalidar os hashes que foram efetivamente registrados. O verificador calcula e registra seu próprio SHA-256 no relatório, sem tentar incluí-lo recursivamente no manifesto que está verificando.

## Instalação

Extrair o pacote e executar `INSTALAR_VERIFICACAO_INTEGRIDADE_CAPE_V1.ps1` com `-ProjectRoot`. O instalador aborta se qualquer destino já existir.

## Execução

```powershell
Set-Location "C:\Users\Walter\agroclima-cafe"

$manifesto = ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\manifesto_governanca_cape_v1_f49d7728a7da.json"

.\.venv\Scripts\python.exe `
    .\tools\pvca01_1_verificar_integridade_governanca_cape_v1.py `
    --root "C:\Users\Walter\agroclima-cafe" `
    --manifest $manifesto
```

O relatório é gravado como um novo JSON em `RUN_CAPE_TEMPORAL/EVIDENCIAS_V1`, com nome derivado do conteúdo. Nenhum artefato de entrada é alterado.
