# Implementação MP-01.19 — Protocolo Operacional RUN CAPE

## Escopo

A MP-01.19 transforma as especificações MP-01.18 em estruturas reutilizáveis de preparação e validação futura. Não executa aquisição, não consulta serviços externos e não concede decisão científica.

## Componentes

- `tools/pvca01_1_protocolo_run_cape_mp0119.py`: protocolo, completude, identidade física, proveniência, critérios e registro futuro.
- `tools/pvca01_1_executar_mp0119.py`: geração dos artefatos, relatório, manifesto e ZIP.
- `tests/test_pvca01_1_mp0119.py`: testes específicos.

## Requisitos

O protocolo representa 20 requisitos RUN e 10 requisitos de identidade física. Os campos efetivos permanecem nulos até uma execução real comprovada.

Estados:

- `PREPARADO`
- `INCOMPLETO`
- `AGUARDANDO_EXECUCAO`
- `EXECUCAO_REGISTRADA`
- `VALIDACAO_PENDENTE`

Estado preparado não significa RUN executado.

## Critérios técnicos

Os quatro contratos possuem critérios verificáveis separados em critérios técnicos e limites científicos. Nenhum limiar meteorológico ou decisão científica automática foi inventado.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0119.py
py -3.14 -m unittest tests.test_pvca01_1_mp0119
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos

Gerados em `research_outputs/PVCA-01.1/MP-01.19/`:

- `protocolo_operacional_run_cape_mp0119.json`
- `validador_completude_run_cape_mp0119.json`
- `validador_identidade_fisica_celula_mp0119.json`
- `registro_proveniencia_execucao_cape_mp0119.json`
- `criterios_aceitacao_tecnica_cape_mp0119.json`
- `registro_execucao_futura_run_cape_mp0119.json`
- `relatorio_operacional_run_cape_mp0119.json`
- `relatorio_operacional_run_cape_mp0119.md`
- `manifesto_sha256_mp0119.json`
- `MP-01.19_instalavel.zip`

## Resultados reais

- Requisitos RUN implementados: 20.
- Requisitos de identidade física implementados: 10.
- Contratos com critérios verificáveis: 4.
- Estado inicial do protocolo: INCOMPLETO / AGUARDANDO_EXECUCAO.
- Requisitos presentes no protocolo inicial: 4.
- Identidade física comprovada: não.
- Aquisição executada: não.
- Aprovação científica automática: não.
- Testes específicos MP-01.19: 10 aprovados.
- Regressão PVCA-01.1: 88 aprovados.
