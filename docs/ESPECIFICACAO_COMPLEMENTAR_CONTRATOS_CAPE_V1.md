# Especificação complementar dos contratos CAPE — V1

## Objetivo
Formalizar em JSON Schema os quatro documentos de evidência já previstos no fluxo PVCA-01.1:
1. disponibilidade do RUN;
2. identidade física da célula;
3. proveniência do RUN;
4. decisão científica explícita.

Esta especificação é complementar. **Não substitui** os validadores operacionais existentes, não altera seus contratos em execução e não promove o Gate.

## Segurança e limites
- Não há adaptador de aquisição, chamada a provedor ou execução de RUN.
- Não há dados reais nem valores científicos de exemplo.
- Os schemas descrevem estrutura; não atestam autenticidade da fonte nem validade científica.
- A validação operacional existente continua responsável por conferir hashes reais, caminhos sob `--root`, vínculos entre evidências e candidato e demais invariantes.
- `available=true` é uma declaração documental a ser sustentada por artefato verificável; isoladamente não comprova disponibilidade.
- A decisão `FAVORAVEL` é uma manifestação humana explícita. O código não a cria nem a interpreta como autorização automática.
- Mesmo com documentos estruturalmente válidos, aquisição e homologação permanecem desabilitadas até decisão formal do Gate.

## Uso
Os arquivos em `schemas/` podem ser utilizados por ferramentas compatíveis com JSON Schema Draft 2020-12. A implementação não adiciona dependências ao projeto.

## Compatibilidade
Os schemas usam `additionalProperties: true` para não rejeitar extensões documentais já existentes. Os nomes dos campos obrigatórios seguem a especificação técnica vigente do PVCA-01.1. Caso o validador operacional imponha invariantes adicionais, prevalece o validador operacional.

## Estado
`ESPECIFICACAO_COMPLEMENTAR`; não é evidência CAPE, não é candidato RUN e não altera qualquer artefato congelado.
