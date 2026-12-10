# Reconciliação: alíquota neutra estimada × alíquota legal do art. 233

A simulação estima uma alíquota neutra de IBS+CBS entre 6,268% e 6,498% por trimestre (6,392% no período de 3T24 a 2T26),
no tratamento padrão das perdas (PDD como proxy). A LC 227/2026 fixou a soma legal em 10,850% para 2027. Este documento
testa três hipóteses para a diferença, mede cada uma em pontos percentuais (p.p.) da alíquota neutra e mostra o que fica
sem explicação. Nenhum parâmetro foi ajustado para fechar a conta.

Números de `dados_publicados/reconciliacao_aliquota.csv`, gerados por `rtclab/fin/reconciliacao.py` (chamado por
`python -m rtclab.fin.simulacao`) e publicados por `scripts/publicar_dados.py`. Grupo de 10 conglomerados, 8 trimestres,
valores em R$ mil, três casas decimais.

## 1. O que a lei fixou

Texto vigente da LC 214/2025, conferido no compilado do Planalto:

- **Art. 233, caput e incisos I a VI** (redação e inclusão pela LC 227/2026). De 2027 a 2033, a soma das alíquotas de
  IBS e CBS sobre os serviços financeiros do art. 189 é de 10,850% em 2027 e 2028, 11,000% em 2029, 11,150% em
  2030, 11,300% em 2031, 11,500% em 2032 e 12,500% em 2033.
- **§ 3º.** A cada ano se mantém a proporção entre CBS e IBS do art. 189, § 2º, e as alíquotas são fixadas para somar
  o percentual do inciso.
- **§ 9º.** As alíquotas incidem sobre o valor dos serviços financeiros, excluídos (I) o próprio IBS e a CBS e (II) o
  ISS (art. 156, III, da Constituição).
- **§ 10.** Para os serviços sujeitos ao ISS, a soma cai 2,000 p.p. em 2027 e 2028, 1,800 p.p. em 2029, 1,600 p.p. em
  2030, 1,400 p.p. em 2031 e 1,200 p.p. em 2032. Não há redução em 2033, quando o ISS já está extinto.
- **Art. 189.** As alíquotas são as do art. 233 de 2027 a 2033 (I) e as de 2033 de 2034 em diante (II). São uniformes em
  todo o país (§ 1º) e mantêm a proporção entre as alíquotas de referência de CBS e IBS (§ 2º).
- §§ 1º, 2º, 4º, 5º, 7º e 8º do art. 233 estão revogados. O § 6º trata da publicação das alíquotas: o IBS por ato do
  Comitê Gestor e a CBS por ato do Poder Executivo da União.

Esses valores estão em `rtclab/fin/parametros.yaml` (`aliquota_total`, `reducao_iss`, `exclusoes_par9`), todos com
status `confirmado`.

## 2. A diferença a explicar

| | p.p. |
|---|---:|
| 10,850% − neutra do período (6,392%) | 4,458 |
| 10,850% − neutra trimestral máxima (6,498%) | 4,352 |
| 10,850% − neutra trimestral mínima (6,268%) | 4,582 |

No tratamento sem dedução de perdas a neutra do período é 4,619% e a diferença é de 6,231 p.p.

## 3. Hipóteses testadas

Cada linha muda uma só peça do cálculo e mede o efeito contra a neutra de referência. "Faixa trimestral" é o
mínimo e o máximo da neutra recalculada trimestre a trimestre.

| hipótese | neutra, PDD como proxy (%) | faixa trimestral (%) | efeito (p.p.) | neutra, sem dedução (%) | efeito (p.p.) |
|---|---:|---:|---:|---:|---:|
| referência (motor, regime pleno, sem § 9º) | 6,392 | 6,268 a 6,498 | 0,000 | 4,619 | 0,000 |
| **(a)** a1: § 9º, II, ISS fora da base | 6,506 | 6,372 a 6,620 | +0,113 | 4,678 | +0,059 |
| **(a)** a2: § 9º, I, IBS/CBS fora da base | 6,829 | 6,688 a 6,949 | +0,437 | 4,843 | +0,224 |
| **(a)** § 9º, I e II juntos | 6,958 | 6,805 a 7,089 | +0,566 | 4,907 | +0,288 |
| **(b)** só intermediação de crédito | 4,650 | 4,650 a 4,650 | −1,742 | 1,944 | −2,675 |
| **(b)** crédito, PIS/Cofins atual sem dedução da PDD | 11,123 | 8,365 a 13,701 | +4,730 | 4,650 | +0,031 |
| **(c)** c1: PIS/Cofins sem dedução da PDD e da perda de TVM | 8,178 | 7,647 a 8,564 | +1,786 | 5,909 | +1,290 |
| **(c)** c2: PIS/Cofins também sobre outras receitas operacionais | 8,895 | 7,590 a 10,209 | +2,502 | 6,427 | +1,808 |
| **(c)** c3: captação deduzida por inteiro no PIS/Cofins | 5,462 | 5,250 a 5,601 | −0,930 | 3,947 | −0,672 |
| **(c)** c4: ISS de 2% em vez de 5% | 5,347 | 5,297 a 5,389 | −1,045 | 3,863 | −0,755 |
| **(c)** c5: teto, Despesas Tributárias do IF.data como carga | 7,730 | 5,840 a 8,725 | +1,338 | 5,585 | +0,966 |
| combinada: (a) com a carga no teto (c5) | 8,539 | 6,311 a 9,757 | +2,146 | 5,996 | +1,377 |
| 2027 no mesmo ano: ISS mantido e § 10, sem (a) e (c) | 5,347 | 5,297 a 5,388 | −1,045 | 3,864 | −0,755 |
| combinada de 2027: ISS mantido, § 10, (a) e teto (c5) | 7,207 | 5,137 a 8,303 | +0,814 | 5,089 | +0,470 |

