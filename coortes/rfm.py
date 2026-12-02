"""RFM dos clientes, sinais de risco e o segmento com a ação de CRM.

RFM numa assinatura: a fatura chega todo mês para todo cliente ativo, então a "compra" é o
negócio ganho (novo ou expansão).
- R: dias desde a última compra (mais recente = nota 3)
- F: quantas compras (1, 2, 3 ou mais)
- M: MRR no mês do corte
R e M em tercis entre os clientes ativos.

Risco não vem do RFM: no teste de 2025, o "em risco" clássico (alto valor, sem compra recente)
não cancelou mais que a média, e nenhum segmento do RFM se afastou do acaso. Vem de sinais de saúde nos 6 meses antes do corte, numa regra
que é a de maior razão no corte de 2024 e se repete no de 2025. Não é teste cego: os dois cortes
foram vistos juntos na exploração, então os p-valores são otimistas.
"""
import math

import numpy as np
import pandas as pd

CORTE = pd.Timestamp("2026-11-30")
JANELA_SINAIS = pd.Timedelta(days=180)
LIMITE_CHAMADOS, LIMITE_ATRASOS = 3, 1

ACOES = {
    "Em risco": ("Customer Success", "ligação do CS em até 7 dias: revisar os chamados abertos e a cobrança em atraso; "
                                     "plano de sucesso com dono e data"),
    "Campeões": ("Vendas (expansão)", "pedir indicação e estudo de caso; oferecer o próximo módulo com desconto de volume"),
    "Leais": ("Vendas (expansão)", "revisão de conta trimestral; mostrar o módulo que falta no pacote"),
    "Promissores": ("Customer Success", "onboarding guiado nos 90 dias e meta de uso; checar adoção no dia 30"),
    "Hibernando": ("Marketing", "nutrição por e-mail com casos do mesmo setor; convite para webinar"),
    "Perdidos": ("Marketing", "pesquisa de saída e campanha de reconquista depois de 6 meses, só para quem saiu sem "
                              "chamado crítico em aberto"),
}
ORDEM = list(ACOES)


def _tercil(s: pd.Series) -> pd.Series:
    return pd.qcut(s.rank(method="first"), 3, labels=[1, 2, 3]).astype(int)


def rfm(d: dict, corte: pd.Timestamp = CORTE) -> pd.DataFrame:
    """Uma linha por cliente ativo no mês do corte, com R, F, M, as notas e os sinais de risco."""
    mes = corte.to_period("M")
    f = d["invoices"]
    ativos = f[f["invoice_date"].dt.to_period("M") == mes].groupby("account_id")["amount"].sum().rename("mrr")
    o = d["opportunities"]
    ganhas = o[(o["stage"] == "Fechada Ganha") & (o["closed_date"] <= corte)]
    df = ativos.to_frame()
    df["dias_desde_compra"] = (corte - ganhas.groupby("account_id")["closed_date"].max()).dt.days
    df["compras"] = ganhas.groupby("account_id").size()
    df["nota_r"] = _tercil(-df["dias_desde_compra"])
    df["nota_f"] = df["compras"].clip(upper=3).astype(int)
    df["nota_m"] = _tercil(df["mrr"])
    df["rfm"] = df["nota_r"].astype(str) + df["nota_f"].astype(str) + df["nota_m"].astype(str)

    t = d["tickets"]
    t = t[(t["opened_at"] <= corte + pd.Timedelta(days=1)) & (t["opened_at"] > corte - JANELA_SINAIS)]
    df["chamados_6m"] = t.groupby("account_id").size().reindex(df.index).fillna(0).astype(int)
    fj = f[(f["invoice_date"] <= corte) & (f["invoice_date"] > corte - JANELA_SINAIS)]
    df["atrasos_6m"] = (fj["status"] == "paga_com_atraso").groupby(fj["account_id"]).sum().reindex(df.index).fillna(0).astype(int)
    df["sinal_de_risco"] = (df["chamados_6m"] >= LIMITE_CHAMADOS) | (df["atrasos_6m"] >= LIMITE_ATRASOS)
    df["segmento_rfm"] = segmento_rfm(df)
    return df


def segmento_rfm(df: pd.DataFrame) -> pd.Series:
    """Segmento de valor só pelas notas. 'Alto valor parado' é o 'em risco' clássico do RFM."""
    soma = df["nota_r"] + df["nota_f"] + df["nota_m"]
    return pd.Series(np.select(
        [soma >= 8, (df["nota_m"] == 3) & (df["nota_r"] == 1), (df["nota_r"] == 3) & (df["nota_f"] == 1), soma >= 6],
        ["Campeões", "Alto valor parado", "Promissores", "Leais"], "Hibernando"), index=df.index)


