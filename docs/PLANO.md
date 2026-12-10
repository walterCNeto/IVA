# Plano — rtc-lab

## Fase 0 — Base (feito neste esqueleto)
- Submódulos oficiais, cliente da API, consolidador de cenários, motor financeiro parametrizado, testes.

## Fase 1 — Não financeiras (motor oficial)
1. Subir a calculadora local (`scripts/bootstrap.sh`) e validar com `exemplo_oficial_4_itens.json`.
2. Montar 6 cenários setoriais em JSON (varejo alimentar, indústria, construção, saúde, educação, SaaS/serviços B2B), um para cada tratamento relevante (redução 60%, cesta básica, IS, NFS-e).
3. Comparativo de carga atual (PIS/Cofins, ICMS, ISS, IPI) × CBS/IBS por cenário, com a transição 2026–2033.
4. Mapa de lacunas, contando itens em `TRATAMENTO_NAO_IMPLEMENTADO` e `INCONSISTENCIA_ENTRADA` por cClassTrib.
5. Simples Nacional, rodando os mesmos cenários pelo repo `simples-nacional` e mostrando o efeito do crédito transferido ao adquirente.
6. Checklist de implantação em ERP (cadastro de cClassTrib/NBS, grupos XML, split payment).

## Fase 2 — Financeiras (motor próprio)
1. Conferir redação consolidada da LC 214 (arts. 181–233, com LC 227/2026) e preencher `parametros.yaml` (artigo de cada dedução).
2. Separar subsegmentos (banco múltiplo, IP/fintech, asset/gestora, seguradora, arrendadora), cada um com o seu de-para de linhas de receita e dedução.
3. Mapear o COSIF para as linhas do motor e usar dados públicos (IF.data/BCB) para construir DREs de exemplo.
4. Calcular a carga atual de PIS/Cofins (regime cumulativo do setor) e comparar com a nova base × alíquota de transição.
5. Tratar o crédito de aquisições via calculadora oficial e o documento informativo `cClassTrib 820007`.
6. Avaliar impacto no pricing (ligação com o app de RAROC) e no custo do crédito.

## Fase 3 — Análise da implantação
- Relatório comparativo entre os dois grupos, cobrindo cobertura da ferramenta oficial, lacunas, esforço de adaptação e riscos de conformidade.
- Monitor de releases dos repos oficiais (CHANGELOG/ROADMAP) que avise quando o regime específico financeiro entrar.

---

## Prompts para o Claude Code

### Fase 1.2–1.4 — **Sonnet** (multi-arquivo com teste, sem decisão de desenho)
```
No repo rtc-lab, a calculadora oficial roda em localhost:8080. Crie 6 cenários JSON em
cenarios/nao_financeiras/ (varejo_alimentar, industria, construcao, saude, educacao, saas_b2b)
no leiaute de docs/exemplos.md do submódulo vendor/calculadora-rtc-regime-regular, usando só
cClassTrib/NCM/NBS que existam em /dados-abertos. Estenda rtclab/naofin/cenarios.py para gerar
saidas/lacunas.csv agrupando estadoItem e código de erro por cClassTrib. Adicione testes com
respostas gravadas (sem depender da API). Números com 3 casas decimais. Um commit, depois encerre.
```

### Fase 2.2–2.3 — **Opus** (desenho do de-para COSIF → linhas exige julgamento)
```
No repo rtc-lab, crie rtclab/fin/cosif.py com um de-para das contas de resultado do COSIF
(grupos 7.1 e 8.1) para as linhas de receita/dedução de rtclab/fin/parametros.yaml, separado por
subsegmento (banco_multiplo, instituicao_pagamento, gestora, seguradora, arrendadora). Contas
sem mapeamento claro vão para "a_classificar" com justificativa. Não invente artigos da LC 214,
deixe a_confirmar. Testes para cada subsegmento. Um commit, depois encerre.
```