### (a) Exclusões do § 9º

O motor tratava a margem observada como base. Pelo § 9º, a base exclui o ISS e o próprio IBS/CBS. As duas exclusões
foram implementadas como opção do motor (`apurar(..., exclusoes_par9=True)` e `--exclusoes-par9` na linha de comando):

- **ISS (II):** sai da base o ISS ainda devido no ano sobre tarifas e comissões: 5% × tarifas × fração remanescente
  (1,000 em 2027 e 2028; 0,900 a 0,600 de 2029 a 2032; 0,000 em 2033; ADCT, art. 128).
- **IBS/CBS (I):** a base passa a ser a margem dividida por (1 + alíquota). É **premissa assumida**: supõe que a margem
  publicada no IF.data inclui o tributo, como inclui hoje o PIS/Cofins e o ISS (contabilizados em despesas
  tributárias). Na neutralidade, t·B/(1+t) = C dá t = C/(B − C).

Juntas, as exclusões elevam a neutra em 0,566 p.p. (6,958%) e explicam 12,696% da diferença de 4,458 p.p. O efeito é
pequeno porque o ISS é 1,742% da base e a conversão de alíquota "por dentro" em "por fora" só pesa na proporção da
própria alíquota.

Efeito do § 9º nos cenários legais (débito com a opção ligada, mesma carga atual):

| tratamento | cenário | débito sem § 9º | débito com § 9º | diferença | variação sem § 9º (% da carga) | variação com § 9º (% da carga) |
|---|---|---:|---:|---:|---:|---:|
| PDD como proxy | legal 2027 | 97.260.447,385 | 86.412.471,801 | −10.847.975,584 | 86,085 | 68,370 |
| PDD como proxy | legal 2033 | 119.744.728,349 | 106.439.758,530 | −13.304.969,819 | 95,545 | 73,817 |
| sem dedução | legal 2027 | 137.169.421,423 | 122.415.154,740 | −14.754.266,683 | 151,257 | 127,163 |
| sem dedução | legal 2033 | 165.724.121,999 | 147.310.330,667 | −18.413.791,332 | 170,630 | 140,560 |

Os CSVs da simulação (`saidas/fin_simulacao.csv`, `dados_publicados/agregado_fin.csv`) gravam os cenários legais
sem o § 9º, na mesma base dos cenários de neutralidade, para que as linhas se comparem diretamente.

### (b) Neutralidade restrita à intermediação de crédito

Base: receita de operações de crédito, menos a captação rateada pela proporção da receita de crédito nas receitas
positivas (art. 202), menos as perdas de crédito do tratamento. Carga atual: PIS/Cofins de 4,650% sobre a mesma margem;
crédito não paga ISS.

- Com a premissa do motor (a PDD deduz hoje do PIS/Cofins), a neutra do crédito é **4,650%** por construção, porque
  base nova e base do PIS/Cofins coincidem. A hipótese **afasta** a neutra da alíquota legal (−1,742 p.p.): a
  alíquota de 6,392% da carteira toda só passa de 4,650% por causa do ISS das tarifas.
- Só quando a hipótese (b) se combina com c1 (a PDD não deduz do PIS/Cofins atual, mas a perda deduz da base nova) a
  neutra do crédito chega a **11,123%** (8,365% a 13,701% por trimestre), perto de 10,850%. A combinação depende de c1,
  que não passa no teste de consistência do item (c). Fica registrada como coincidência numérica, não como explicação.

### (c) Carga atual subestimada pela premissa

O IF.data não abre as Despesas Tributárias, e a carga atual do motor é premissa: PIS/Cofins de 4,650% sobre receitas
menos deduções e ISS de 5% sobre tarifas. As Despesas Tributárias publicadas somam R$ 74.049.486,023 mil no período,
120,924% da carga da premissa (R$ 61.236.522,643 mil). Como incluem também outros tributos (IPTU, taxas), servem de
**teto observável** da carga que a reforma substitui.

