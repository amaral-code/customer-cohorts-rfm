# Decisões

## O que foi decidido

| Decisão | Motivo |
| --- | --- |
| Coorte = mês da primeira fatura | é quando o cliente passa a pagar; igual ao mês da primeira assinatura nos 562 clientes |
| Cada cálculo em SQL e em pandas, com teste de igualdade | o analista que só lê SQL confere o mesmo número |
| Compra = negócio ganho (novo ou expansão), e não fatura | numa assinatura, todo cliente ativo recebe uma fatura por mês: recência e frequência de fatura não separam ninguém |
| Sinal de risco (3+ chamados ou 1 atraso em 6 meses) na frente do segmento de valor | o RFM clássico não previu cancelamento; a saúde do cliente previu |
| **LTV com cauda até 10 anos** (desvio 1) | depois do mês 96 a perda dobra, e a cauda até o infinito superestimava 17% |
| **Teste cego em bases novas do gerador** (desvio 2) | a regra foi escolhida e testada na mesma base |

## Alternativas e custo

| Pergunta | Escolhido | Alternativas | O que custou a escolha |
| --- | --- | --- | --- |
| LTV | curva observada até o mês 24 + cauda geométrica até 10 anos | ARPA ÷ churn (projeto 11); cauda até o infinito (como era); modelo de sobrevivência (Kaplan-Meier, BG/NBD); cauda em duas fases | Erra −8% contra a verdade das bases longas, do lado conservador. A cauda em duas fases acertaria mais, mas precisaria de anos de dado real para estimar a segunda fase |
| Quem vai sair | regra simples de saúde, escolhida entre 5 | modelo de churn (projeto 15); CSAT e avaliações; pontuação | Uma regra que o CS entende e aplica sem modelo. Deixa de fora o CSAT, que no gerador também segue a saúde: na seed 42, com 162 clientes, as regras com CSAT marcaram 60% a 80% da base, e escolher entre elas seria escolher ruído |
| Segmentos de valor | RFM em tercis | k-means; quintis | Tercis com 562 clientes deixam grupos de tamanho útil; é o mais fácil de explicar |
| Validação | teste em 2 cortes + teste cego em 10 bases novas | só os 2 cortes (como era) | Só funciona porque os dados são de um gerador. Em dado real, o equivalente é esperar os 12 meses seguintes |
| Entrega | CSV com o id externo das contas do CRM | gravar direto no Salesforce | Precisa de um passo manual (`sf data upsert bulk`), mas nada muda na org sem alguém decidir |

## Desvios

1. **A cauda do LTV ia até o infinito.** O LTV estendia a perda média dos meses 12 a 24 (1,3% de receita ao mês) para
   sempre. Em 3 bases de 14 anos do gerador, a perda fica estável até o mês 72 e depois sobe: 1,7% (meses 72 a 96) e
   2,7% (96 a 150), quando o cliente já comprou todos os módulos e a expansão acaba. Contra a verdade dessas bases (66,2
   meses de receita), a cauda até o infinito dava 77,2 (+17%), e a de 10 anos dá 60,8 (−8%). O LTV caiu de R$ 126.950
   para R$ 109.634, e a faixa de sensibilidade, de R$ 127 a 166 mil para R$ 110 a 127 mil. A fórmula ARPA ÷ churn fica
   5% abaixo, e não 22%.
2. **O teste do sinal de risco não era cego, e agora é.** A regra foi escolhida na seed 42 e testada na mesma base. Em
   10 bases novas, com a regra fixa, quem tem o sinal cancelou 26,6% contra 16,9% (1,6 vez, p de 4e-16), mais em 17 de
   20 testes. A seed 42 (1,8 vez) estava acima da média. Um teste isolado de 12 meses, com 250 clientes, passa de p
   0,05 em só 9 de 20: um resultado não significativo num ano não quer dizer que o sinal sumiu. O "em risco" do RFM
   clássico ficou em 20,8% contra 20,3%, sem nenhum teste significativo.
