# Implementação MP-01.23 — Identidade Física e Autenticidade

## Escopo

A MP-01.23 avalia exclusivamente os artefatos efetivos do primeiro RUN CAPE real e da tentativa HTTP 400. Não executa nova aquisição, não altera contratos congelados e não altera o Gate.

## Frente B

O registro demonstra coordenadas solicitadas e retornadas, município, modelo, período e resposta. Não demonstra identificador físico da célula, grade, resolução espacial ou CRS.

Resultado: `NAO_COMPROVADO`.

## Frente C

Foram separadas:

- integridade documental: hash da resposta igual ao hash registrado;
- rastreabilidade: vínculo local entre resposta, parâmetros, fonte, execução e relatório;
- autenticidade externa: não comprovada, pois não existe evidência independente localizada de assinatura ou registro oficial.

Resultado geral: `INCONCLUSIVO`.

## Tentativa HTTP 400

A resposta do RUN `2026-12-01T01:00:00Z` foi preservada separadamente, com HTTP 400 e hash próprio. Não é aquisição bem-sucedida e não invalida a resposta HTTP 200 do RUN histórico registrado.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0123.py
py -3.14 -m unittest tests.test_pvca01_1_mp0123
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos

Gerados em `research_outputs/PVCA-01.1/MP-01.23/`:

- `relatorio_qualificacao_mp0123.json`
- `relatorio_qualificacao_mp0123.md`
- `relatorio_identidade_fisica_celula_mp0123.json`
- `relatorio_proveniencia_autenticidade_mp0123.json`
- `matriz_requisitos_b_c_mp0123.json`
- `registro_limitacoes_mp0123.json`
- `manifesto_sha256_mp0123.json`
- `MP-01.23_instalavel.zip`

## Resultados reais

- Requisito A: DEMONSTRADO.
- Requisito B: NAO_COMPROVADO.
- Requisito C: INCONCLUSIVO.
- Requisito D: dependente de decisão humana.
- Integridade da resposta HTTP 200: verificada.
- Rastreabilidade local: demonstrada.
- Autenticidade externa: não comprovada.
- Tentativa HTTP 400: preservada separadamente e com integridade verificada.
