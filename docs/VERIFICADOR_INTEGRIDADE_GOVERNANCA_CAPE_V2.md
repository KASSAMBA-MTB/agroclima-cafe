# Verificador Independente de Integridade — Governança CAPE V2

## Finalidade

Verificar, em modo somente leitura, a cadeia documental `manifesto V1 -> relatório independente V1 -> manifesto V2`, incluindo hashes dos componentes, hashes dos cinco artefatos congelados, completude do inventário V2, estado do Gate e controles de segurança.

## Entradas esperadas

- Manifesto V2: `research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/EVIDENCIAS_V1/manifesto_governanca_cape_v2_fc6748b24915.json`
- Manifesto V1 referenciado: `manifesto_governanca_cape_v1_f49d7728a7da.json`
- Relatório independente V1: `relatorio_integridade_independente_cape_v1_cd2bf397ac67.json`

O verificador confirma os caminhos e vínculos SHA-256 desses artefatos. Uma alteração de nome/caminho no marco atual é tratada como divergência, não como substituição automática.

## Execução no PowerShell

```powershell
Set-Location "C:\Users\Walter\agroclima-cafe"

$manifesto = ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\manifesto_governanca_cape_v2_fc6748b24915.json"

.\.venv\Scripts\python.exe `
    .\tools\pvca01_1_verificar_integridade_governanca_cape_v2.py `
    --root "C:\Users\Walter\agroclima-cafe" `
    --manifest $manifesto
```

## Critérios de aprovação

- 15 componentes do escopo V2 declarados, presentes e com SHA-256 correspondente.
- Cinco artefatos congelados presentes e com SHA-256 correspondente.
- Hash do manifesto V1 correspondente ao vínculo `supersedes_manifest`.
- Hash do relatório V1 correspondente ao vínculo `integrity_verification`.
- Relatório V1 ligado ao mesmo manifesto V1 e contendo exatamente a pendência histórica de inventário do gerador V1, sem erros.
- Cinco componentes adicionados na V2 identificados corretamente.
- Gate e conciliação permanecem `BLOQUEADO`.
- Aquisição, autorização, homologação científica e escrita nos congelados permanecem `false`.
- As cinco evidências científicas pendentes continuam registradas.

## Saída

O relatório é gravado com criação exclusiva em `research_outputs/PVCA-01.1/RUN_CAPE_TEMPORAL/EVIDENCIAS_V1/relatorio_integridade_independente_cape_v2_<hash>.json`.

Status `APROVADO` significa que a cadeia documental e os controles do escopo V2 foram verificados. `REPROVADO` significa que ao menos um vínculo, hash, item de inventário ou controle divergiu. O processo não corrige arquivos e não altera manifestos nem artefatos congelados.

## Limites

Esta verificação comprova integridade documental e preservação dos controles registrados. Não comprova existência de RUN CAPE real, disponibilidade de serviço, identidade física da célula, proveniência científica ou decisão científica favorável. Não habilita aquisição nem concede homologação.

## Testes

```powershell
Set-Location "C:\Users\Walter\agroclima-cafe"

.\.venv\Scripts\python.exe -m unittest `
    .\tests\test_pvca01_1_verificar_integridade_governanca_cape_v2.py `
    -v
```
