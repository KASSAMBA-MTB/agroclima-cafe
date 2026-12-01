# Implementação MP-01.17 — Recuperação Documental

## Escopo

A MP-01.17 consome o inventário da MP-01.16 e localiza documentos já existentes associados à proveniência P9/P10/P11 e à cadeia governança RUN CAPE V1/V2. A matriz MP-01.15 e o inventário MP-01.16 não são alterados.

## Conjuntos documentais

1. `CONJUNTO_P9_P10_P11_LOCAL`: RAW, staging, resultados, relatório primário, manifesto de vinculação e manifestos de integração P9/P10/P11.
2. `CONJUNTO_RUN_CAPE_V1_V2`: planejamento, candidato, decisões Gate V1/V2, reconciliação V2, manifesto V2 e relatório independente V2.

## Recuperação

O script calcula SHA256 de cada documento localizado e procura hashes anteriormente declarados em arquivos locais JSON/SHA256 relacionados. A recuperação distingue correspondência documental verificável de autenticação científica completa.

Estados utilizados:

- `RECUPERADA_E_VERIFICADA`
- `RECUPERADA_COM_RESTRICOES`
- `LOCALIZADA_SEM_CORRESPONDENCIA`
- `NAO_LOCALIZADA`
- `INTEGRIDADE_NAO_COMPROVADA`

## Contratos

- A — Disponibilidade real continua não comprovada; foram recuperadas referências históricas, não uma resposta RUN atual.
- B — Coordenadas solicitadas e retornadas podem ser verificadas historicamente, mas identidade física da célula continua não comprovada.
- C — A cadeia local P9/P10/P11 recebeu verificação documental de hashes; autenticação completa do RUN permanece aberta.
- D — Não foi localizada decisão científica explícita favorável ou desfavorável vinculada às evidências.

## Pendências não documentais

Permanece necessária nova aquisição para disponibilidade RUN real, observação factual independente para evidências não-modeladas e decisão científica humana formal.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_recuperar_evidencias_mp0117.py
py -3.14 tools/pvca01_1_executar_mp0117.py
py -3.14 -m unittest tests.test_pvca01_1_mp0117
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos gerados

Em `research_outputs/PVCA-01.1/MP-01.17/`:

- `relatorio_recuperacao_documental_mp0117.json`
- `relatorio_recuperacao_documental_mp0117.md`
- `inventario_evidencias_candidatas_mp0117.json`
- `manifesto_sha256_mp0117.json`
- `MP-01.17_instalavel.zip`

## Preservação

A matriz MP-01.15, o inventário MP-01.16, os congelados V1/V2 e os componentes protegidos não são modificados. Não há aquisição, homologação ou autorização científica.

## Resultados reais

- Conjuntos documentais procurados: 2.
- Documentos localizados: 21.
- Documentos recuperados: 21.
- Documentos com integridade verificada: 13.
- Documentos não localizados: 0.
- Candidatos complementados: 2020.
- Contratos reavaliados: 4.
- Testes específicos MP-01.17: 7 aprovados.
- Regressão PVCA-01.1: 70 aprovados.
