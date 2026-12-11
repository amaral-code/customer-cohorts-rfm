"""Coortes por mês de entrada, curva de retenção e LTV estimado pela curva.

Coorte: mês da primeira fatura (igual ao mês da primeira assinatura em todos os 562 clientes).
Mês k: k meses depois da entrada. Um cliente ativo tem uma fatura por mês.
"""
import pandas as pd

ULTIMO_MES = pd.Period("2026-11", "M")  # o gerador vai até 30/11/2026
# a cauda da curva usa a perda mensal média dos meses 12 a 24: depois do mês 24 restam
# menos de 21 coortes, e no mês 36 só 9, poucas para a curva andar sozinha
INICIO_CAUDA, FIM_CURVA = 12, 24
# a cauda para em 10 anos: em bases de 14 anos do gerador, a perda de receita passa de 1,3% ao mês (meses 12 a 24)
# para 2,7% (96 a 150), quando o cliente já tem todos os módulos. Até o infinito, a cauda superestimava 17%;
# até 10 anos, erra -8% (experimentos/cauda_ltv.py)
HORIZONTE_MESES = 120


def _faturas(d: dict) -> pd.DataFrame:
    f = d["invoices"].assign(mes=lambda x: x["invoice_date"].dt.to_period("M"))
    coorte = f.groupby("account_id")["mes"].min().rename("coorte")
    f = f.join(coorte, on="account_id")
    f["k"] = (f["mes"] - f["coorte"]).map(lambda p: p.n)
    return f


def matrizes(d: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """(retenção de clientes, retenção de receita, tamanho da coorte). Linha: coorte; coluna: mês k."""
    f = _faturas(d)
    tamanho = f.groupby("coorte")["account_id"].nunique()
    vivos = f.groupby(["coorte", "k"])["account_id"].nunique().unstack()
    receita = f.groupby(["coorte", "k"])["amount"].sum().unstack()
    return vivos.div(tamanho, axis=0), receita.div(receita[0], axis=0), tamanho


def curva(d: dict) -> pd.DataFrame:
    """Retenção média no mês k, pesada pelas coortes que já chegaram ao mês k.

    Clientes: vivos ÷ tamanho das coortes observáveis. Receita: receita no mês k ÷ receita no mês 0
    das mesmas coortes (passa de 100% quando a expansão compensa as saídas).
    """
    f = _faturas(d)
    tamanho = f.groupby("coorte")["account_id"].nunique()
    vivos = f.groupby(["coorte", "k"])["account_id"].nunique().unstack().fillna(0)
    receita = f.groupby(["coorte", "k"])["amount"].sum().unstack().fillna(0)
    linhas = []
    for k in range(len(vivos.columns)):
        obs = [c for c in tamanho.index if (ULTIMO_MES - c).n >= k]
        linhas.append({"k": k, "coortes": len(obs),
                       "clientes": vivos.loc[obs, k].sum() / tamanho[obs].sum(),
                       "receita": receita.loc[obs, k].sum() / receita.loc[obs, 0].sum()})
    return pd.DataFrame(linhas).set_index("k")


def _meses(s: pd.Series, ini: int, fim: int) -> tuple[float, float]:
    """(meses esperados até o horizonte, perda mensal da cauda): curva observada até fim, depois cauda geométrica."""
    sobrevive = (s[fim] / s[ini]) ** (1 / (fim - ini))
    cauda = s[fim] * sum(sobrevive ** j for j in range(1, HORIZONTE_MESES - fim + 1))
    return s.loc[:fim].sum() + cauda, 1 - sobrevive


def ltv(d: dict) -> dict:
    """LTV de receita de um cliente novo: MRR de entrada × meses de receita esperados pela curva.

    Até o mês 24 a curva observada; depois, cauda geométrica com a perda mensal média dos meses
    12 a 24 (clientes e receita, cada um com a sua), até o mês 120.
    """
    c = curva(d)
    f = _faturas(d)
    mrr_entrada = f[f["k"] == 0]["amount"].mean()
    out = {"mrr_entrada": mrr_entrada}
    for nome in ("clientes", "receita"):
        s = c[nome]
        meses, perda = _meses(s, INICIO_CAUDA, FIM_CURVA)
        out[f"perda_mensal_{nome}"] = perda
        out[f"meses_{nome}"] = meses
    # LTV pela curva de receita: já conta a expansão e as saídas
    out["ltv_curva"] = mrr_entrada * out["meses_receita"]
    # a fórmula de uma linha (projeto 11): ARPA ÷ churn mensal, com churn constante desde o primeiro mês
    meses_formula = 1 / _churn_medio(d)
    out["meses_formula"] = meses_formula
    out["ltv_formula"] = mrr_entrada * meses_formula
    return out


def sensibilidade_ltv(d: dict, janelas=((6, 18), (12, 24), (12, 30), (18, 30))) -> pd.DataFrame:
    """LTV de receita com a cauda estimada em outras janelas. A escolhida (12 a 24) é a mais baixa."""
    c = curva(d)
    s = c["receita"]
    mrr = ltv(d)["mrr_entrada"]
    linhas = []
    for ini, fim in janelas:
        meses, _ = _meses(s, ini, fim)
        linhas.append({"janela": f"meses {ini} a {fim}", "coortes_no_fim": int(c.loc[fim, "coortes"]),
                       "meses": meses, "ltv": mrr * meses})
    return pd.DataFrame(linhas).set_index("janela")


def _churn_medio(d: dict) -> float:
    """Saídas ÷ clientes-mês no período inteiro (definição do projeto 01): 172 ÷ 8.199."""
    s = d["subscriptions"].groupby("account_id")["status"].apply(lambda x: (x == "ativa").sum())
    return (s == 0).sum() / len(d["invoices"])


def retencao_por_ano(d: dict, k: int = 12) -> pd.Series:
    """Retenção de clientes no mês k para as coortes de cada ano que já chegaram a ele."""
    logo, _, tamanho = matrizes(d)
    vivos = (logo[k] * tamanho).dropna()
    ano = vivos.index.year
    return (vivos.groupby(ano).sum() / tamanho[vivos.index].groupby(ano).sum()).rename(f"retencao_{k}")
