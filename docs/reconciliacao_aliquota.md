# Reconciliação: alíquota neutra estimada × alíquota legal do art. 233

A simulação estima uma alíquota neutra de IBS+CBS entre 6,268% e 6,498% por trimestre (6,392% no período de 3T24 a 2T26),
no tratamento padrão das perdas (PDD como proxy). A LC 227/2026 fixou a soma legal em 10,850% para 2027. Este documento
testa quatro hipóteses para a diferença, (a) a (d), mede cada uma em pontos percentuais (p.p.) da alíquota neutra e mostra
o que fica sem explicação. Uma quinta, (e), o crédito do cliente pessoa jurídica, é descrita sem medida. Nenhum
parâmetro foi ajustado para fechar a conta.

**Achado.** O crédito sobre as aquisições dos bancos (d) é a peça que faltava. Sem ele, a leitura mais favorável à lei
deixava 3,643 p.p. (2027) e 3,961 p.p. (2033) sem explicação. Com ele, sobram 1,520 p.p. em 2027, e em 2033 a neutra
combinada passa da alíquota legal em 1,000 p.p. (crédito a 26,500%) a 1,286 p.p. (27,910%). A alíquota legal fica
dentro da faixa que dados públicos conseguem justificar, e a variação de carga sem o crédito (+86,085% em 2027) é só o
limite superior sem o crédito das aquisições.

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
| **(d)** crédito sobre aquisições, alíquota de 2027 (11,400%) | 8,184 | 7,931 a 8,406 | +1,791 | 5,913 | +1,294 |
| **(d)** idem, 70% dos fornecedores no regime regular | 7,646 | 7,432 a 7,830 | +1,254 | 5,525 | +0,906 |
| **(d)** crédito sobre aquisições, 2033, teto (26,500%) | 10,557 | 10,134 a 10,991 | +4,164 | 7,628 | +3,009 |
| **(d)** idem, 70% dos fornecedores no regime regular | 9,307 | 8,974 a 9,630 | +2,915 | 6,725 | +2,106 |
| **(d)** crédito sobre aquisições, 2033, CGIBS (27,910%) | 10,778 | 10,339 a 11,233 | +4,386 | 7,788 | +3,169 |
| **(d)** idem, 70% dos fornecedores no regime regular | 9,462 | 9,118 a 9,799 | +3,070 | 6,837 | +2,218 |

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

Efeito do § 9º nos cenários legais (débito com a opção ligada, mesma carga atual). As variações desta tabela não
abatem o crédito das aquisições (d) e são, portanto, limites superiores sem o crédito das aquisições:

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

### (d) Crédito sobre as aquisições

No regime novo o banco toma crédito do IBS/CBS pago nas aquisições (LC 214/2025, art. 47), e o fisco perde essa
arrecadação. Para manter a receita, o débito sobre os serviços financeiros precisa cobrir a carga atual **mais** o
crédito: a neutra passa de C/B para (C + Cr)/B.

**Fonte.** Balancete Cosif do conglomerado prudencial (BCB, documento 4060), grupo 8.1.7 (despesas administrativas),
aberto por subconta (`rtclab/fin/cosif.py`, sobre os arquivos baixados pelo coletor do repositório DadosBancoSafra). Os
códigos de conglomerado do Cosif são os mesmos do IF.data. O resultado acumula no semestre, e junho e dezembro saem por
diferença. A soma das subcontas fecha com o total 8.1.7 em todos os trimestres com abertura. Até 4T24 o arquivo público
traz só o total do grupo. Nesses dois trimestres o total de cada instituição é aberto pela composição média da própria
instituição em 2025-2026 (**premissa assumida**), que responde por 24,784% da despesa do período.

**Classificação** (`rtclab/fin/aquisicoes_depara.yaml`). Cada subconta recebe um item representativo (NBS ou NCM),
o cClassTrib e um grau de confiança. A alíquota efetiva e a redução vêm da calculadora local da Receita (v1.7.3, base
V0074): `/dados-abertos` para a classificação e cálculo de um item de R$ 1.000 em São Paulo por cenário
(`scripts/consultar_aquisicoes.py`).