def segmentos(d: dict, corte: pd.Timestamp = CORTE) -> pd.DataFrame:
    """Todos os clientes, ativos e perdidos, com o segmento final, o time e a ação de CRM.

    O sinal de risco passa na frente do valor: um campeão com cobrança atrasada vai para o CS
    antes de receber oferta de expansão. 'Alto valor parado' sem sinal vira Leais: no teste ele
    não cancelou mais que a média, então a ação é de expansão.
    """
    ativos = rfm(d, corte)
    final = ativos["segmento_rfm"].replace({"Alto valor parado": "Leais"})
    ativos["segmento"] = final.where(~ativos["sinal_de_risco"], "Em risco")
    s = d["subscriptions"]
    clientes = s.groupby("account_id").agg(fim=("end_date", "max"))
    perdidos = clientes.index.difference(ativos.index)
    out = pd.concat([ativos, pd.DataFrame({"segmento": "Perdidos",
                                           "saiu_em": clientes.loc[perdidos, "fim"]}, index=perdidos)])
    out["time"] = out["segmento"].map(lambda x: ACOES[x][0])
    out["acao"] = out["segmento"].map(lambda x: ACOES[x][1])
    out.index.name = "account_id"
    return out


def resumo_segmentos(d: dict, corte: pd.Timestamp = CORTE) -> pd.DataFrame:
    s = segmentos(d, corte)
    r = s.groupby("segmento").agg(clientes=("segmento", "size"), mrr=("mrr", "sum")).reindex(ORDEM)
    r["mrr"] = r["mrr"].fillna(0)
    r["parte_do_mrr"] = r["mrr"] / r["mrr"].sum()
    r["time"] = [ACOES[x][0] for x in r.index]
    r["acao"] = [ACOES[x][1] for x in r.index]
    return r


def teste(d: dict, corte: pd.Timestamp) -> pd.DataFrame:
    """Segmenta no corte e mede quem cancelou nos 12 meses seguintes. Devolve uma linha por cliente ativo."""
    df = rfm(d, corte)
    s = d["subscriptions"].groupby("account_id").agg(fim=("end_date", "max"),
                                                     ativas=("status", lambda x: (x == "ativa").sum()))
    saiu = (s["ativas"] == 0) & (s["fim"] > corte) & (s["fim"] <= corte + pd.DateOffset(years=1))
    df["cancelou_em_12m"] = saiu.reindex(df.index).fillna(False).astype(bool)
    return df


def p_valor(a: int, n1: int, b: int, n2: int) -> float:
    """Teste z de duas proporções (bicaudal): a chance de ver essa diferença se as taxas fossem iguais."""
    p = (a + b) / (n1 + n2)
    erro = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (a / n1 - b / n2) / erro
    return math.erfc(abs(z) / math.sqrt(2))


def tabela_do_teste(d: dict, corte: pd.Timestamp) -> pd.DataFrame:
    """Cancelamento em 12 meses por segmento do RFM e pelo sinal de risco.

    p_valor compara o grupo com todos os outros clientes do corte.
    """
    df = teste(d, corte)
    linhas = []
    for nome, grupo in [*df.groupby("segmento_rfm"), ("Com sinal de risco", df[df["sinal_de_risco"]]),
                        ("Sem sinal de risco", df[~df["sinal_de_risco"]]), ("Todos", df)]:
        resto = df.drop(index=grupo.index)
        a, n1 = int(grupo["cancelou_em_12m"].sum()), len(grupo)
        linhas.append({"grupo": nome, "clientes": n1, "cancelaram": a, "taxa": grupo["cancelou_em_12m"].mean(),
                       "p_valor": p_valor(a, n1, int(resto["cancelou_em_12m"].sum()), len(resto)) if len(resto) else None})
    return pd.DataFrame(linhas).set_index("grupo")


# as regras comparadas no corte de 2024; a escolhida é a de maior razão entre a taxa de quem tem
# o sinal e a de quem não tem, marcando no máximo metade da base (o CS não liga para todo mundo)
CANDIDATAS = {
    "2+ chamados ou 1 atraso": lambda c, a: (c >= 2) | (a >= 1),
    "3+ chamados ou 1 atraso": lambda c, a: (c >= 3) | (a >= 1),
    "2+ chamados e 1 atraso": lambda c, a: (c >= 2) & (a >= 1),
    "4+ chamados ou 2 atrasos": lambda c, a: (c >= 4) | (a >= 2),
    "2 de 3 sinais (2+ chamados, 4+ chamados, 1 atraso)": lambda c, a: ((c >= 2).astype(int) + (c >= 4).astype(int)
                                                                       + (a >= 1).astype(int)) >= 2,
}
ESCOLHIDA = "3+ chamados ou 1 atraso"


def candidatas(d: dict, corte: pd.Timestamp = pd.Timestamp("2024-11-30")) -> pd.DataFrame:
    df = teste(d, corte)
    linhas = []
    for nome, regra in CANDIDATAS.items():
        m = regra(df["chamados_6m"], df["atrasos_6m"])
        com, sem = df.loc[m, "cancelou_em_12m"], df.loc[~m, "cancelou_em_12m"]
        linhas.append({"regra": nome, "marca": m.mean(), "taxa_com": com.mean(), "taxa_sem": sem.mean(),
                       "razao": com.mean() / sem.mean(), "captura": com.sum() / df["cancelou_em_12m"].sum()})
    return pd.DataFrame(linhas).set_index("regra")
