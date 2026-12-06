# Implementação MP-01.20 — Qualificação do Ambiente RUN CAPE

## Escopo

A MP-01.20 realiza diagnóstico local read-only dos componentes produzidos pela MP-01.19. Não consulta o Open-Meteo, não executa aquisição e não altera o estado de governança.

## Componentes

- `tools/pvca01_1_qualificar_ambiente_mp0120.py`: classificação, dependências, capacidade de captura e hashes.
- `tools/pvca01_1_executar_mp0120.py`: registro de pré-execução, relatório Markdown/JSON, manifesto e ZIP.
- `tests/test_pvca01_1_mp0120.py`: testes específicos.

## Estados

Os requisitos são classificados como `CONFIGURADO`, `PARCIALMENTE_CONFIGURADO`, `AUSENTE` ou `NAO_VERIFICAVEL`. A pré-execução usa `PRE_EXECUCAO_APTA`, `PRE_EXECUCAO_COM_PENDENCIAS` ou `PRE_EXECUCAO_INAPTA`.

Esses estados descrevem preparação técnica local. Não comprovam disponibilidade externa, autorização ou homologação científica.

## Segurança

O diagnóstico lê apenas nomes de chaves de arquivos de ambiente. Nenhum valor de `.env`, token, senha ou credencial é emitido nos artefatos.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_executar_mp0120.py
py -3.14 -m unittest tests.test_pvca01_1_mp0120
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos

Gerados em `research_outputs/PVCA-01.1/MP-01.20/`:

- `relatorio_qualificacao_ambiente_mp0120.json`
- `registro_pre_execucao_run_cape_mp0120.json`
- `relatorio_qualificacao_ambiente_mp0120.md`
- `manifesto_sha256_mp0120.json`
- `MP-01.20_instalavel.zip`

## Resultados reais

- Estado da pré-execução: `PRE_EXECUCAO_COM_PENDENCIAS`.
- Campos de captura implementados: 19.
- Campos parcialmente configurados: 16.
- Campos ausentes: 1 (`limitations` no protocolo MP-01.19).
- Quatro dependências verificadas: Django, psycopg, requests e python-dotenv.
- Nenhuma chamada externa ou aquisição foi executada.
- Nenhum valor de credencial foi incluído nos relatórios.
- Testes específicos MP-01.20: 7 aprovados.
- Regressão PVCA-01.1: 95 aprovados.
