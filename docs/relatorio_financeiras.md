# Regime específico financeiro: simulação com dados públicos (agregada)

Simulação do regime específico de serviços financeiros (LC 214/2025, arts. 181 e seguintes; transição no art. 233) com a DRE pública do IF.data (BCB) de 10 conglomerados bancários, trimestres 202409 a 202606. Valores em R$ mil, três casas decimais. Gerado por `scripts/relatorio_fin.py` a partir de `saidas/fin_simulacao.csv` e `saidas/fin_ranking.csv`.

## Alíquota neutra por trimestre

| trimestre | alíquota neutra (%) |
|---|---:|
| 202409 | 6.244 |
| 202412 | 6.122 |
| 202503 | 6.283 |
| 202506 | 6.421 |
| 202509 | 6.375 |
| 202512 | 6.371 |
| 202603 | 6.338 |
| 202606 | 6.224 |

## Agregado do grupo (acumulado dos trimestres)

| cenário | base nova | carga atual | débito | variação | variação (% da carga) | custo do crédito (pb a.a.) |
|---|---:|---:|---:|---:|---:|---:|
| Neutralidade | 954871473.625 | 60046966.051 | 60046966.052 | -0.004 | 0.000 | 0.000 |
| Neutralidade +10% | 954871473.625 | 60046966.051 | 66051662.655 | 6004696.606 | 10.000 | 5.597 |
| Neutralidade −10% | 954871473.625 | 60046966.051 | 54042269.445 | -6004696.604 | -10.000 | -5.597 |

No cenário de neutralidade a variação agregada é zero por construção (o resíduo vem do arredondamento a três casas no CSV); a redistribuição entre os bancos é o que importa.

## Distribuição da variação de carga (% da carga atual, acumulado)

| cenário | mínimo | p25 | mediana | p75 | máximo |
|---|---:|---:|---:|---:|---:|
| Neutralidade | -6.181 | 0.639 | 5.018 | 10.310 | 16.863 |
| Neutralidade +10% | 3.201 | 10.704 | 15.520 | 21.341 | 28.549 |
| Neutralidade −10% | -15.563 | -9.425 | -5.484 | -0.721 | 5.176 |

![Distribuição da variação de carga nos três cenários](img/carga_cenarios.png)

## Premissas e pendências

A alíquota do regime específico ainda não foi publicada e a carga atual é estimada por premissa; os números são cenários, não projeção.

**Base legal usada (confirmada)**

- Base de cálculo: LC 214/2025, art. 185; reversões e recuperações: art. 186; vedação de outras despesas: art. 187; câmbio e demais resultados de intermediação pelo valor líquido: arts. 182 e 192; derivativos e variação cambial na base: Decreto 12.955/2026, art. 286, §§ 5º e 7º.
- Deduções: despesas_captacao: art. 192, I; despesas_cambio: art. 192, II; custos_tvm_derivativos: art. 192, III; perdas_credito: art. 192 (Decreto 12.955/2026, art. 286, V).
- Rateio da despesa de captação (art. 202): deduz-se a parcela proporcional às receitas das atividades com dedução de captação prevista (crédito, câmbio, TVM e derivativos, arrendamento, demais resultados de intermediação); tarifas e comissões ficam fora do numerador.

**Premissa assumida**

- Carga atual: o IF.data publica só o total de Despesas Tributárias, sem abertura. A carga atual é PIS/Cofins de 4,65% sobre receitas menos despesas de intermediação mais ISS de 5% sobre tarifas e comissões.
- Neutralidade calibrada entre as 10 instituições da amostra, trimestre a trimestre, e não no sistema financeiro: a alíquota neutra é a soma da carga atual dividida pela soma da base nova dessas 10 instituições. Com outra amostra, a alíquota e as variações mudam.
- Os cenários +10% e −10% multiplicam a alíquota neutra por 1,10 e 0,90.
- "Outras Receitas" operacionais ficam fora da base: não são serviço financeiro.
- O rateio do art. 202 usa as receitas positivas de cada natureza no trimestre (linhas pelo valor líquido negativas não entram na proporção).
- Efeito no custo do crédito: variação de carga dividida pela carteira de crédito, em pontos-base anualizados; supõe repasse integral ao tomador.
- DRE do IF.data acumulada no semestre; os trimestres de junho e dezembro saem por diferença.

**A confirmar**

- Alíquota de IBS+CBS do regime específico, anos 2027, 2028, 2029, 2030, 2031, 2032, 2033 (art. 233).
- Deduções sem base legal conferida, não usadas nesta simulação: sinistros_resseguro.
- Contas `a_classificar`, fora da base até revisão: Outros Resultados com Transações de Pagamento (l3); Resultado Não Operacional (f); Resultado com Perda Esperada de Outros Ativos Geradores de Renda (f6); Resultado com Perdas Esperadas de Outras Operações (q).
- 11 contas do IF.data cujo tratamento diverge do código da DeRE (Anexo I, Tabela 11): a principal é a perda esperada/provisão, deduzida aqui e não dedutível na DeRE (código 411210002, art. 186), que só admite a perda efetiva (art. 192, V). Lista em `saidas/divergencias_dere.csv`.
