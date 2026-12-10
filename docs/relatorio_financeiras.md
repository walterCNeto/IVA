# Regime específico financeiro: simulação com dados públicos (anonimizada)

Simulação do regime específico de serviços financeiros (LC 214/2025, arts. 181 e seguintes; transição no art. 233) com a DRE pública do IF.data (BCB) de 10 conglomerados bancários, trimestres 202409 a 202606. Valores em R$ mil, três casas decimais. Gerado por `scripts/relatorio_fin.py` a partir de `saidas/fin_simulacao.csv` e `saidas/fin_ranking.csv`.

## Alíquota neutra por trimestre

| trimestre | alíquota neutra (%) |
|---|---:|
| 202409 | 6.596 |
| 202412 | 6.473 |
| 202503 | 6.522 |
| 202506 | 6.803 |
| 202509 | 6.767 |
| 202512 | 6.772 |
| 202603 | 6.632 |
| 202606 | 6.542 |

## Agregado do grupo (acumulado dos trimestres)

| cenário | base nova | carga atual | débito | variação | variação (% da carga) | custo do crédito (pb a.a.) |
|---|---:|---:|---:|---:|---:|---:|
| Neutralidade | 790392326.009 | 52398685.684 | 52398685.687 | -0.002 | 0.000 | 0.000 |
| Neutralidade +10% | 790392326.009 | 52398685.684 | 57638554.253 | 5239868.573 | 10.000 | 4.885 |
| Neutralidade −10% | 790392326.009 | 52398685.684 | 47158817.111 | -5239868.569 | -10.000 | -4.885 |

No cenário de neutralidade a variação agregada é zero por construção (o resíduo vem do arredondamento a três casas no CSV); a redistribuição entre os bancos é o que importa.

## Distribuição da variação de carga (% da carga atual, acumulado)

| cenário | mínimo | p25 | mediana | p75 | máximo |
|---|---:|---:|---:|---:|---:|
| Neutralidade | -8.790 | 0.917 | 6.872 | 13.473 | 21.844 |
| Neutralidade +10% | 0.331 | 11.009 | 17.559 | 24.821 | 34.028 |
| Neutralidade −10% | -17.911 | -9.175 | -3.815 | 2.126 | 9.659 |

## Variação de carga por banco

| banco | Neutralidade (%) | Neutralidade +10% (%) | Neutralidade −10% (%) | variação neutra (R$ mil) | % do resultado de intermediação | custo do crédito (pb a.a.) |
|---|---:|---:|---:|---:|---:|---:|
| Banco A | 2.704 | 12.975 | -7.566 | 198306.218 | 0.269 | 1.829 |
| Banco B | 1.255 | 11.381 | -8.870 | 168327.888 | 0.133 | 0.738 |
| Banco C | 0.805 | 10.885 | -9.276 | 66697.820 | 0.085 | 0.261 |
| Banco D | 13.902 | 25.292 | 2.511 | 571420.932 | 1.061 | 15.206 |
| Banco E | -8.790 | 0.331 | -17.911 | -730060.837 | -1.429 | -4.424 |
| Banco F | 21.844 | 34.028 | 9.659 | 87828.465 | 1.384 | 7.987 |
| Banco G | 12.188 | 23.407 | 0.970 | 21196.796 | 1.094 | 4.964 |
| Banco H | 18.180 | 29.997 | 6.362 | 160734.346 | 1.266 | 10.605 |
| Banco I | 11.039 | 22.143 | -0.065 | 123418.227 | 0.890 | 4.732 |
| Banco J | -7.974 | 1.229 | -17.176 | -667869.855 | -1.182 | -3.013 |

![Variação de carga por banco nos três cenários](img/carga_cenarios.png)

## Premissas e pendências

Este documento contém itens `a_confirmar` e `premissa assumida`; não serve como relatório externo antes da conferência com a LC 214/2025 consolidada.

**Premissa assumida**

- Carga atual: o IF.data publica só o total de Despesas Tributárias, sem abertura. A carga atual é PIS/Cofins de 4,65% sobre receitas menos despesas de intermediação (as mesmas linhas da base nova) mais ISS de 5% sobre tarifas e comissões.
- Neutralidade calibrada entre as 10 instituições da amostra, trimestre a trimestre, e não no sistema financeiro: a alíquota neutra é a soma da carga atual dividida pela soma da base nova dessas 10 instituições. Com outra amostra, a alíquota e as variações mudam.
- Os cenários +10% e −10% multiplicam a alíquota neutra por 1,10 e 0,90.
- Efeito no custo do crédito: variação de carga dividida pela carteira de crédito, em pontos-base anualizados; supõe repasse integral ao tomador e ignora as demais linhas de receita.
- Linhas de resultado líquido (derivativos, ajustes a valor justo, perda esperada, outros resultados de intermediação) entram pelo valor líquido publicado.
- DRE do IF.data acumulada no semestre; os trimestres de junho e dezembro saem por diferença.

**A confirmar**

- Deduções da base (parametros.yaml): despesas_captacao, perdas_credito, custos_tvm_derivativos, sinistros_resseguro.
- Alíquota de IBS+CBS do regime específico, anos 2027, 2028, 2029, 2030, 2031, 2032, 2033 (art. 233): ainda não publicada; o relatório usa só as alíquotas de cenário.
- Enquadramento de 45 contas do de-para IF.data → LC 214/2025 (artigo `a_confirmar`).
- Tratamento como receita pelo valor líquido, com base no art. 182 (decisão de modelagem, redação a conferir): Despesas de Operações de Arrendamento Mercantil (b3); Outros Resultados de Intermediação Financeira (j); Rendas de Aplicações Compulsórias (a6); Resultado de Operações de Câmbio (a5); Resultado de Operações de Câmbio (b4).
- Contas `a_classificar`, fora da base até revisão: Outras Despesas (u); Outras Despesas Operacionais (d8); Outras Receitas (t); Outras Receitas Operacionais (d7); Outros Resultados com Transações de Pagamento (l3); Resultado Não Operacional (f); Resultado com Perda Esperada de Outros Ativos Geradores de Renda (f6); Resultado com Perdas Esperadas de Outras Operações (q).
- Despesas de pessoal, administrativas e participação nos lucros não deduzem (vedadas).
