# Resultados

Gerado por `python -m coortes relatorio` em 02/12/2026, com os dados do gerador v1.1.0.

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
| Curva de receita (com expansão) | 58,3 | R$ 126.950 |
| Fórmula ARPA ÷ churn (churn constante, sem expansão) | 47,7 | R$ 103.856 |

MRR médio de entrada: R$ 2.178,71. Clientes ficam 43,4 meses em média pela curva; a receita dura mais porque quem fica compra mais módulos.

## Segmentos em 30/11/2026

| Segmento | Clientes | MRR | Parte do MRR | Time | Ação |
| --- | ---: | ---: | ---: | --- | --- |
| Em risco | 128 | R$ 314.338 | 33,9% | Customer Success | ligação do CS em até 7 dias: revisar os chamados abertos e a cobrança em atraso; plano de sucesso com dono e data |
| Campeões | 12 | R$ 47.216 | 5,1% | Vendas (expansão) | pedir indicação e estudo de caso; oferecer o próximo módulo com desconto de volume |
| Leais | 73 | R$ 263.733 | 28,4% | Vendas (expansão) | revisão de conta trimestral; mostrar o módulo que falta no pacote |
| Promissores | 82 | R$ 183.257 | 19,7% | Customer Success | onboarding guiado nos 90 dias e meta de uso; checar adoção no dia 30 |
| Hibernando | 95 | R$ 120.034 | 12,9% | Marketing | nutrição por e-mail com casos do mesmo setor; convite para webinar |
| Perdidos | 172 | R$ 0 | 0,0% | Marketing | pesquisa de saída e campanha de reconquista depois de 6 meses, só para quem saiu sem chamado crítico em aberto |

## Teste: quem cancelou nos 12 meses seguintes

Corte em 30/11/2024 (a regra de risco foi escolhida aqui):

| Grupo | Clientes | Cancelaram | Taxa |
| --- | ---: | ---: | ---: |
| Alto valor parado | 22 | 3 | 13,6% |
| Campeões | 6 | 0 | 0,0% |
| Hibernando | 66 | 15 | 22,7% |
| Leais | 23 | 6 | 26,1% |
| Promissores | 45 | 13 | 28,9% |
| Com sinal de risco | 49 | 17 | 34,7% |
| Sem sinal de risco | 113 | 20 | 17,7% |
| Todos | 162 | 37 | 22,8% |

Corte em 30/11/2025 (confirmação, sem mexer na regra):

| Grupo | Clientes | Cancelaram | Taxa |
| --- | ---: | ---: | ---: |
| Alto valor parado | 26 | 3 | 11,5% |
| Campeões | 21 | 3 | 14,3% |
| Hibernando | 112 | 18 | 16,1% |
| Leais | 39 | 6 | 15,4% |
| Promissores | 60 | 12 | 20,0% |
| Com sinal de risco | 92 | 21 | 22,8% |
| Sem sinal de risco | 166 | 21 | 12,7% |
| Todos | 258 | 42 | 16,3% |

