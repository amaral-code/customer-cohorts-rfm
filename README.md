# Coortes, retenção e RFM · NovaTech

[![CI](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/customer-cohorts-rfm)](https://github.com/amaral-code/customer-cohorts-rfm/releases)

[English](README.en.md)

Coortes, retenção, LTV e segmentação dos 562 clientes da NovaTech, uma SaaS B2B fictícia, com uma ação de CRM por segmento e um sinal de risco confirmado às cegas em 10 bases novas. Cada cálculo existe em SQL e em pandas, e os testes provam que dão o mesmo número. É o projeto 12 da série e usa o [gerador](https://github.com/amaral-code/novatech-data-generator) (01, v1.1.0).

![Retenção por coorte](imagens/1-mapa-de-coortes.png)

## Como explicar em 1 minuto

1. **Problema:** o CRM tratava todo cliente igual. Ninguém sabia quanto um cliente vale nem quem vai sair antes que saia.
2. **Decisão:** coortes e LTV pela curva de receita; RFM para valor; uma regra simples de saúde (chamados e atrasos) para risco, testada antes de usar. Alternativas e custo em [docs/decisoes.md](docs/decisoes.md).
3. **Engenharia:** SQL (SQLite) e pandas com teste de igualdade; teste em 2 cortes passados; a lista dos 562 clientes com segmento, time e ação, pronta para o Salesforce.
4. **Prova:** o sinal de risco foi testado às cegas em 10 bases novas do gerador: quem tem o sinal cancela 1,6 vez mais (26,6% contra 16,9%). O RFM clássico não separou ninguém em nenhum dos 20 testes.
5. **O que deu errado:** o LTV estendia a perda dos primeiros anos até o infinito. Em bases de 14 anos, a perda dobra depois do sexto ano, e o LTV estava 17% alto. Com horizonte de 10 anos, caiu de R$ 126.950 para R$ 109.634.

## Onde ele entra

```mermaid
flowchart LR
    G["01 gerador"] --> D["5 tabelas<br/>pandas e SQLite"]
    D --> C["coortes, curva e LTV"]
    D --> S["RFM + sinal de risco"]
    S --> L["lista de 562 clientes<br/>segmento, time e ação"]
    L -.->|"sf data upsert"| CRM["02 CRM de vendas"]
    G -.->|"10 bases novas"| T["teste cego"]
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Dados | gerador do projeto 01, v1.1.0 | memória e SQLite | mesmos dados em qualquer máquina |
| Cálculos | SQL (`sql/`) e pandas (`coortes/`) | local e CI | o mesmo número pelos dois caminhos |
| Gráficos | seaborn | local e release | 4 imagens versionadas |
| Lista do CRM | CSV com o id externo do projeto 02 | `entregas/` | carga com `sf data upsert bulk`, decidida por alguém |
| Teste cego | `experimentos/teste_cego.py` | local, cerca de 10 min | 10 bases que ninguém viu |
| Cauda do LTV | `experimentos/cauda_ltv.py` | local, cerca de 4 min | 3 bases de 14 anos |

## Problema

O CRM tratava todo cliente igual: a mesma régua de e-mail, a mesma ligação de renovação. Ninguém sabia quanto tempo um cliente fica, quanto ele vale de verdade, nem quais clientes vão sair antes que saiam.

## Solução

| Pergunta | Como | Onde |
| --- | --- | --- |
| Quanto cada safra de clientes retém? | coorte = mês da primeira fatura; 45 coortes, 562 clientes, retenção de clientes e de receita mês a mês | `sql/01_coortes.sql`, `coortes/retencao.py` |
| Quanto vale um cliente novo? | curva média das coortes até o mês 24 e cauda com a perda média dos meses 12 a 24, até 10 anos | `sql/02_curva_de_retencao.sql` |
| Quem é quem na base? | RFM: R = dias desde a última compra (novo negócio ou expansão), F = quantas compras, M = MRR | `sql/03_rfm.sql`, `coortes/rfm.py` |
| Quem vai sair? | sinais de saúde nos 6 meses antes: chamados e faturas pagas com atraso | o mesmo `03_rfm.sql` |
| O que o CRM faz? | segmento, time dono e ação para cada um dos 562 clientes | [`entregas/segmentos_para_o_crm.csv`](entregas/segmentos_para_o_crm.csv) |

**Por que a compra é o negócio ganho, e não a fatura:** numa assinatura, todo cliente ativo recebe uma fatura por mês, então recência e frequência de fatura não separam ninguém.

**Teste antes de usar:** os segmentos foram calculados em 30/11/2024 e em 30/11/2025, e comparados com quem cancelou nos 12 meses seguintes. A regra de risco é a de maior razão no corte de 2024. **Não foi um teste cego:** na exploração, os dois cortes e as regras candidatas foram vistos juntos, então o de 2025 mostra que o padrão se repete, mas não é uma confirmação independente.

## Resultado

**Retenção.** Depois de 12 meses continuam **72,7% dos clientes** e **78,1% da receita**; depois de 24, 55,7% e 64,1%. A receita retém mais porque quem fica compra mais módulos. As coortes de **2024 retiveram 66,7%** no mês 12, contra 74,4% das de 2023 e 77,5% das de 2025.

![Curva de retenção](imagens/2-curva-de-retencao.png)

**LTV.** Pela curva de receita, em 10 anos, um cliente novo rende **R$ 109.634** (MRR de entrada de R$ 2.179 por 50,3 meses). A fórmula de uma linha, ARPA ÷ churn, dá R$ 103.856, 5% abaixo. Depois do mês 24 a curva é estimada; com outras janelas, o LTV vai de R$ 110 mil a R$ 127 mil, e a janela usada é a mais conservadora. O horizonte de 10 anos veio de um teste: em bases de 14 anos, a perda mensal de receita dobra depois do mês 96 (de 1,3% para 2,7%), quando o cliente já tem todos os módulos, e a cauda até o infinito superestimava 17%.

**O RFM clássico não previu o churn.** O segmento "em risco" do RFM (alto valor, sem compra há muito tempo) não cancelou mais que a média em nenhum dos dois testes (13,6% e 11,5%, contra 22,8% e 16,3%), e nenhum segmento do RFM se afastou da média além do acaso (p-valor entre 0,17 e 0,98). Numa assinatura, ficar sem comprar não é sinal de saída. O que previu foi a saúde do cliente: **3 ou mais chamados ou 1 fatura atrasada em 6 meses**, com diferença nos dois cortes (p-valor 0,018 e 0,034). Esses p-valores são otimistas: não descontam a escolha entre várias regras nem o fato de 2025 já ter sido visto. Por isso a regra foi testada também às cegas (abaixo). A regra foi a melhor de 5 comparadas em 2024; as 5 estão em [`docs/resultados.md`](docs/resultados.md).

| Teste de 2025 (12 meses depois) | Clientes | Cancelaram | p-valor |
| --- | ---: | ---: | ---: |
| Com sinal de risco | 92 | **22,8%** | 0,034 |
| Sem sinal de risco | 166 | 12,7% | 0,034 |
| "Em risco" do RFM clássico | 26 | 11,5% | 0,490 |
| Todos | 258 | 16,3% | |

Com 36% da base, o grupo com sinal concentrou **metade dos cancelamentos** (21 de 42).

**Teste cego.** O gerador cria bases novas de clientes pelo mesmo processo. A regra, escolhida na seed 42, foi aplicada sem mudança em 10 bases que ninguém tinha visto, nos dois cortes ([experimento](experimentos/teste_cego.py), [resultado](resultados/teste_cego.csv)):

| 20 testes cegos (10 bases × 2 cortes) | Cancelaram, marcados | Cancelaram, resto | Razão | Testes com o grupo acima | p < 0,05 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sinal de risco | 26,6% | 16,9% | 1,6x | 17 de 20 | 9 de 20 |
| "Em risco" do RFM clássico | 20,8% | 20,3% | 1,0x | 9 de 20 | 0 de 20 |

O sinal é real, e um pouco menor que na seed 42 (1,8x). Mas um teste de um ano, com 250 clientes, só passa de p 0,05 em 9 de 20: um ano sem diferença significativa não quer dizer que o sinal parou de funcionar.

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

1. **Começar pelos 128 em risco**, que somam R$ 314 mil de MRR (34% da receita). No teste cego, esse sinal deu 1,6 vez mais cancelamento. A lista do CRM já vem com eles primeiro, do maior MRR para o menor, para o CS começar pelas contas que mais pesam.
2. **Não usar o "em risco" do RFM** para a régua de retenção de assinatura: no teste, ele não separou quem saiu de quem ficou. Recência de compra serve para escolher quem recebe oferta de **expansão** (campeões e leais).
3. **Investigar as coortes de 2024**: retiveram 7,7 pontos a menos no mês 12 que as de 2023. Cruzar com canal, plano e time de onboarding daquele ano antes de repetir a mesma origem de clientes.

Todos os números estão em [`docs/resultados.md`](docs/resultados.md), gerado pelo código.

## Falhas e achados

| O que aconteceu | Como apareceu | O que mudou |
| --- | --- | --- |
| LTV 17% alto: a cauda estendia a perda dos primeiros anos até o infinito | 3 bases de 14 anos do gerador, 10/12; teste xfail antes do conserto | horizonte de 10 anos; LTV de R$ 126.950 para R$ 109.634 |
| O teste do sinal de risco não era cego | já declarado no README; 10 bases novas, 10/12 | confirmado às cegas: 1,6x, e não 1,8x |
| RFM clássico e regra de risco escolhidos entre candidatas na mesma base | v1.1.0: p-valores e as 5 regras comparadas | o teste cego prende o resultado (`test_sinal_de_risco_vale_em_clientes_nunca_vistos`) |

## Limites

- **Dados sintéticos.** O teste cego e o teste da cauda só existem porque o gerador cria bases novas; em dado real, o equivalente é esperar.
- **LTV de receita, sem margem**, com horizonte de 10 anos; erra −8% contra a verdade das bases longas.
- **A regra de risco ignora CSAT e avaliações**, que no gerador também seguem a saúde do cliente. Com 162 clientes no corte de 2024, não deu para escolher uma regra com CSAT sem escolher ruído.
- **A lista não foi carregada no CRM.** Carregar muda a org e precisa de quem cuida dela.

## Como usar

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m coortes relatorio          # gráficos, lista do CRM e docs/resultados.md
python -m coortes banco              # saida/novatech.db, para rodar sql/ no SQLite
pytest -q                            # 24 testes: SQL igual ao pandas, saídas atualizadas e o teste cego
python experimentos/teste_cego.py 42 1 2 3 4 5 6 7 8 9 10   # cerca de 10 min
python experimentos/cauda_ltv.py 42 1 2                     # cerca de 4 min
```

A lista do CRM usa o id externo `ID_NovaTech__c` das contas do [CRM de vendas](https://github.com/amaral-code/crm-sales-cloud-b2b) (projeto 02), então pode ser carregada com `sf data upsert bulk` num campo de segmento.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | lint com ruff; testes (SQL igual ao pandas) e o relatório completo |
| Release (`release.yml`) | tag `v*` | roda os testes de novo, gera a lista do CRM, o relatório e os gráficos e publica a release sozinho |
| Dependabot | todo mês | pull request para atualizar actions e dependências; o CI decide se entra |

Nova versão: `git tag vX.Y.Z && git push origin vX.Y.Z`. O que fazer quando algo falha: [docs/runbook.md](docs/runbook.md).

## Estrutura

```
sql/                    coortes, curva de retenção e RFM com sinais de risco (SQLite)
coortes/                dados, retenção e LTV, RFM e segmentos, gráficos (pandas, seaborn)
entregas/               segmentos_para_o_crm.csv: os 562 clientes com segmento, time e ação
docs/resultados.md      todos os números, gerado por python -m coortes relatorio
docs/decisoes.md        alternativas, custo e desvios; docs/runbook.md
experimentos/           teste cego e cauda do LTV; resultados/ com os números
imagens/                os 4 gráficos
tests/                  SQL contra pandas, números do README e saídas versionadas
```

## Licença

MIT
