# Consolidação do manifesto de governança CAPE V2

## Objetivo

Criar um novo manifesto V2, imutável, a partir do manifesto V1 e do relatório independente. O processo acrescenta ao inventário o gerador do manifesto V1 e o verificador independente V1. Não edita o manifesto V1, o relatório de integridade nem os cinco artefatos congelados.

## Pré-condições

- O relatório deve ter schema `pvca01_1_relatorio_verificacao_independente_cape.v1`.
- O relatório deve estar `APROVADO_COM_PENDENCIA_DE_INVENTARIO`, sem erros.
- O SHA-256 do manifesto V1 deve coincidir com o hash registrado no relatório.
- Os dez itens originais e os cinco artefatos congelados devem continuar com seus hashes válidos.
- Gate e conciliação devem continuar `BLOQUEADO`.
- Aquisição, autorização e homologação devem permanecer falsas.

## Execução PowerShell

```powershell
Set-Location "C:\Users\Walter\agroclima-cafe"

$manifesto = ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\manifesto_governanca_cape_v1_f49d7728a7da.json"
$relatorio = ".\research_outputs\PVCA-01.1\RUN_CAPE_TEMPORAL\EVIDENCIAS_V1\relatorio_integridade_independente_cape_v1_cd2bf397ac67.json"

.\.venv\Scripts\python.exe `
    .\tools\pvca01_1_consolidar_manifesto_governanca_cape_v2.py `
    --root "C:\Users\Walter\agroclima-cafe" `
    --manifest $manifesto `
    --report $relatorio
```

## Saída

Novo arquivo `manifesto_governanca_cape_v2_<hash>.json` em `RUN_CAPE_TEMPORAL\EVIDENCIAS_V1`. O nome deriva do conteúdo. A criação usa modo exclusivo; nenhum arquivo existente é sobrescrito. Se qualquer pré-condição falhar, o processo interrompe sem produzir manifesto V2.

## Limites

O manifesto V2 registra completude do inventário declarado; não representa homologação científica, autorização de aquisição ou validação de um RUN CAPE real. Gate V2 permanece `BLOQUEADO`.
