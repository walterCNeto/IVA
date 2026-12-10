# rtc-lab — Implantação da Reforma Tributária do Consumo (CBS/IBS/IS)

Laboratório para **implantar e analisar a implantação** da Reforma Tributária do Consumo
(EC 132/2023, LC 214/2025, LC 227/2026) em dois grupos de empresas, usando como motor de
referência os repositórios abertos da Receita Federal/Serpro (licença MIT).

| Grupo | Regime | Papel da calculadora oficial | O que este projeto constrói |
|---|---|---|---|
| **Não financeiras** (indústria, comércio, serviços) | Regime regular e Simples Nacional | Motor principal, cálculo por item de documento fiscal | Cenários setoriais, comparação de carga atual × nova, mapa de lacunas (`TRATAMENTO_NAO_IMPLEMENTADO`), checklist de ERP |
| **Financeiras** (bancos, fintechs/IPs, assets, seguradoras, arrendadoras) | Regime específico de serviços financeiros (LC 214, arts. 181 e seguintes; transição no art. 233) | Só cobre **aquisições** (crédito de insumos) e o documento informativo `cClassTrib 820007` | Motor próprio de base de cálculo por receitas menos deduções legais, alíquota legal 2027–2033 (art. 233, §§ 9º e 10), crédito de aquisições |

## Achado que orienta o desenho

A calculadora `regime-regular` (v1.7.3, release 15) calcula por **operação/item de DF-e**. O setor
financeiro é tributado por **apuração de base de receitas** com deduções (art. 185), inclusão de
reversões de provisão e recuperações (art. 186) e alíquota própria de transição (art. 233). Na base
embarcada os NBS financeiros (109012 depósito, 109013 crédito, 109015 arrendamento, 109031–109043
seguros, 109051–109052 corretagem e gestão de carteiras) aparecem como classificação, e o
`cClassTrib 820007` é um "documento com informações de fornecimento de serviços financeiros", sem
tributo calculado. O roadmap (release 16 e 2027) não prevê o regime específico financeiro.
Daí a trilha financeira ter motor próprio, com a calculadora usada só do lado das compras.

## Fontes oficiais (submódulos em `vendor/`)

