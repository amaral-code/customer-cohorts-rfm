"""python -m coortes relatorio   gráficos em imagens/, a lista para o CRM e docs/resultados.md
python -m coortes banco       grava o SQLite em saida/novatech.db para rodar sql/ à mão"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from . import dados, graficos
from . import retencao as R
from . import rfm as F

RAIZ = Path(__file__).resolve().parents[1]
LISTA_CRM = RAIZ / "entregas" / "segmentos_para_o_crm.csv"


def lista_crm(d: dict) -> pd.DataFrame:
    """Uma linha por cliente, com o id externo das contas no Salesforce do projeto 02 (ID_NovaTech__c)."""
    s = F.segmentos(d).reset_index()
    out = pd.DataFrame({"ID_NovaTech__c": s["account_id"], "Segmento": s["segmento"], "Time": s["time"],
                        "Acao": s["acao"], "MRR": s["mrr"].fillna(0).round(2),
                        "Chamados_6m": s["chamados_6m"].astype("Int64"), "Atrasos_6m": s["atrasos_6m"].astype("Int64"),
                        "RFM": s["rfm"]})
    ordem = {seg: i for i, seg in enumerate(F.ORDEM)}
    return out.sort_values(["Segmento", "MRR"], key=lambda c: c.map(ordem) if c.name == "Segmento" else -c)


def br(v: float, casas: int = 0) -> str:
    """Número no formato brasileiro: 1.234,5."""
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v: float) -> str:
    return br(v * 100, 1) + "%"


def resultados_md(d: dict) -> str:
    lt = R.ltv(d)
    c = R.curva(d)
    seg = F.resumo_segmentos(d)
    linhas = ["# Resultados", "",
              f"Gerado por `python -m coortes relatorio` em {date.today():%d/%m/%Y}, com os dados do gerador v1.1.0.", "",
              "## Retenção", "", "| Mês | Coortes | Clientes | Receita |", "| ---: | ---: | ---: | ---: |"]
    linhas += [f"| {k} | {int(c.loc[k, 'coortes'])} | {pct(c.loc[k, 'clientes'])} | {pct(c.loc[k, 'receita'])} |"
               for k in (1, 3, 6, 12, 18, 24)]
    ano = R.retencao_por_ano(d)
    linhas += ["", "Retenção de clientes no mês 12, por ano da coorte: " +
               ", ".join(f"{a}: {pct(v)}" for a, v in ano.items()) + ".", "",
               "## LTV", "", "| | Meses de receita | LTV |", "| --- | ---: | ---: |",
               f"| Curva de receita (com expansão) | {br(lt['meses_receita'], 1)} | R$ {br(lt['ltv_curva'])} |",
               f"| Fórmula ARPA ÷ churn (churn constante, sem expansão) | {br(lt['meses_formula'], 1)} | R$ {br(lt['ltv_formula'])} |",
               "", f"MRR médio de entrada: R$ {br(lt['mrr_entrada'], 2)}. Clientes ficam {br(lt['meses_clientes'], 1)} meses "
               f"em média pela curva, nos primeiros 10 anos; a receita dura mais porque quem fica compra mais módulos.", "",
               "A cauda para em 10 anos: em bases de 14 anos do gerador, a perda mensal de receita dobra depois do "
               "mês 96 (de 1,3% para 2,7%), quando o cliente já tem todos os módulos. Até o infinito, a cauda "
               "superestimava 17% ([`experimentos/cauda_ltv.py`](../experimentos/cauda_ltv.py)).", "",
               "Sensibilidade: a cauda (depois do fim da janela) muda com a janela usada para estimar a perda mensal. "
               "A escolhida é a mais baixa, e a fórmula fica abaixo de todas.", "",
               "| Janela da cauda | Coortes no fim | Meses de receita | LTV |", "| --- | ---: | ---: | ---: |"]
    linhas += [f"| {j} | {int(r.coortes_no_fim)} | {br(r.meses, 1)} | R$ {br(r.ltv)} |"
               for j, r in R.sensibilidade_ltv(d).iterrows()]
    linhas += ["", "## Segmentos em 30/11/2026", "", "| Segmento | Clientes | MRR | Parte do MRR | Time | Ação |",
               "| --- | ---: | ---: | ---: | --- | --- |"]
    linhas += [f"| {s} | {int(r.clientes)} | R$ {br(r.mrr)} | {pct(r.parte_do_mrr)} | {r.time} | {r.acao} |"
               for s, r in seg.iterrows()]
    linhas += ["", "## Escolha da regra de risco (corte de 30/11/2024)", "",
               "Cinco regras com chamados e atrasos nos 6 meses antes do corte. Critério: a maior razão entre a taxa de "
               "cancelamento de quem tem o sinal e a de quem não tem, marcando no máximo metade da base.", "",
               "| Regra | Marca | Com sinal | Sem sinal | Razão | Captura |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    linhas += [f"| {g}{' (escolhida)' if g == F.ESCOLHIDA else ''} | {pct(r.marca)} | {pct(r.taxa_com)} | "
               f"{pct(r.taxa_sem)} | {br(r.razao, 2)}x | {pct(r.captura)} |" for g, r in F.candidatas(d).iterrows()]
    linhas += ["", "## Teste: quem cancelou nos 12 meses seguintes", "",
               "p-valor: teste z de duas proporções do grupo contra todos os outros clientes do corte. Abaixo de 0,05, "
               "a diferença dificilmente é acaso. Para o sinal de risco o p-valor é otimista: os dois cortes e as regras candidatas "
               "foram vistos juntos na exploração, e ele não desconta essa escolha.", ""]
    for corte in ("2024-11-30", "2025-11-30"):
        t = F.tabela_do_teste(d, pd.Timestamp(corte))
        linhas += [f"Corte em {pd.Timestamp(corte):%d/%m/%Y}" + (" (critério de escolha da regra)" if corte.startswith("2024")
                   else " (mesma regra; não é teste cego)") + ":", "",
                   "| Grupo | Clientes | Cancelaram | Taxa | p-valor |", "| --- | ---: | ---: | ---: | ---: |"]
        linhas += [f"| {g} | {int(r.clientes)} | {int(r.cancelaram)} | {pct(r.taxa)} | "
                   f"{br(r.p_valor, 3) if pd.notna(r.p_valor) else ''} |" for g, r in t.iterrows()]
        linhas.append("")
    return "\n".join(linhas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m coortes", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["relatorio", "banco"])
    a = p.parse_args(argv)
    if a.comando == "banco":
        print(dados.banco(RAIZ / "saida" / "novatech.db"))
        return
    d = dados.carregar()
    for g in graficos.todos(d, RAIZ / "imagens"):
        print(g.relative_to(RAIZ).as_posix())
    LISTA_CRM.parent.mkdir(parents=True, exist_ok=True)
    lista_crm(d).to_csv(LISTA_CRM, index=False, encoding="utf-8", lineterminator="\n")
    print(LISTA_CRM.relative_to(RAIZ).as_posix())
    (RAIZ / "docs").mkdir(exist_ok=True)
    (RAIZ / "docs/resultados.md").write_text(resultados_md(d), encoding="utf-8", newline="\n")
    print("docs/resultados.md")


if __name__ == "__main__":
    main()
