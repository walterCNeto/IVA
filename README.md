# rtc-lab — Implantação da Reforma Tributária do Consumo (CBS/IBS/IS)

Laboratório para **implantar e analisar a implantação** da Reforma Tributária do Consumo
(EC 132/2023, LC 214/2025, LC 227/2026) em dois grupos de empresas, usando como motor de
referência os repositórios abertos da Receita Federal/Serpro (licença MIT).

| Grupo | Regime | Papel da calculadora oficial | O que este projeto constrói |
|---|---|---|---|
| **Não financeiras** (indústria, comércio, serviços) | Regime regular e Simples Nacional | Motor principal, cálculo por item de documento fiscal | Cenários setoriais, comparação de carga atual × nova, mapa de lacunas (`TRATAMENTO_NAO_IMPLEMENTADO`), checklist de ERP |
| **Financeiras** (bancos, fintechs/IPs, assets, seguradoras, arrendadoras) | Regime específico de serviços financeiros (LC 214, arts. 181 e seguintes; transição no art. 233) | Só cobre **aquisições** (crédito de insumos) e o documento informativo `cClassTrib 820007` | Motor próprio de base de cálculo por receitas menos deduções legais, alíquota de transição 2027–2033, crédito de aquisições |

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
│   └── fin/parametros.yaml      # deduções e alíquotas (preencher com base legal)
├── cenarios/
│   ├── nao_financeiras/         # JSON no leiaute da API oficial
│   └── financeiras/             # DRE gerencial por linha de receita (CSV)
├── docs/PLANO.md                # fases, entregáveis e prompts do Claude Code
├── scripts/bootstrap.sh         # submódulos + build da calculadora
└── tests/
```

## Começo rápido

```bash
bash scripts/bootstrap.sh          # clona submódulos e sobe a calculadora (requer Java 25)
pip install -e .
python -m rtclab.naofin.cenarios cenarios/nao_financeiras/exemplo_oficial_4_itens.json
python -m rtclab.fin.regime_especifico cenarios/financeiras/banco_exemplo.csv --ano 2027
pytest -q
```

Resultados numéricos sempre com três casas decimais.

## Avisos

Projeto independente, sem vínculo com a Receita Federal. Parâmetros do regime financeiro em
`parametros.yaml` estão marcados `a_confirmar` até conferência com a LC 214/2025 consolidada
(redação da LC 227/2026) e com as alíquotas fixadas pelo Comitê Gestor/RFB.

Licença MIT.