| subconta | item | cClassTrib | redução | confiança | despesa do período (R$ mil) |
|---|---|---|---:|---|---:|
| processamento de dados | NBS 1.1509.00.00 | 000001 | 0,000% | alta | 43.356.156,752 |
| serviços técnicos especializados | NBS 1.1501.10.00 | 000001 | 0,000% | média | 27.629.669,982 |
| serviços de terceiros | NBS 1.1806.40.00 | 000001 | 0,000% | média | 26.193.671,652 |
| manutenção e conservação | NBS 1.2001.60.00 | 000001 | 0,000% | alta | 10.825.950,939 |
| aluguéis | NBS 1.1002.20.00 | 200027 | 70,000% | média | 9.040.417,958 |
| vigilância e segurança | NBS 1.1802.50.00 | 000001 | 0,000% | alta | 7.882.398,682 |
| propaganda e publicidade | NBS 1.1406.33.00 | 000001 | 0,000% | alta | 7.766.495,948 |
| honorários | NBS 1.1301.20.00 | 200052 | 30,000% | baixa | 6.020.280,942 |
| comunicações | NBS 1.1701.33.00 | 000001 | 0,000% | alta | 5.614.717,608 |
| promoções e relações públicas | NBS 1.1401.32.00 | 000001 | 0,000% | baixa | 4.410.093,276 |
| transporte | NBS 1.0501.15.00 | 000001 | 0,000% | média | 3.947.968,985 |
| água, energia e gás | NCM 2716.00.00 | 000001 | 0,000% | média | 3.472.649,808 |
| viagem no país | NBS 1.0303.11.00 | 200048 | 40,000% | baixa | 1.540.771,672 |
| material | NCM 4802.56.10 | 000001 | 0,000% | média | 1.501.622,082 |
| publicações | NBS 1.2101.30.00 | 000001 | 0,000% | baixa | 82.972,942 |

Valores exatos, a três casas, em `dados_publicados/aquisicoes_subcontas.csv`. A despesa creditável soma
R$ 159.285.839,228 mil, 35,337% do grupo 8.1.7 e 66,036% das despesas administrativas do IF.data (que excluem pessoal).
Por confiança: alta, R$ 75.445.719,929 mil (47,365%); média, R$ 71.786.000,467 mil; baixa,
R$ 12.054.118,832 mil (7,568%).

**Fora do crédito, com justificativa.** Pessoal (proventos, encargos, benefícios, treinamento, estagiários; 55,818% do
grupo) não é aquisição de bem ou serviço. Despesas tributárias, multas e contribuições filantrópicas não são operação
onerosa com fornecedor. Seguros e serviços do sistema financeiro são serviços financeiros do regime específico, cujo
crédito ao adquirente segue regra própria (art. 195 e seguintes) e não foi medido. Viagem ao exterior é importação de
serviço consumido fora do país. A taxa de administração do fundo é serviço financeiro. "Outras despesas
administrativas" (R$ 19.331.050,944 mil) tem composição desconhecida e fica fora por prudência. Depreciação e amortização
(grupo 8.1.8) não geram crédito na despesa: o crédito do ativo imobilizado é tomado na aquisição, que o balancete não
mostra.

**Alíquotas do crédito** (premissas assumidas, `aliquotas_credito` no YAML):

- **2027:** CBS de referência de 11,300% (estimativa do TCU, a substituir pela resolução do Senado) mais IBS de 0,100%
  (0,050% estadual e 0,050% municipal) = 11,400%.
- **2033:** dois cenários, 26,500% (teto da LC 214) e 27,910% (estimativa do CGIBS).
- Fornecedores: 100% no regime regular, com sensibilidade de 70%. Fornecedor do Simples Nacional transfere crédito
  menor, aqui tratado como nenhum.
- O valor da aquisição sem tributo é a despesa contabilizada hoje. Se o preço de hoje carrega PIS/Cofins e ISS que
  saem do preço, o crédito em reais fica um pouco menor.

