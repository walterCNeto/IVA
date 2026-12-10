# Lacunas da calculadora x ROADMAP.md (regime regular)

Gerado por `scripts/gerar_lacunas_md.py` a partir de `cenarios/nao_financeiras/lacunas_roadmap.json` e da resposta gravada em `tests/fixtures/lacunas_roadmap.json` (fato gerador 2027-05-18, SP). Os itens que falham foram mantidos: a falha é o resultado esperado.

| # | Operação | NCM/NBS | cClassTrib | Estado | Erro | Item do roadmap |
|---|---|---|---|---|---|---|
| 1 | Gasolina A (monofásica) | 27101259 | 620001 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 2 | Óleo diesel (monofásico) | 27101921 | 620002 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 3 | GLP (monofásico, cobrado anteriormente) | 27111910 | 620006 | NAO_IMPLEMENTADO | CAL-007 | Médio/Longo 2027: evolução da tributação monofásica de combustíveis |
| 4 | ZFM: venda de bem industrializado de fora da ZFM para a ZFM | 85287200 | 200022 | INCONSISTENCIA_ENTRADA | REG-009 | Release 16: evolução do tratamento das operações da ZFM |
| 5 | ZFM: crédito presumido de IBS nos fornecimentos a partir da ZFM | 85011019 | 810001 | NAO_IMPLEMENTADO | CAL-007 | Release 16: ZFM; 2027: tratamentos específicos de créditos presumidos |
| 6 | ZFM: importação por indústria incentivada (suspensão) | 85011019 | 550019 | INCONSISTENCIA_ENTRADA | REG-009 | Release 16: evolução do tratamento das operações da ZFM |
| 7 | Regime automotivo: crédito presumido (art. 311) | 87032310 | 000003 | INCONSISTENCIA_ENTRADA | REG-013 | 2027: créditos presumidos; Release 16: regras do Imposto Seletivo |
| 8 | Aquisição de bem móvel com crédito presumido sob condição de revenda | 84713012 | 410017 | CALCULO_SIMULADO | - | 2027: ampliação dos tratamentos de créditos presumidos |
| 9 | Operações com bens imóveis (redução de 50%) | 110022000 | 200046 | CALCULO_SIMULADO | - | 2027: tratamentos específicos de operações com bens imóveis |
| 10 | Locação de imóvel com alíquota sobre a receita bruta | 110021000 | 221001 | CALCULO_SIMULADO | - | 2027: tratamentos específicos de operações com bens imóveis |
| 11 | Incorporação imobiliária em regime especial (alíquota fixa) | 101011200 | 221002 | NAO_IMPLEMENTADO | CAL-007 | 2027: tratamentos específicos de operações com bens imóveis |
| 12 | Venda no varejo com cashback em desconto (sem cClassTrib nem campo próprio) | 19059090 | 000001 | CALCULO_SIMULADO | - | Release 16: cashback na modalidade de desconto na operação |

Códigos de erro: `CAL-007` classificação em desenvolvimento; `REG-009` grupo de tributação regular não informado; `REG-013` dados do Imposto Seletivo não informados.

Observações:
- `CALCULO_SIMULADO` não significa cobertura completa do item do roadmap: o cálculo roda, mas o tratamento específico pode não estar implementado.
- Itens 4 e 6 (`REG-009`) exigem grupo de tributação regular que este cenário não informa; indicam que a ZFM depende de dados adicionais, não necessariamente de um tratamento ausente.
- Item 7 (`REG-013`): o NCM de veículo é sujeito ao Imposto Seletivo, cujo cálculo também consta como pendente na Release 16.
- Item 12: o cashback não tem `cClassTrib` nem campo no leiaute, então o item apenas mostra a operação sem o desconto; a lacuna é de modelagem, não de erro.
