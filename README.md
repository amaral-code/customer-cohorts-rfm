# Coortes, retenção e RFM · NovaTech

[English below](#english)

Análise de clientes da NovaTech, uma SaaS B2B fictícia: **coortes por mês de entrada, curva de retenção, LTV estimado pela curva e segmentação RFM**, com uma ação de CRM para cada segmento e a lista pronta para importar no Salesforce. Cada cálculo existe em SQL e em pandas, e os testes provam que os dois dão o mesmo número. É o projeto 12 da série e usa os dados do [gerador](https://github.com/amaral-code/novatech-data-generator) (01, v1.1.0).

![Retenção por coorte](imagens/1-mapa-de-coortes.png)

## Problema

O CRM tratava todo cliente igual: a mesma régua de e-mail, a mesma ligação de renovação. Ninguém sabia quanto tempo um cliente fica, quanto ele vale de verdade, nem quais clientes vão sair antes que saiam.

## Solução

| Pergunta | Como | Onde |
| --- | --- | --- |
| Quanto cada safra de clientes retém? | coorte = mês da primeira fatura; 45 coortes, 562 clientes, retenção de clientes e de receita mês a mês | `sql/01_coortes.sql`, `coortes/retencao.py` |
| Quanto vale um cliente novo? | curva média das coortes até o mês 24 e cauda com a perda média dos meses 12 a 24 | `sql/02_curva_de_retencao.sql` |
| Quem é quem na base? | RFM: R = dias desde a última compra (novo negócio ou expansão), F = quantas compras, M = MRR | `sql/03_rfm.sql`, `coortes/rfm.py` |
| Quem vai sair? | sinais de saúde nos 6 meses antes: chamados e faturas pagas com atraso | o mesmo `03_rfm.sql` |
| O que o CRM faz? | segmento, time dono e ação para cada um dos 562 clientes | [`entregas/segmentos_para_o_crm.csv`](entregas/segmentos_para_o_crm.csv) |

**Por que a compra é o negócio ganho, e não a fatura:** numa assinatura, todo cliente ativo recebe uma fatura por mês, então recência e frequência de fatura não separam ninguém.

**Teste antes de usar:** os segmentos foram calculados em 30/11/2024 e em 30/11/2025, e comparados com quem cancelou nos 12 meses seguintes. A regra de risco foi escolhida no corte de 2024 e só **confirmada** no de 2025, sem ajuste.

## Resultado

**Retenção.** Depois de 12 meses continuam **72,7% dos clientes** e **78,1% da receita**; depois de 24, 55,7% e 64,1%. A receita retém mais porque quem fica compra mais módulos. As coortes de **2024 retiveram 66,7%** no mês 12, contra 74,4% das de 2023 e 77,5% das de 2025.

![Curva de retenção](imagens/2-curva-de-retencao.png)

**LTV.** Pela curva de receita, um cliente novo rende **R$ 126.950** (MRR de entrada de R$ 2.179 por 58,3 meses). A fórmula de uma linha, ARPA ÷ churn, dá R$ 103.856: **subestima em 22%**, porque supõe churn constante e ignora a expansão.

**O RFM clássico não previu o churn.** O segmento "em risco" do RFM (alto valor, sem compra há muito tempo) cancelou **menos** que a média nos dois testes: 11,5% contra 16,3% em 2025. Numa assinatura, ficar sem comprar não é sinal de saída. O que previu foi a saúde do cliente: **3 ou mais chamados ou 1 fatura atrasada em 6 meses**.

| Teste de 2025 (12 meses depois) | Clientes | Cancelaram |
| --- | ---: | ---: |
| Com sinal de risco | 92 | **22,8%** |
| Sem sinal de risco | 166 | 12,7% |
| "Em risco" do RFM clássico | 26 | 11,5% |
| Todos | 258 | 16,3% |

Com 36% da base, o grupo com sinal concentrou **metade dos cancelamentos** (21 de 42).

![Teste do risco](imagens/4-teste-do-risco.png)

**Segmentos de hoje (30/11/2026) e a ação de cada um.** O sinal de risco passa na frente do valor: um campeão com cobrança atrasada vai para o Customer Success antes de receber oferta de expansão.

| Segmento | Clientes | MRR | Time | Ação |
| --- | ---: | ---: | --- | --- |
| **Em risco** | 128 | R$ 314.338 (34%) | Customer Success | ligação em até 7 dias: revisar chamados e cobrança; plano de sucesso com dono e data |
| Campeões | 12 | R$ 47.216 | Vendas (expansão) | pedir indicação e estudo de caso; próximo módulo com desconto de volume |
| Leais | 73 | R$ 263.733 | Vendas (expansão) | revisão de conta trimestral; mostrar o módulo que falta |
| Promissores | 82 | R$ 183.257 | Customer Success | onboarding guiado de 90 dias; checar adoção no dia 30 |
| Hibernando | 95 | R$ 120.034 | Marketing | nutrição por e-mail com casos do setor; webinar |
| Perdidos | 172 | | Marketing | pesquisa de saída; reconquista depois de 6 meses |

![Segmentos](imagens/3-segmentos.png)

**Três recomendações:**

1. **Começar pelos 128 em risco**, que somam R$ 314 mil de MRR (34% da receita). No teste, esse grupo cancelou 1,8 vez mais que o resto.
2. **Não usar o "em risco" do RFM** para a régua de retenção de assinatura: no teste, ele marcou os clientes mais fiéis. Recência de compra serve para escolher quem recebe oferta de **expansão** (campeões e leais).
3. **Investigar as coortes de 2024**: retiveram 7,7 pontos a menos no mês 12 que as de 2023. Cruzar com canal, plano e time de onboarding daquele ano antes de repetir a mesma origem de clientes.

Todos os números estão em [`docs/resultados.md`](docs/resultados.md), gerado pelo código.

## Como usar

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m coortes relatorio          # gráficos, lista do CRM e docs/resultados.md
python -m coortes banco              # saida/novatech.db, para rodar sql/ no SQLite
pytest -q                            # 17 testes: SQL igual ao pandas e saídas atualizadas
```

A lista do CRM usa o id externo `ID_NovaTech__c` das contas do [CRM de vendas](https://github.com/amaral-code/crm-sales-cloud-b2b) (projeto 02), então pode ser carregada com `sf data upsert bulk` num campo de segmento.

## Estrutura

```
sql/                    coortes, curva de retenção e RFM com sinais de risco (SQLite)
coortes/                dados, retenção e LTV, RFM e segmentos, gráficos (pandas, seaborn)
entregas/               segmentos_para_o_crm.csv: os 562 clientes com segmento, time e ação
docs/resultados.md      todos os números, gerado por python -m coortes relatorio
imagens/                os 4 gráficos
tests/                  SQL contra pandas, números do README e saídas versionadas
```

---

## English

Customer analysis for NovaTech, a fictional B2B SaaS: **monthly acquisition cohorts, retention curve, LTV estimated from the curve, and RFM segmentation**, with a CRM action per segment and a list ready to import into Salesforce. Every calculation exists in SQL and in pandas, and tests prove they match. Project 12 of a series, built on the [data generator](https://github.com/amaral-code/novatech-data-generator).

**Problem.** The CRM treated every customer the same. Nobody knew how long a customer stays, what one is really worth, or who will leave before they do.

**Solution.** Cohort = month of first invoice (45 cohorts, 562 customers); customer and revenue retention by month; LTV from the pooled curve with a geometric tail; RFM where a "purchase" is a won deal (new or expansion), since every active subscriber gets an invoice each month; health signals (support tickets and late payments in the previous 6 months). Segments were back-tested at 2024-11-30 and 2025-11-30 against who cancelled in the next 12 months; the risk rule was chosen on 2024 and only confirmed on 2025.

**Result.** 72.7% of customers and 78.1% of revenue remain after 12 months; 2024 cohorts retained only 66.7%. Curve-based LTV is **R$ 126,950**, 22% above the one-line ARPA ÷ churn formula, which ignores expansion. **Classic RFM did not predict churn**: its "at risk" segment cancelled *less* than average (11.5% vs 16.3%). The health rule (3+ tickets or 1 late invoice in 6 months) did: 22.8% vs 12.7%, half of all cancellations in 36% of the base. Today 128 customers (R$ 314k MRR, 34% of revenue) carry the signal and go to Customer Success first.

## Licença · License

MIT