**Resultado.** O crédito do período soma R$ 17.161.007,520 mil a 11,400%, R$ 39.891.815,728 mil a 26,500% e
R$ 42.014.361,399 mil a 27,910%, isto é, 10,774%, 25,044% e 26,377% da despesa creditável, abaixo da alíquota nominal por
causa das reduções de aluguéis, honorários e viagens. Sozinho, ele eleva a neutra de 6,392% para 8,184% (2027), 10,557%
(2033, teto) e 10,778% (2033, CGIBS). Com 70% dos fornecedores no regime regular, 7,646%, 9,307% e 9,462%.

### (e) Crédito ao cliente pessoa jurídica (não medido)

O cliente pessoa jurídica no regime regular toma crédito do IBS/CBS que paga ao banco nas operações em que a lei o
admite (LC 214/2025, arts. 194 e 195, e as regras da DeRE). Para o fisco, esse crédito é outra arrecadação perdida, e
uma alíquota legal calibrada para a neutralidade da arrecadação **líquida** do setor precisa ser maior para compensá-lo.
O efeito vai no mesmo sentido de (d) e aumentaria a alíquota neutra. Não há dado público que separe, por banco, a
receita de serviços e de intermediação cobrada de pessoas jurídicas no regime regular, nem a parcela dessas operações
que dá direito a crédito. Por isso a hipótese fica descrita e não medida, e não entra no resíduo.

## 4. O que sobra

A combinação final soma, no mesmo ano da alíquota legal, as exclusões do § 9º (a), a carga atual no teto das Despesas
Tributárias (c5) e o crédito sobre as aquisições (d):

- **2027 (10,850%).** O ISS continua devido e o § 10 reduz a soma nas tarifas: t = (K + Cr + red·Y)/(X − K − Cr), com
  K a carga sem o ISS, Y as tarifas e X a margem com tarifas.
- **2033 (12,500%).** O ISS está extinto: t·B/(1+t) − Cr = carga, isto é, t = (carga + Cr)/(B − carga − Cr).

| combinação, PDD como proxy | 2027 (10,850%) | 2033, crédito a 26,500% | 2033, crédito a 27,910% |
|---|---:|---:|---:|
| sem o crédito (Etapa 1): (a) e (c5) | 7,207 | 8,539 | 8,539 |
| **(a), (c5) e (d): neutra combinada final (%)** | **9,330** | **13,500** | **13,786** |
| faixa trimestral (%) | 7,027 a 10,609 | 10,749 a 15,140 | 11,002 a 15,453 |
| **resíduo final (p.p.)** | **+1,520** | **−1,000** | **−1,286** |
| resíduo em R$ mil, período, ordem de grandeza | 13.178.849,100 | −8.439.236,128 | −10.827.100,004 |
| (a) e (d), carga da premissa (sem c5): neutra (%) | 7,737 | 11,803 | 12,080 |
| resíduo (p.p.) | +3,113 | +0,697 | +0,420 |
| (a) e (d) com 70% regular, carga da premissa: neutra (%) | 7,110 | 10,263 | 10,451 |
| resíduo (p.p.) | +3,740 | +2,237 | +2,049 |
| tratamento sem dedução, (a), (c5) e (d): resíduo (p.p.) | +4,300 | +3,098 | +2,906 |

Antes do crédito sobravam 3,643 p.p. (2027) e 3,961 p.p. (2033), cerca de um terço da alíquota legal. O crédito sobre
aquisições é, de longe, a maior peça medida: +2,123 p.p. na combinação de 2027 e +4,961 a +5,247 p.p. na de 2033.

Leitura do resíduo, sem forçar o fechamento:

- **2033.** Com a carga no teto e o crédito, a neutra combinada (13,500% a 13,786%) passa da alíquota legal de
  12,500%. Com a carga da premissa, fica entre 11,803% e 12,080%, abaixo dela por 0,420 a 0,697 p.p. A alíquota legal
  de 2033 está, portanto, **dentro** da faixa que a carga atual observável e o crédito das aquisições justificam. O
  resíduo muda de sinal conforme a carga atual seja a da premissa ou a do teto, e esse é o intervalo de incerteza que
  dados públicos permitem.
