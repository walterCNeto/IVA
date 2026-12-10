# Regime específico financeiro: simulação com dados públicos (agregada)

Simulação do regime específico de serviços financeiros (LC 214/2025, arts. 181 e seguintes; transição no art. 233) com a DRE pública do IF.data (BCB) de 10 conglomerados bancários, trimestres 202409 a 202606. Valores em R$ mil, três casas decimais. As seções principais usam o tratamento padrão das perdas de crédito (PDD como proxy); a última seção de resultados compara com o tratamento sem dedução. Gerado por `scripts/relatorio_fin.py` a partir de `saidas/fin_simulacao.csv` e `saidas/fin_ranking.csv`.

## Alíquota neutra por trimestre

| trimestre | alíquota neutra (%) |
|---|---:|
| 202409 | 6.410 |
| 202412 | 6.268 |
| 202503 | 6.362 |
| 202506 | 6.498 |
| 202509 | 6.442 |
| 202512 | 6.454 |
| 202603 | 6.430 |
| 202606 | 6.305 |

## Agregado do grupo (acumulado dos trimestres)

| cenário | base nova | carga atual | débito | variação | variação (% da carga) | custo do crédito (pb a.a.) |
|---|---:|---:|---:|---:|---:|---:|
| Neutralidade | 957957826.766 | 61236522.643 | 61236522.641 | 0.000 | 0.000 | 0.000 |
| Neutralidade +10% | 957957826.766 | 61236522.643 | 67360174.907 | 6123652.268 | 10.000 | 5.708 |
| Neutralidade −10% | 957957826.766 | 61236522.643 | 55112870.382 | -6123652.267 | -10.000 | -5.708 |

No cenário de neutralidade a variação agregada é zero por construção (o resíduo vem do arredondamento a três casas no CSV); a redistribuição entre os bancos é o que importa.

## Distribuição da variação de carga (% da carga atual, acumulado)

| cenário | mínimo | p25 | mediana | p75 | máximo |
|---|---:|---:|---:|---:|---:|
| Neutralidade | -5.539 | -0.615 | 3.764 | 11.204 | 18.685 |
| Neutralidade +10% | 3.907 | 9.325 | 14.140 | 22.324 | 30.553 |
| Neutralidade −10% | -14.985 | -10.553 | -6.613 | 0.083 | 6.816 |

![Distribuição da variação de carga nos três cenários](img/carga_cenarios.png)

## Alíquota legal (art. 233, redação da LC 227/2026) com o crédito das aquisições

Débito com a soma legal sobre a base nova; na parcela de tarifas e comissões (sujeita ao ISS) a soma cai 2,000 p.p. em 2027 (§ 10), e em 2033 não há redução. Em 2027 o ISS continua devido e entra na variação; em 2033 está extinto. Do débito abate-se o crédito de IBS/CBS sobre as aquisições (LC 214/2025, art. 47): despesas administrativas creditáveis do balancete Cosif (grupo 8.1.7) à alíquota efetiva do regime geral obtida na calculadora da Receita, com 100% dos fornecedores no regime regular. Alíquota do crédito: 11,400% em 2027 (CBS de referência de 11,300%, estimativa do TCU, a substituir pela resolução do Senado, mais IBS de 0,100%); em 2033, 26,500% (teto da LC 214) ou 27,910% (estimativa do CGIBS). O resultado principal é a variação com crédito; a variação sem o crédito é o limite superior sem o crédito das aquisições, não uma previsão. Base sem o § 9º. Valores acumulados dos trimestres.

| tratamento | cenário | débito IBS+CBS | ISS remanescente | crédito das aquisições | carga atual | variação com crédito | com crédito (% da carga) | crédito com 70% regular (% da carga) | limite superior sem crédito (% da carga) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PDD como proxy (padrão) | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 97260447.385 | 16691483.697 | 17161007.520 | 61236522.643 | 35554400.922 | 58.061 | 66.468 | 86.085 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 26,500%, teto) | 119744728.349 | 0.000 | 39891815.728 | 61236522.643 | 18616389.970 | 30.401 | 49.944 | 95.545 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 119744728.349 | 0.000 | 42014361.399 | 61236522.643 | 16493844.305 | 26.935 | 47.518 | 95.545 |
| sem dedução de perdas | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 137169421.423 | 16691483.697 | 17161007.520 | 61236522.643 | 75463374.958 | 123.233 | 131.640 | 151.257 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 26,500%, teto) | 165724121.999 | 0.000 | 39891815.728 | 61236522.643 | 64595783.626 | 105.486 | 125.029 | 170.630 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 165724121.999 | 0.000 | 42014361.399 | 61236522.643 | 62473237.960 | 102.020 | 122.603 | 170.630 |