| Repositório | Stack | Uso aqui |
|---|---|---|
| [ReceitaFederal/calculadora-rtc-regime-regular](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular) | Java 25, Spring Boot 4.1, SQLite, Flyway | API local `:8080/api/calculadora`, dados abertos (CST, cClassTrib, NCM/NBS, alíquotas) |
| [ReceitaFederal/calculadora-rtc-simples-nacional](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional) | Java | Trilha não financeira, PMEs |
| [ReceitaFederal/calculadora-rtc-gerador-danfse](https://github.com/ReceitaFederal/calculadora-rtc-gerador-danfse) | Go | Geração de DANFSE para o piloto de NFS-e |

## Estrutura

```
rtc-lab/
├── vendor/                      # submódulos oficiais (scripts/bootstrap.sh)
├── rtclab/
│   ├── cliente.py               # cliente HTTP da calculadora local
│   ├── naofin/cenarios.py       # roda cenários e consolida por item/estado
│   └── fin/regime_especifico.py # motor do regime específico financeiro
│   └── fin/parametros.yaml      # deduções, alíquotas legais do art. 233 e exclusões do § 9º
│   └── fin/ifdata.py            # DRE trimestral do IF.data (BCB) por conglomerado, com cache
│   └── fin/depara_ifdata.yaml   # contas da DRE do IF.data -> linhas de parametros.yaml
│   └── fin/simulacao.py         # cenários de alíquota (neutralidade ±10% e legal 2027/2033) por instituição
│   └── fin/reconciliacao.py     # alíquota neutra × legal: (a) § 9º, (b) só crédito, (c) carga atual, (d) crédito das aquisições
│   └── fin/cosif.py             # despesas administrativas por subconta Cosif 8.1.7 (balancete do conglomerado, doc. 4060)
│   └── fin/aquisicoes.py        # crédito de IBS/CBS sobre aquisições (de-para em aquisicoes_depara.yaml)
├── cenarios/
│   ├── nao_financeiras/         # JSON no leiaute da API oficial
│   └── financeiras/             # DRE gerencial por linha de receita (CSV)
├── docs/PLANO.md                # fases, entregáveis e prompts do Claude Code
├── scripts/bootstrap.sh         # submódulos + build da calculadora
├── app/streamlit_app.py         # app Streamlit (dados agregados)
├── dados_publicados/            # agregados do grupo, versionados
└── tests/
```

## Começo rápido

```bash
bash scripts/bootstrap.sh          # clona submódulos e sobe a calculadora (requer Java 25)
pip install -e .
python -m rtclab.naofin.cenarios cenarios/nao_financeiras/exemplo_oficial_4_itens.json
python -m rtclab.fin.regime_especifico cenarios/financeiras/banco_exemplo.csv --ano 2027   # 10,85%, § 10
python -m rtclab.fin.regime_especifico cenarios/financeiras/banco_exemplo.csv --ano 2027 --exclusoes-par9
pytest -q
```

Resultados numéricos sempre com três casas decimais.

## Financeiras

Simulação do regime específico (LC 214/2025, arts. 181 e seguintes; transição no art. 233) só com dado
público: a DRE do IF.data (BCB, relatório 4, conglomerados prudenciais) dos últimos 8 trimestres publicados,
para o Safra e os pares Itaú, Bradesco, Santander, BTG Pactual, Banco do Brasil, Caixa, Votorantim, Daycoval e
ABC Brasil. `depara_ifdata.yaml` liga cada conta dos dois leiautes do IF.data (Cosif até 2024 e Res. 4.966 desde
2025) às linhas de `parametros.yaml`; despesas de pessoal e administrativas ficam `vedada` e contas ambíguas em
`a_classificar` (fora da base, somadas na coluna `a_classificar` e listadas em `saidas/diag_a_classificar.csv`).
Câmbio e os demais resultados de intermediação entram como receita pelo valor líquido nos dois leiautes
(linha `outros_resultados_intermediacao`, art. 182, a confirmar). Como o IF.data não abre as Despesas Tributárias,
a carga atual é **premissa assumida**: PIS/Cofins 4,65% sobre receitas menos despesas de intermediação e ISS 5%
sobre tarifas e comissões. A alíquota de neutralidade iguala, trimestre a trimestre, o débito novo à carga atual
somada das dez instituições; os outros cenários são ±10% sobre ela e a alíquota legal com o crédito das aquisições (`legal_2027`,
`legal_2033_teto` e `legal_2033_cgibs`). Saídas em `saidas/fin_simulacao.csv`
(instituição × trimestre × cenário: base nova, débito, carga atual, variação em R$ mil e em % do resultado de
intermediação, efeito em pontos-base sobre a carteira de crédito) e `saidas/fin_ranking.csv` (Safra vs. pares,
acumulado, ordenado pela variação de carga). Os dados ficam em cache em `dados/ifdata/` (fora do git); a fonte é,
nesta ordem, o cache, o bronze do coletor `safra_dados` (repo DadosBancoSafra, `--bronze`) e a API Olinda.

```bash
python -m rtclab.fin.simulacao                    # cache ou API Olinda
python -m rtclab.fin.simulacao --bronze ../DadosBancoSafra/DadosBancoSafra/data/bronze/bcb_ifdata
python scripts/relatorio_fin.py                   # docs/relatorio_financeiras.md (agregado) + nominal em saidas/
python scripts/extrair_dere.py                    # regrava rtclab/fin/dere_codigos.csv a partir do PDF do CGIBS
```

**Resultados v0.1** (10 conglomerados, 202409 a 202606, R$ mil, `--bronze`; agregados, sem identificar bancos):

| | PDD como proxy (`proxy_pdd`, padrão) | sem dedução de perdas (`sem_deducao`) |
|---|---:|---:|
| alíquota neutra por trimestre (%) | 6.268 a 6.498 | 4.404 a 5.062 |
| base nova acumulada | 957957826.766 | 1325792976.005 |
| carga atual acumulada (premissa) | 61236522.643 | 61236522.643 |
| variação de carga por banco, neutralidade (% da carga): mínimo / mediana / máximo | -5.539 / 3.764 / 18.685 | -12.197 / -3.784 / 28.202 |
| variação agregada nos cenários +10% / −10% | ±6123652.268 | ±6123652.261 |

**Alíquota legal.** A LC 227/2026 deu nova redação ao art. 233 da LC 214/2025 e fixou a soma IBS+CBS dos serviços
financeiros em 10,850% (2027 e 2028), 11,000% (2029), 11,150% (2030), 11,300% (2031), 11,500% (2032) e 12,500% (2033,
e daí em diante pelo art. 189, II). Nos serviços sujeitos ao ISS a soma cai 2,000, 1,800, 1,600, 1,400 e 1,200 p.p. de
2027 a 2032
(§ 10), e a base exclui o próprio IBS/CBS e o ISS (§ 9º). Os valores estão em `parametros.yaml` com status
`confirmado`; o motor aplica o § 10 sobre tarifas e comissões e tem o § 9º como opção (`--exclusoes-par9`).

**Crédito das aquisições.** Do débito legal abate-se o crédito de IBS/CBS sobre as aquisições (art. 47): despesas
administrativas do balancete Cosif do conglomerado prudencial (grupo 8.1.7, documento 4060, lido do bronze do coletor
`safra_dados`, `--cosif-bronze`; cache em `dados/cosif/`) por subconta, com NBS/NCM, cClassTrib e grau de confiança em
`rtclab/fin/aquisicoes_depara.yaml` e alíquota efetiva da calculadora local da Receita
(`python scripts/consultar_aquisicoes.py`, com a calculadora em `localhost:8080`). Pessoal, tributos, seguros,
serviços do sistema financeiro, multas, doações, viagens ao exterior, "outras despesas administrativas" e depreciação
ficam fora, com justificativa no YAML. Premissas assumidas: alíquota do crédito de 11.400% em 2027 (CBS de referência
de 11.300% do TCU, a substituir pela resolução do Senado, + IBS 0.100%) e, em 2033, 26.500% (teto da LC 214,
`legal_2033_teto`) ou 27.910% (estimativa do CGIBS, `legal_2033_cgibs`); 100% dos fornecedores no regime regular, com
sensibilidade de 70%; até 4T24 o Cosif público só tem o total 8.1.7, aberto pela composição de 2025-2026. A despesa
creditável soma R$ 159285839.228 mil (35.337% do grupo 8.1.7).

O resultado principal é a variação **com** o crédito. A variação sem o crédito é o limite superior sem o crédito das
aquisições, não uma previsão.

| | PDD como proxy | sem dedução de perdas |
|---|---:|---:|
| crédito das aquisições, 2027 / 2033 teto / 2033 CGIBS (R$ mil) | 17161007.520 / 39891815.728 / 42014361.399 | idem |
| **variação agregada com crédito, legal 2027 (% da carga atual)** | **58.061** | 123.233 |
| **variação agregada com crédito, legal 2033 (faixa CGIBS–teto)** | **26.935 a 30.401** | 102.020 a 105.486 |
| idem, 70% dos fornecedores no regime regular: 2027 / 2033 | 66.468 / 47.518 a 49.944 | 131.640 / 122.603 a 125.029 |
| limite superior sem o crédito das aquisições: 2027 / 2033 | 86.085 / 95.545 | 151.257 / 170.630 |
| variação por banco com crédito, legal 2027: mínimo / mediana / máximo | 46.379 / 63.142 / 71.485 | 88.830 / 113.404 / 197.392 |
| alíquota neutra com crédito: 2027 / 2033 teto / 2033 CGIBS (%) | 8.184 / 10.557 / 10.778 | 5.913 / 7.628 / 7.788 |

**Reconciliação (achado principal).** `docs/reconciliacao_aliquota.md` decompõe a distância entre a legal e a neutra:
as exclusões do § 9º somam +0.566 p.p.; restringir a neutralidade ao crédito dá −1.742 p.p. (crédito não paga ISS); a
carga atual no teto observável (Despesas Tributárias do IF.data) soma +1.338 p.p.; o crédito das aquisições (d) soma
+1.791 p.p. em 2027 e +4.164 a +4.386 p.p. em 2033. Sem (d) sobravam 3.643 p.p. (2027) e 3.961 p.p. (2033). Com (d),
o resíduo final é de 1.520 p.p. em 2027, e em 2033 a neutra combinada (13.500% a 13.786%) passa da legal em 1.000 a
1.286 p.p. O crédito ao cliente PJ (e) é descrito sem medida. O resíduo não é forçado a fechar.

Efeito de prazo (ordem de grandeza): a provisão não dedutível antecipa cerca de R$ 3177959.830 mil de tributo
em 7 trimestres (5.885% da carga atual), recuperados na baixa.

O relatório em `docs/relatorio_financeiras.md` traz só agregados (grupo, distribuição da variação de carga e
alíquota neutra por trimestre), sem valores por banco; a versão com nomes fica em `saidas/`, fora do git. A base
legal das linhas está em `parametros.yaml` (LC 214/2025, arts. 182, 185–187, 192 e 202; Decreto 12.955/2026,
art. 286) e o motor rateia a despesa de captação pelo art. 202. Perdas de crédito têm dois tratamentos (`tratamento_perdas`): `proxy_pdd`, o padrão, deduz a PDD líquida do IF.data no lugar da perda efetiva (premissa assumida, arts. 186 e 192, V); `sem_deducao` não deduz perda de crédito nem perda esperada de TVM e dá o teto da base. A simulação roda os dois, com alíquota neutra própria em cada um, e o relatório traz a sensibilidade. Cada conta do de-para traz o código de tributação
da DeRE (Anexo I, Tabela 11, extraída para `rtclab/fin/dere_codigos.csv` por `scripts/extrair_dere.py`); onde o
tratamento diverge do código, a conta vai para `saidas/divergencias_dere.csv` (situação aberta ou justificada), sem mudar o de-para; os mapeamentos de baixa confiança vão para `saidas/depara_baixa_confianca.csv`. O descasamento de prazo entre provisão e perda efetiva vai para `saidas/fin_efeito_prazo.csv`.

## App Streamlit

`app/streamlit_app.py` mostra a simulação financeira só com **agregados do grupo** (soma das 10 instituições), em
seis abas: visão geral, simulador (alíquota IBS+CBS de 0 a 15%, tratamento das perdas e parcela da conta 141857
tratada como regime geral, com as alíquotas legais de 2027 e 2033 marcadas no gráfico), sensibilidade, efeito de prazo, não financeiras (fixtures de `tests/fixtures`) e
premissas (`parametros.yaml`). Valores em R$ mil, três casas decimais.

Os dados vêm de `dados_publicados/`, versionado e sem coluna por instituição. Para regerar depois de rodar a
simulação (precisa do cache do IF.data em `dados/ifdata/` para a conta 141857):

```bash
python scripts/publicar_dados.py   # saidas/ -> dados_publicados/{agregado_fin,distribuicao_variacao,efeito_prazo_grupo,reconciliacao_aliquota,aquisicoes_subcontas}.csv
```

**Rodar localmente**

```bash
pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

Modo nominal (uso interno): com `saidas/fin_ranking.csv` presente e `IVA_MODO_NOMINAL=1` o app mostra também a aba
"Por instituição"; sem os dois, a aba não aparece. No Community Cloud `saidas/` não existe (está no `.gitignore`), então
o app publicado nunca mostra instituições.

```bash
IVA_MODO_NOMINAL=1 streamlit run app/streamlit_app.py          # PowerShell: $env:IVA_MODO_NOMINAL=1
```

**Publicar no Streamlit Community Cloud**

1. Suba o repositório para o GitHub (os submódulos de `vendor/` não são necessários ao app).
2. Em [share.streamlit.io](https://share.streamlit.io) escolha *Create app*, aponte para o repositório, a branch `main`
   e o arquivo principal `app/streamlit_app.py`.
3. Em *Advanced settings* use Python 3.11 ou superior; as dependências saem de `app/requirements.txt`
   (o Cloud procura esse arquivo ao lado do script).
4. Não defina `IVA_MODO_NOMINAL` no Cloud. Antes de publicar, rode `python scripts/publicar_dados.py` e
   `pytest tests/test_app.py` (a segunda garante que `dados_publicados/` não traz nomes, CNPJs nem códigos).
5. O link do PDF do artigo aparece na aba "Visão geral" quando houver um `.pdf` em `artigo/`.

## Avisos

Projeto independente, sem vínculo com a Receita Federal. Os parâmetros do regime financeiro em `parametros.yaml`
foram conferidos com a LC 214/2025 consolidada (redação da LC 227/2026), inclusive as alíquotas do art. 233; o que
ainda não tem base legal conferida continua marcado `a_confirmar`. As alíquotas de cada ente são publicadas por ato
do Comitê Gestor (IBS) e do Poder Executivo da União (CBS), mantida a soma do art. 233 (§§ 3º e 6º).

Licença MIT.