- c1 (PDD não deduz no PIS/Cofins atual, +1,786 p.p.) e c2 (PIS/Cofins também sobre outras receitas operacionais,
  +2,502 p.p.) dão, cada uma, carga **acima do teto** no agregado (R$ 78.342.957,040 mil e R$ 85.206.137,639 mil).
  Nenhuma das duas pode valer por inteiro. Por isso não se somam.
- c3 (captação deduzida por inteiro, como na Lei 9.718/1998, em vez do rateio do art. 202 aplicado também à carga
  atual) e c4 (ISS de 2%, o mínimo legal) **reduzem** a neutra: a premissa de 5% já é o teto do ISS.
- O máximo coerente com o dado é usar a carga no teto (c5): +1,338 p.p., para 7,730%, com faixa trimestral larga
  (5,840% a 8,725%), porque as Despesas Tributárias oscilam mais que a premissa.

## 4. O que sobra

Na leitura mais favorável à lei, (a) e (c) juntas (exclusões do § 9º e carga no teto) levam a neutra a 8,539% no
regime pleno. O efeito combinado (+2,146 p.p.) passa da soma das partes (0,566 + 1,338) porque a conversão "por fora"
cresce com a carga. A hipótese (b), sozinha, joga contra.

A comparação com 10,850% precisa ainda respeitar o ano:

- **2027 (10,850%).** O ISS continua devido e o § 10 reduz em 2,000 p.p. a soma nas tarifas. A neutra do mesmo ano só
  precisa repor o PIS/Cofins: 5,347% sem (a) e (c), 7,207% com elas. A comparação no mesmo ano **aumenta** a distância
  em 1,045 p.p.
- **2033 (12,500%).** O ISS está extinto e não há redução. A comparação certa é com a neutra do regime pleno, 8,539%.

| | 2027 (10,850%) | 2033 (12,500%) |
|---|---:|---:|
| neutra combinada do mesmo ano, PDD como proxy (%) | 7,207 | 8,539 |
| **resíduo sem explicação (p.p.)** | **3,643** | **3,961** |
| resíduo em R$ mil, período, ordem de grandeza | 32.201.825,938 | 34.352.621,107 |
| resíduo em % das despesas administrativas do período | 13,350 | 14,242 |
| resíduo no tratamento sem dedução (p.p.) | 5,761 | 6,504 |

Sobram entre 3,643 e 3,961 p.p., cerca de um terço da alíquota legal (33,576% em 2027 e 31,688% em 2033), mesmo na leitura mais favorável. Os dois resíduos
são próximos: a trajetória de 10,850% a 12,500% acompanha a saída do ISS e a retirada do § 10, e a diferença de nível
não vem do calendário da transição.

Candidatos não testados aqui, sem dado público para medir:

- **Crédito das aquisições.** No regime novo a instituição toma crédito do IBS/CBS pago nas aquisições (o motor tem
  `credito_aquisicoes`, que a simulação com IF.data deixa em zero). A neutralidade arrecadatória exige alíquota
  maior sobre a base para compensar esse crédito. O resíduo equivale a 13,350% a 14,242% das despesas administrativas
  do período (R$ 241.209.469,668 mil). Essa é a ordem de grandeza do crédito com a alíquota de referência do regime
  geral sobre a parte tributada dessas despesas. É o candidato mais forte, mas a parcela creditável não é publicada.
- **Amostra.** A lei calibra o setor inteiro (seguradoras, previdência, capitalização, cooperativas, IPs, consórcios,
  arranjos de pagamento), e a estimativa usa 10 conglomerados bancários.
- **Conceito de receita.** A DRE do IF.data compensa resultados (câmbio, derivativos, ajustes a valor justo) que a base
  legal pode tratar de outro modo, e as linhas `a_classificar` e a conta 141857 mudam a base em alguns pontos
  percentuais.
- **Escolha de política.** Nada na lei diz que 10,850% é a alíquota de neutralidade. O resíduo também é compatível com
  aumento intencional de carga.

## 5. Onde está no código

- `rtclab/fin/parametros.yaml`: `aliquota_total` (soma e `reducao_iss` por ano, status `confirmado`),
  `iss_remanescente` (ADCT, art. 128), `exclusoes_par9`.
- `rtclab/fin/regime_especifico.py`: `aliquota_legal(ano)`, `fracao_iss(ano)` e `apurar(..., exclusoes_par9=...)`. O
  débito é base × soma − parcela sujeita ao ISS × redução do § 10.
- `rtclab/fin/simulacao.py`: cenários `legal_2027` e `legal_2033` nos dois tratamentos de perdas, com
  `reducao_iss_pp` e `iss_remanescente` em `saidas/fin_simulacao.csv` e `saidas/fin_ranking.csv`.
- `rtclab/fin/reconciliacao.py`: as hipóteses deste documento (`saidas/fin_reconciliacao.csv`, publicado em
  `dados_publicados/reconciliacao_aliquota.csv`).
