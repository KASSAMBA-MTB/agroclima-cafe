# Implementação MP-01.18 — Demonstração do RUN CAPE

## Escopo

A MP-01.18 consome os artefatos reais da MP-01.17 e prepara um dossiê documental para demonstração futura de um RUN CAPE e avaliação científica humana. Não executa aquisição e não aprova homologação.

## Componentes

- `tools/pvca01_1_preparar_dossie_mp0118.py`: consolida proveniência, especificações RUN/célula e minuta científica.
- `tools/pvca01_1_executar_mp0118.py`: gera relatórios, manifesto SHA256 e ZIP.
- `tests/test_pvca01_1_mp0118.py`: testes específicos.

## Entradas

- Matriz MP-01.15.
- Inventário MP-01.16.
- Relatório MP-01.17.
- Inventário atualizado MP-01.17.

## Classificação dos 21 documentos

Cada documento recebe identificador próprio, caminho, hash atual, hash de referência, origem, data ou versão disponível, evidência relacionada, contratos relacionados e limitações.

A classificação separa:

- integridade verificada;
- correspondência parcial;
- sem vínculo comprovado.

## Especificações

A especificação RUN distingue dados documentáveis antes da execução de dados que só podem existir após uma execução real.

A especificação de célula exige município, coordenadas solicitadas e retornadas, grade, resolução, CRS, identificador físico, versão do modelo e método. Coordenadas históricas não são tratadas como identidade física.

A minuta científica permanece não aprovada e não contém autores, assinaturas ou decisões inventados.

## Execução

PowerShell:

```powershell
py -3.14 tools/pvca01_1_preparar_dossie_mp0118.py
py -3.14 tools/pvca01_1_executar_mp0118.py
py -3.14 -m unittest tests.test_pvca01_1_mp0118
py -3.14 -m unittest discover -s tests -p "test_pvca01_1*.py"
```

## Artefatos

Em `research_outputs/PVCA-01.1/MP-01.18/`:

- `dossie_consolidado_run_cape_mp0118.json`
- `inventario_proveniencia_mp0118.json`
- `especificacao_demonstracao_run_cape_mp0118.json`
- `especificacao_identidade_fisica_celula_mp0118.json`
- `minuta_decisao_cientifica_humana_mp0118.json`
- `relatorio_dossie_run_cape_mp0118.json`
- `relatorio_dossie_run_cape_mp0118.md`
- `manifesto_sha256_mp0118.json`
- `MP-01.18_instalavel.zip`

## Resultados reais

- 21 documentos classificados individualmente.
- 13 documentos com integridade verificada.
- 8 documentos não verificados.
- 8 documentos classificados com correspondência parcial.
- Nenhum documento foi identificado como sem vínculo; isso não altera o fato de oito não possuírem integridade plenamente comprovada.
- 4 contratos reavaliados.
- Gate preservado como BLOQUEADO.
- Aquisição desabilitada.
- Nenhuma decisão científica automática foi emitida.
- Testes específicos MP-01.18: 8 aprovados.
- Regressão PVCA-01.1: 78 aprovados.