- **2027.** Sobram 1,520 p.p. mesmo na leitura mais favorável, porque a alíquota do crédito de 2027 é baixa (11,400%,
  quase só CBS) e o débito de 10,850% sobre os serviços financeiros recompõe também a carga do PIS/Cofins, que ainda é
  a maior parte da carga substituída. A transição de 2027 a 2032 pede, então, uma alíquota acima da neutra do mesmo
  ano. É compatível com a leitura de que a lei fixou a trajetória pela neutralidade de 2033 e não ano a ano.
- **Sensibilidade.** Com 70% dos fornecedores no regime regular, o resíduo volta a 3,740 p.p. em 2027 e a 2,049 a
  2,237 p.p. em 2033 (carga da premissa). No tratamento sem dedução de perdas a base é maior, e os resíduos ficam
  entre 2,906 e 4,300 p.p.
- **O que puxaria a neutra ainda para cima:** o crédito do cliente PJ (e), não medido; a parte creditável de "outras
  despesas administrativas"; e os serviços financeiros adquiridos por outros bancos. **Para baixo:** fornecedores
  fora do regime regular; o preço de hoje sem PIS/Cofins e ISS; a composição imputada de 2024.

Candidatos ainda não testados, sem dado público para medir:

- **Amostra.** A lei calibra o setor inteiro (seguradoras, previdência, capitalização, cooperativas, IPs, consórcios,
  arranjos de pagamento), e a estimativa usa 10 conglomerados bancários.
- **Conceito de receita.** A DRE do IF.data compensa resultados (câmbio, derivativos, ajustes a valor justo) que a base
  legal pode tratar de outro modo, e as linhas `a_classificar` e a conta 141857 mudam a base em alguns pontos
  percentuais.
- **Escolha de política.** Nada na lei diz que 10,850% é a alíquota de neutralidade. O resíduo de 2027 também é
  compatível com aumento intencional de carga na transição.

## 5. Consequência para a variação de carga

A variação de carga sem o crédito (+86,085% em 2027 e +95,545% em 2033 no tratamento padrão) é o **limite superior sem
o crédito das aquisições**, não previsão. Com o crédito, que é direito do banco pelo art. 47, a variação agregada cai
para +58,061% em 2027 e fica entre +26,935% (crédito a 27,910%) e +30,401% (26,500%) em 2033. Com 70% dos fornecedores no
regime regular, +66,468% em 2027 e +47,518% a +49,944% em 2033. A variação continua positiva porque o débito legal é
calculado sem o § 9º, sem o crédito do cliente PJ e contra a carga atual da premissa, que fica abaixo do teto observado.

## 6. Onde está no código

- `rtclab/fin/parametros.yaml`: `aliquota_total` (soma e `reducao_iss` por ano, status `confirmado`),
  `iss_remanescente` (ADCT, art. 128), `exclusoes_par9`.
- `rtclab/fin/regime_especifico.py`: `aliquota_legal(ano)`, `fracao_iss(ano)` e `apurar(..., exclusoes_par9=...)`. O
  débito é base × soma − parcela sujeita ao ISS × redução do § 10.
- `rtclab/fin/cosif.py`: despesas por subconta 8.1.7 do balancete Cosif (cache em `dados/cosif/`, fora do git).
- `rtclab/fin/aquisicoes_depara.yaml` e `rtclab/fin/aquisicoes.py`: de-para das subcontas, alíquotas da calculadora e
  cálculo do crédito; `scripts/consultar_aquisicoes.py` consulta a calculadora e grava o bloco `calculadora` do YAML.
- `rtclab/fin/simulacao.py`: cenários `legal_2027`, `legal_2033_teto` e `legal_2033_cgibs` nos dois tratamentos de
  perdas, com `reducao_iss_pp`, `iss_remanescente`, `credito_aquisicoes`, `credito_aquisicoes_70`,
  `variacao_sem_credito_rs` e `aliquota_neutra_com_credito_pct` em `saidas/fin_simulacao.csv` e
  `saidas/fin_ranking.csv`.
- `rtclab/fin/reconciliacao.py`: as hipóteses deste documento (`saidas/fin_reconciliacao.csv`, publicado em
  `dados_publicados/reconciliacao_aliquota.csv`).
