# Resultados

Gerado por `python -m coortes relatorio` em 10/12/2026, com os dados do gerador v1.1.0.

## Retenção

| Mês | Coortes | Clientes | Receita |
| ---: | ---: | ---: | ---: |
| 1 | 44 | 96,9% | 96,7% |
| 3 | 42 | 89,9% | 88,5% |
| 6 | 39 | 82,0% | 83,6% |
| 12 | 33 | 72,7% | 78,1% |
| 18 | 27 | 65,4% | 72,5% |
| 24 | 21 | 55,7% | 64,1% |

Retenção de clientes no mês 12, por ano da coorte: 2023: 74,4%, 2024: 66,7%, 2025: 77,5%.

## LTV

| | Meses de receita | LTV |
| --- | ---: | ---: |
| Curva de receita (com expansão) | 50,3 | R$ 109.634 |
| Fórmula ARPA ÷ churn (churn constante, sem expansão) | 47,7 | R$ 103.856 |

MRR médio de entrada: R$ 2.178,71. Clientes ficam 40,5 meses em média pela curva, nos primeiros 10 anos; a receita dura mais porque quem fica compra mais módulos.

A cauda para em 10 anos: em bases de 14 anos do gerador, a perda mensal de receita dobra depois do mês 96 (de 1,3% para 2,7%), quando o cliente já tem todos os módulos. Até o infinito, a cauda superestimava 17% ([`experimentos/cauda_ltv.py`](../experimentos/cauda_ltv.py)).

Sensibilidade: a cauda (depois do fim da janela) muda com a janela usada para estimar a perda mensal. A escolhida é a mais baixa, e a fórmula fica abaixo de todas.

| Janela da cauda | Coortes no fim | Meses de receita | LTV |
| --- | ---: | ---: | ---: |
| meses 6 a 18 | 27 | 58,1 | R$ 126.615 |
| meses 12 a 24 | 21 | 50,3 | R$ 109.634 |
| meses 12 a 30 | 15 | 52,7 | R$ 114.844 |
| meses 18 a 30 | 15 | 51,5 | R$ 112.184 |

## Segmentos em 30/11/2026

| Segmento | Clientes | MRR | Parte do MRR | Time | Ação |
| --- | ---: | ---: | ---: | --- | --- |
| Em risco | 128 | R$ 314.338 | 33,9% | Customer Success | ligação do CS em até 7 dias: revisar os chamados abertos e a cobrança em atraso; plano de sucesso com dono e data |
| Campeões | 12 | R$ 47.216 | 5,1% | Vendas (expansão) | pedir indicação e estudo de caso; oferecer o próximo módulo com desconto de volume |
| Leais | 73 | R$ 263.733 | 28,4% | Vendas (expansão) | revisão de conta trimestral; mostrar o módulo que falta no pacote |
| Promissores | 82 | R$ 183.257 | 19,7% | Customer Success | onboarding guiado nos 90 dias e meta de uso; checar adoção no dia 30 |
| Hibernando | 95 | R$ 120.034 | 12,9% | Marketing | nutrição por e-mail com casos do mesmo setor; convite para webinar |
| Perdidos | 172 | R$ 0 | 0,0% | Marketing | pesquisa de saída e campanha de reconquista depois de 6 meses, só para quem saiu sem chamado crítico em aberto |

## Escolha da regra de risco (corte de 30/11/2024)

Cinco regras com chamados e atrasos nos 6 meses antes do corte. Critério: a maior razão entre a taxa de cancelamento de quem tem o sinal e a de quem não tem, marcando no máximo metade da base.

| Regra | Marca | Com sinal | Sem sinal | Razão | Captura |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2+ chamados ou 1 atraso | 45,1% | 28,8% | 18,0% | 1,60x | 56,8% |
| 3+ chamados ou 1 atraso (escolhida) | 30,2% | 34,7% | 17,7% | 1,96x | 45,9% |
| 2+ chamados e 1 atraso | 9,9% | 37,5% | 21,2% | 1,77x | 16,2% |
| 4+ chamados ou 2 atrasos | 9,3% | 33,3% | 21,8% | 1,53x | 13,5% |
| 2 de 3 sinais (2+ chamados, 4+ chamados, 1 atraso) | 13,0% | 38,1% | 20,6% | 1,85x | 21,6% |

## Teste: quem cancelou nos 12 meses seguintes

p-valor: teste z de duas proporções do grupo contra todos os outros clientes do corte. Abaixo de 0,05, a diferença dificilmente é acaso. Para o sinal de risco o p-valor é otimista: os dois cortes e as regras candidatas foram vistos juntos na exploração, e ele não desconta essa escolha.

Corte em 30/11/2024 (critério de escolha da regra):

| Grupo | Clientes | Cancelaram | Taxa | p-valor |
| --- | ---: | ---: | ---: | ---: |
| Alto valor parado | 22 | 3 | 13,6% | 0,269 |
| Campeões | 6 | 0 | 0,0% | 0,174 |
| Hibernando | 66 | 15 | 22,7% | 0,977 |
| Leais | 23 | 6 | 26,1% | 0,689 |
| Promissores | 45 | 13 | 28,9% | 0,255 |
| Com sinal de risco | 49 | 17 | 34,7% | 0,018 |
| Sem sinal de risco | 113 | 20 | 17,7% | 0,018 |
| Todos | 162 | 37 | 22,8% |  |

Corte em 30/11/2025 (mesma regra; não é teste cego):

| Grupo | Clientes | Cancelaram | Taxa | p-valor |
| --- | ---: | ---: | ---: | ---: |
| Alto valor parado | 26 | 3 | 11,5% | 0,490 |
| Campeões | 21 | 3 | 14,3% | 0,796 |
| Hibernando | 112 | 18 | 16,1% | 0,937 |
| Leais | 39 | 6 | 15,4% | 0,870 |
| Promissores | 60 | 12 | 20,0% | 0,373 |
| Com sinal de risco | 92 | 21 | 22,8% | 0,034 |
| Sem sinal de risco | 166 | 21 | 12,7% | 0,034 |
| Todos | 258 | 42 | 16,3% |  |