### Distribuição da variação de carga com crédito (% da carga atual, acumulado)

| tratamento | cenário | mínimo | p25 | mediana | p75 | máximo |
|---|---|---:|---:|---:|---:|---:|
| PDD como proxy (padrão) | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 46.379 | 58.239 | 63.142 | 66.723 | 71.485 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 26,500%, teto) | 8.661 | 26.359 | 36.657 | 42.193 | 49.447 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 4.616 | 21.237 | 33.501 | 37.824 | 46.031 |
| sem dedução de perdas | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 88.830 | 95.875 | 113.404 | 134.614 | 197.392 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 26,500%, teto) | 65.118 | 77.439 | 94.586 | 107.486 | 196.465 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 60.945 | 74.061 | 91.063 | 102.170 | 193.831 |

### Alíquota neutra com o crédito (acumulado)

Com crédito, a alíquota que repõe a carga atual sobe para (carga atual + crédito) / base nova: o crédito é arrecadação perdida pelo fisco que o débito precisa cobrir.

| tratamento | cenário | alíquota neutra sem crédito (%) | alíquota neutra com crédito (%) |
|---|---|---:|---:|
| PDD como proxy (padrão) | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 6.392 | 8.184 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 26,500%, teto) | 6.392 | 10.557 |
| PDD como proxy (padrão) | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 6.392 | 10.778 |
| sem dedução de perdas | Legal 2027 (10,850%; § 10: −2,000 p.p. nas tarifas; crédito a 11,400%) | 4.619 | 5.913 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 26,500%, teto) | 4.619 | 7.628 |
| sem dedução de perdas | Legal 2033 (12,500%; crédito a 27,910%, CGIBS) | 4.619 | 7.788 |

Abertura por subconta em `dados_publicados/aquisicoes_subcontas.csv`; a distância entre a alíquota legal e a neutra, com o crédito como hipótese (d), em `docs/reconciliacao_aliquota.md`.

## Sensibilidade: tratamento das perdas de crédito

A DeRE não admite a dedução de provisão (código 411210002, art. 186), só da perda efetiva (art. 192, V), que o IF.data não publica. `PDD como proxy` deduz a despesa líquida de PDD no lugar de baixas menos recuperações (premissa assumida); `sem dedução de perdas` não deduz perda de crédito e dá o teto da base. A alíquota neutra é recalculada em cada tratamento; a carga atual é a mesma nos dois.

### Alíquota neutra por trimestre

| trimestre | PDD como proxy (padrão) (%) | sem dedução de perdas (%) | diferença (p.p.) |
|---|---:|---:|---:|
| 202409 | 6.410 | 5.062 | -1.348 |
| 202412 | 6.268 | 4.815 | -1.453 |
| 202503 | 6.362 | 4.708 | -1.654 |
| 202506 | 6.498 | 4.499 | -1.999 |
| 202509 | 6.442 | 4.432 | -2.010 |
| 202512 | 6.454 | 4.685 | -1.769 |
| 202603 | 6.430 | 4.420 | -2.010 |
| 202606 | 6.305 | 4.404 | -1.901 |

### Distribuição da variação de carga (% da carga atual, acumulado)

| tratamento | cenário | mínimo | p25 | mediana | p75 | máximo |
|---|---|---:|---:|---:|---:|---:|
| PDD como proxy (padrão) | Neutralidade | -5.539 | -0.615 | 3.764 | 11.204 | 18.685 |
| PDD como proxy (padrão) | Neutralidade +10% | 3.907 | 9.325 | 14.140 | 22.324 | 30.553 |
| PDD como proxy (padrão) | Neutralidade −10% | -14.985 | -10.553 | -6.613 | 0.083 | 6.816 |
| sem dedução de perdas | Neutralidade | -12.197 | -10.314 | -3.784 | 11.045 | 28.202 |
| sem dedução de perdas | Neutralidade +10% | -3.417 | -1.346 | 5.838 | 22.149 | 41.023 |
| sem dedução de perdas | Neutralidade −10% | -20.978 | -19.283 | -13.405 | -0.059 | 15.382 |

