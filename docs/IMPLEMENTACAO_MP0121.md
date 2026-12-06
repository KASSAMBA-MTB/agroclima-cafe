# Implementação MP-01.21 — Fechamento das Pendências Operacionais

## Escopo

A MP-01.21 trabalha sobre os artefatos MP-01.19 e MP-01.20. Não modifica os artefatos anteriores nem executa aquisição.

## Campo limitations

Foi implementada uma estrutura de limitações no gerador e no registro compatibilizado MP-01.21:

- `absence_declared`: declaração explícita sobre limitações identificadas.
- `unknown_limitations_acknowledged`: reconhece limitações ainda desconhecidas.
- `items`: lista de objetos com `category`, `description` e `justification`.

Categorias permitidas: `TECNICA`, `DOCUMENTAL` e `CIENTIFICA`.

## Campos parciais

Os 16 campos parciais foram inventariados individualmente com finalidade, implementação existente, informação disponível, informação ausente, dependência, momento de preenchimento e teste correspondente.

## Prontidão independente

O relatório produz:

- prontidão técnica da estrutura;
- disponibilidade de evidências operacionais;
- situação da fonte;
- situação científica.

Prontidão técnica não comprova disponibilidade da fonte, execução real ou autorização científica.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0121.py
py -3.14 -m unittest tests.test_pvca01_1_mp0121
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos

Gerados em `research_outputs/PVCA-01.1/MP-01.21/`:

- `relatorio_fechamento_operacional_mp0121.json`
- `relatorio_fechamento_operacional_mp0121.md`
- `registro_execucao_futura_compatibilizado_mp0121.json`
- `manifesto_sha256_mp0121.json`
- `MP-01.21_instalavel.zip`

## Resultados reais

- 16 campos parciais inventariados.
- Campo `limitations`: IMPLEMENTADO.
- Limitações técnicas, documentais e científicas: 3 itens.
- Contratos de registro compatibilizados sem incompatibilidades.
- Prontidão técnica da estrutura: IMPLEMENTADO.
- Evidências operacionais: dependentes de execução real.
- Evidências científicas: dependentes de avaliação humana.
- Fonte meteorológica: não comprovada.
- Testes específicos MP-01.21: 9 aprovados.
- Regressão PVCA-01.1: 104 aprovados.
