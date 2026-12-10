# Lacunas da calculadora x ROADMAP.md (regime regular)

Gerado por `scripts/gerar_lacunas_md.py` a partir de `cenarios/nao_financeiras/lacunas_roadmap.json` e da resposta gravada em `tests/fixtures/lacunas_roadmap.json` (fato gerador 2027-05-18, SP). Os itens que falham foram mantidos: a falha é o resultado esperado.

Categorias: **lacuna real** (a calculadora não implementa o tratamento, ou ele depende de norma ainda não publicada); **lacuna de leiaute** (o cálculo roda, mas o tratamento não tem campo ou cClassTrib próprio); **coberto** (o cálculo roda com o tratamento específico do item).

## Lacuna real (6)

| # | Operação | NCM/NBS | cClassTrib | Estado | Erro | Item do roadmap |
|---|---|---|---|---|---|---|
| 1 | Gasolina A (monofásica) | 27101259 | 620001 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 2 | Óleo diesel (monofásico) | 27101921 | 620002 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 3 | GLP (monofásico, cobrado anteriormente) | 27111910 | 620006 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 5 | ZFM: crédito presumido de IBS nos fornecimentos a partir da ZFM | 85011019 | 810001 | NAO_IMPLEMENTADO | CAL-007 | Release 16: ZFM; 2027: tratamentos específicos de créditos presumidos |
| 7 | Regime automotivo: crédito presumido (art. 311) | 87032310 | 000003 | INCONSISTENCIA_ENTRADA | REG-035 | 2027: créditos presumidos; Release 16: regras do Imposto Seletivo |
| 11 | Incorporação imobiliária em regime especial (alíquota fixa) | 101011200 | 221002 | NAO_IMPLEMENTADO | CAL-007 | 2027: tratamentos específicos de operações com bens imóveis |

## Lacuna de leiaute (1)

| # | Operação | NCM/NBS | cClassTrib | Estado | Erro | Item do roadmap |
|---|---|---|---|---|---|---|
| 12 | Venda no varejo com cashback em desconto (sem cClassTrib nem campo próprio) | 19059090 | 000001 | CALCULO_SIMULADO | - | Release 16: cashback na modalidade de desconto na operação |

## Coberto (5)

| # | Operação | NCM/NBS | cClassTrib | Estado | Erro | Item do roadmap |
|---|---|---|---|---|---|---|
| 4 | ZFM: venda de bem industrializado de fora da ZFM para a ZFM | 85287200 | 200022 | CALCULO_SIMULADO | - | Release 16: evolução do tratamento das operações da ZFM |
| 6 | ZFM: importação por indústria incentivada (suspensão) | 85011019 | 550019 | CALCULO_SIMULADO | - | Release 16: evolução do tratamento das operações da ZFM |
| 8 | Aquisição de bem móvel com crédito presumido sob condição de revenda | 84713012 | 410017 | CALCULO_SIMULADO | - | 2027: ampliação dos tratamentos de créditos presumidos |
| 9 | Operações com bens imóveis (redução de 50%) | 110022000 | 200046 | CALCULO_SIMULADO | - | 2027: tratamentos específicos de operações com bens imóveis |
| 10 | Locação de imóvel com alíquota sobre a receita bruta | 110021000 | 221001 | CALCULO_SIMULADO | - | 2027: tratamentos específicos de operações com bens imóveis |

Códigos de erro: `CAL-007` classificação em desenvolvimento; `REG-035` alíquota do Imposto Seletivo não informada (ainda não definida em lei).

Observações:
- Itens 4 e 6 (ZFM) informam o grupo `tributacaoRegular` (CST 000, cClassTrib 000001, tributação integral); com ele a calculadora aplica o tratamento da ZFM e devolve `gTribRegular`. Antes falhavam com `REG-009` por falta desse dado no cenário, não por tratamento ausente.
- Item 7 (automotivo) informa o bloco `impostoSeletivo` (CST 000, cClassTrib 000001, primeiro fornecimento) e sai do `REG-013` para o `REG-035`: a calculadora pede a alíquota do IS do NCM 87032310, que ainda não foi fixada em lei. O cenário não informa alíquota para não inventar uma; o crédito presumido do art. 311 continua sem teste até lá.
- `coberto` quer dizer que o cálculo roda com o cClassTrib do tratamento; não quer dizer que todo o item do roadmap esteja implementado.
- Item 12: o cashback não tem `cClassTrib` nem campo no leiaute, então o item apenas mostra a operação sem o desconto; a lacuna é de leiaute, não de cálculo.