## Efeito de prazo

Pela DeRE, a provisão para perdas constituída pelo modelo de perda esperada da Resolução CMN 4.966 não deduz da base (código 411210002, art. 186); só a perda efetiva deduz (art. 192, V). A instituição que provisiona antes de baixar paga o tributo sobre a parcela provisionada no trimestre em que constitui a provisão e só o recupera quando a perda se realiza na baixa. Quanto maior e mais crescente a perda esperada, maior o tributo antecipado, com custo de caixa e de funding até a recuperação. A estimativa abaixo é ordem de grandeza: descasamento = (PDD líquida − proxy de baixa) × alíquota neutra, com proxy de baixa = PDD líquida − aumento do estoque de perda esperada (relatório 2 do IF.data). Não separa recuperações, cessões nem baixas contra provisão já existente. Trimestres sem base comparável (primeiro da série ou troca de leiaute em 202503, quando o ajuste de adoção da 4.966 foi ao patrimônio líquido) ficam sem estimativa.

### Grupo, por trimestre (R$ mil, ordem de grandeza)

| trimestre | PDD líquida | aumento do estoque | proxy de baixa | descasamento | descasamento (% da carga atual) |
|---|---:|---:|---:|---:|---:|
| 202409 | 31505533.794 | 130910.105 | 31374623.689 | 8390.773 | 0.111 |
| 202412 | 39735158.128 | 128336.162 | 39606821.968 | 8044.745 | 0.097 |
| 202503 | 47604916.132 | - | - | - | - |
| 202506 | 48640008.953 | 8970174.941 | 39669834.014 | 582860.210 | 8.163 |
| 202509 | 53641053.104 | 13961935.758 | 39679117.347 | 899395.251 | 12.007 |
| 202512 | 44926795.399 | 5766310.508 | 39160484.894 | 372160.930 | 4.827 |
| 202603 | 53949855.997 | 9604572.813 | 44345283.185 | 617548.083 | 8.094 |
| 202606 | 56581705.565 | 10937127.628 | 45644577.937 | 689559.838 | 8.420 |
| total (7 trimestres) | 328980110.940 | 49499367.915 | 279480743.034 | 3177959.830 | 5.885 |

## Premissas e pendências

A soma IBS+CBS do regime específico está fixada no art. 233 da LC 214/2025, na redação da LC 227/2026: 10,850% em 2027 e 2028, 11,000% em 2029, 11,150% em 2030, 11,300% em 2031, 11,500% em 2032 e 12,500% em 2033 (e, pelo art. 189, II, de 2034 em diante), com redução de 2,000, 1,800, 1,600, 1,400 e 1,200 p.p. de 2027 a 2032 para os serviços sujeitos ao ISS (§ 10) e base sem o próprio IBS/CBS e sem o ISS (§ 9º). A carga atual é estimada por premissa; os números são cenários, não projeção.

**Base legal usada (confirmada)**

- Base de cálculo: LC 214/2025, art. 185; reversões e recuperações: art. 186; vedação de outras despesas: art. 187; câmbio e demais resultados de intermediação pelo valor líquido: arts. 182 e 192; derivativos e variação cambial na base: Decreto 12.955/2026, art. 286, §§ 5º e 7º; perdas no recebimento de créditos: art. 192, V, e Decreto 12.955/2026, art. 286, V.
- Deduções: despesas_captacao: art. 192, I; despesas_cambio: art. 192, II; custos_tvm_derivativos: art. 192, III; perda_esperada_tvm: art. 192, III; despesas_arrendamento: art. 201, II, b; perdas_credito: art. 192 (Decreto 12.955/2026, art. 286, V).
- Rateio da despesa de captação (art. 202): deduz-se a parcela proporcional às receitas das atividades com dedução de captação prevista (crédito, câmbio, TVM e derivativos, arrendamento, demais resultados de intermediação); tarifas e comissões ficam fora do numerador.

