# Runbook

## Rodar

```bash
python -m coortes relatorio     # gráficos, lista do CRM e docs/resultados.md
pytest -q                       # 24 testes; falham se uma saída versionada ficar velha
python experimentos/teste_cego.py 42 1 2 3 4 5 6 7 8 9 10   # cerca de 10 min
python experimentos/cauda_ltv.py 42 1 2                     # cerca de 4 min
```

## Um teste falhou

| Teste | O que quer dizer |
| --- | --- |
| `test_lista_do_crm_versionada_e_atual` ou `test_resultados_md_versionado_e_atual` | o código mudou e a saída versionada não: rode `python -m coortes relatorio` e confira o diff antes do commit |
| `test_sql_..._igual_ao_pandas` | o SQL e o pandas divergiram; o número certo é o que segue a definição em `docs/resultados.md` |
| `test_sinal_de_risco_vale_em_clientes_nunca_vistos` | o teste cego foi rodado de novo e mudou; releia `resultados/teste_cego.csv` antes de mexer na regra |

## Carregar a lista no CRM

`entregas/segmentos_para_o_crm.csv` usa `ID_NovaTech__c`, o id externo das contas do projeto 02. Carregar num campo
de segmento com `sf data upsert bulk` muda a org: só com a aprovação de quem cuida do CRM.

## Antes de usar um número para decidir

- **LTV:** de receita, sem margem, com horizonte de 10 anos. Erra −8% contra a verdade do gerador.
- **Sinal de risco:** 1,6 vez mais cancelamento em média; num ano isolado pode não aparecer. Não troque a regra por
  causa de um ano.
- **RFM:** serve para escolher quem recebe oferta de expansão, não para prever quem sai.