**Premissa assumida**

- Carga atual: o IF.data publica só o total de Despesas Tributárias, sem abertura. A carga atual é PIS/Cofins de 4,65% sobre receitas menos despesas de intermediação mais ISS de 5% sobre tarifas e comissões.
- Neutralidade calibrada entre as 10 instituições da amostra, trimestre a trimestre, e não no sistema financeiro: a alíquota neutra é a soma da carga atual dividida pela soma da base nova dessas 10 instituições. Com outra amostra, a alíquota e as variações mudam.
- Os cenários +10% e −10% multiplicam a alíquota neutra por 1,10 e 0,90.
- Cenários legais (art. 233): a redução do § 10 vale para toda a linha de tarifas e comissões (parcela sujeita ao ISS); o ISS ainda devido no ano (todo em 2027, nada em 2033) soma-se ao débito novo; a base não aplica o § 9º (opção do motor, efeito em `docs/reconciliacao_aliquota.md`).
- Crédito sobre aquisições: despesas administrativas Cosif 8.1.7 (documento 4060, conglomerado prudencial) por subconta, mapeadas para NBS/NCM e cClassTrib em `rtclab/fin/aquisicoes_depara.yaml`, com grau de confiança; pessoal, tributos, seguros, serviços do sistema financeiro, viagens ao exterior, multas, doações e outras despesas administrativas ficam fora, e depreciação e amortização (8.1.8) também. O valor da aquisição sem tributo é a despesa contabilizada hoje; 100% dos fornecedores no regime regular (sensibilidade de 70%). Até 4T24 o Cosif público traz só o total 8.1.7, aberto pela composição média da própria instituição em 2025-2026. Alíquotas do crédito: 11,400% em 2027 (CBS de referência do TCU, a substituir pela resolução do Senado, mais IBS de 0,100%); 26,500% e 27,910% em 2033.
- "Outras Receitas" operacionais ficam fora da base: não são serviço financeiro.
- O rateio do art. 202 usa as receitas positivas de cada natureza no trimestre (linhas pelo valor líquido negativas não entram na proporção).
- Perdas de crédito e de TVM (tratamento padrão `proxy_pdd`): a despesa líquida de PDD e a perda esperada de TVM do IF.data substituem a perda efetiva, que não é publicada; arts. 186 e 192, III e V. O tratamento `sem_deducao` (teto da base, sem as duas) vai na seção de sensibilidade.
- Outros Resultados de Intermediação (2025+) incluem as rendas de aplicações voluntárias no Banco Central (~1,3% da base nova); se não forem tributáveis, a base 2025+ fica levemente superestimada. A remuneração de compulsórios fica fora da base nos dois leiautes.
- Outras Rendas de Prestação de Serviços entram inteiras como tarifa do regime específico; parte pode ser serviço não financeiro do regime geral (art. 183), não separável com dado público.
- Despesas Tributárias ficam fora da base: a dedução do art. 12, §2º, só vale na transição (2027-2032, coexistência com ISS), e a simulação compara o regime pleno com o atual (divergência com a DeRE marcada como justificada).
- Efeito no custo do crédito: variação de carga dividida pela carteira de crédito, em pontos-base anualizados; supõe repasse integral ao tomador.
- DRE do IF.data acumulada no semestre; os trimestres de junho e dezembro saem por diferença.

**A confirmar**

- Deduções sem base legal conferida, não usadas nesta simulação: sinistros_resseguro.
- Contas `a_classificar`, fora da base até revisão: Resultado com Perda Esperada de Outros Ativos Geradores de Renda (f6); Resultado com Perdas Esperadas de Outras Operações (q).
- 7 contas do IF.data com tratamento divergente do código da DeRE (Anexo I, Tabela 11) ainda em aberto, e 2 justificadas; a principal em aberto é a perda esperada/provisão, tratada pela premissa `proxy_pdd` e pela sensibilidade `sem_deducao`. Lista em `saidas/divergencias_dere.csv`; mapeamentos de baixa confiança em `saidas/depara_baixa_confianca.csv`.
