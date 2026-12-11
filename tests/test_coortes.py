"""Coortes, curva, LTV, RFM e risco: os números do README e SQL igual ao pandas."""
import pandas as pd
import pytest

from coortes import dados
from coortes import retencao as R
from coortes import rfm as F
from coortes.__main__ import LISTA_CRM, RAIZ, lista_crm, resultados_md

CORTES = ["2024-11-30", "2025-11-30", "2026-11-30"]


@pytest.fixture(scope="module")
def d():
    return dados.carregar()


@pytest.fixture(scope="module")
def banco(tmp_path_factory):
    return dados.banco(tmp_path_factory.mktemp("db") / "novatech.db")


# ---------- coortes e curva ----------

def test_45_coortes_e_562_clientes(d):
    logo, receita, tamanho = R.matrizes(d)
    assert len(tamanho) == 45 and tamanho.sum() == 562
    assert (logo[0] == 1).all() and (receita[0] == 1).all()


def test_curva_de_retencao(d):
    c = R.curva(d)
    assert c.loc[12, "coortes"] == 33 and round(c.loc[12, "clientes"], 3) == 0.727 and round(c.loc[12, "receita"], 3) == 0.781
    assert round(c.loc[24, "clientes"], 3) == 0.557 and round(c.loc[24, "receita"], 3) == 0.641


def test_ano_de_2024_reteve_menos(d):
    assert R.retencao_por_ano(d).round(3).to_dict() == {2023: 0.744, 2024: 0.667, 2025: 0.775}


def test_ltv_pela_curva_conta_a_expansao(d):
    lt = R.ltv(d)
    assert round(lt["ltv_curva"]) == 126_950 and round(lt["ltv_formula"]) == 103_856
    assert round(lt["meses_clientes"], 1) == 43.4 and round(lt["meses_receita"], 1) == 58.3
    assert lt["perda_mensal_receita"] < lt["perda_mensal_clientes"]  # quem fica compra mais


def test_sql_da_curva_igual_ao_pandas(d, banco):
    s = dados.consulta(banco, "02_curva_de_retencao.sql").set_index("k")
    p = R.curva(d)
    assert (s["coortes"] == p["coortes"]).all()
    assert s[["clientes", "receita"]].values == pytest.approx(p[["clientes", "receita"]].values)


def test_sql_das_coortes_igual_ao_pandas(d, banco):
    s = dados.consulta(banco, "01_coortes.sql")
    logo, receita, tamanho = R.matrizes(d)
    vivos = (logo * tamanho.to_numpy()[:, None]).stack().dropna()
    s = s.set_index([pd.PeriodIndex(s["coorte"], freq="M"), "k"])
    assert len(s) == len(vivos) == 1035
    assert (s["clientes"] == vivos.reindex(s.index).round()).all()


# ---------- RFM e risco ----------

@pytest.mark.parametrize("corte", CORTES)
def test_sql_do_rfm_igual_ao_pandas(d, banco, corte):
    s = dados.consulta(banco, "03_rfm.sql", corte=corte).set_index("account_id")
    p = F.rfm(d, pd.Timestamp(corte)).loc[s.index]
    assert len(s) == len(p)
    for col in ("mrr", "dias_desde_compra", "compras", "nota_r", "nota_f", "nota_m", "chamados_6m", "atrasos_6m",
                "segmento_rfm"):
        assert (s[col].to_numpy() == p[col].to_numpy()).all(), col
    assert (s["sinal_de_risco"].astype(bool).to_numpy() == p["sinal_de_risco"].to_numpy()).all()


def test_notas_em_tercis(d):
    df = F.rfm(d)
    assert len(df) == 390
    assert df["nota_r"].value_counts().tolist() == [130, 130, 130]
    assert df["nota_m"].value_counts().tolist() == [130, 130, 130]


def test_rfm_classico_nao_previu_o_churn(d):
    # o "em risco" do RFM (alto valor, sem compra recente) cancelou MENOS que a média nos dois cortes
    for corte in ("2024-11-30", "2025-11-30"):
        t = F.tabela_do_teste(d, pd.Timestamp(corte))
        assert t.loc["Alto valor parado", "taxa"] < t.loc["Todos", "taxa"]


def test_sinal_de_risco_se_repete_no_ano_seguinte(d):
    t = F.tabela_do_teste(d, pd.Timestamp("2025-11-30"))
    assert (t.loc["Com sinal de risco", ["clientes", "cancelaram"]].tolist() == [92, 21])
    assert (t.loc["Sem sinal de risco", ["clientes", "cancelaram"]].tolist() == [166, 21])
    assert round(t.loc["Com sinal de risco", "taxa"] / t.loc["Sem sinal de risco", "taxa"], 1) == 1.8


def test_todo_cliente_tem_segmento_e_acao(d):
    s = F.segmentos(d)
    assert len(s) == 562 and s.index.is_unique
    assert s["segmento"].value_counts().to_dict() == {"Perdidos": 172, "Em risco": 128, "Hibernando": 95,
                                                      "Promissores": 82, "Leais": 73, "Campeões": 12}
    assert s["acao"].notna().all() and set(s["segmento"]) == set(F.ACOES)


def test_risco_passa_na_frente_do_valor(d):
    s = F.segmentos(d)
    ativos = s[s["segmento"] != "Perdidos"]
    assert (ativos["sinal_de_risco"] == (ativos["segmento"] == "Em risco")).all()
    # 'Alto valor parado' não é segmento final: sem sinal de risco, a ação é de expansão
    assert "Alto valor parado" not in set(s["segmento"])


# ---------- o que está versionado ----------

def test_lista_do_crm_versionada_e_atual(d):
    atual = lista_crm(d)
    assert len(atual) == 562 and atual["ID_NovaTech__c"].str.fullmatch(r"ACC-\d{6}").all()
    salva = pd.read_csv(LISTA_CRM, dtype={"RFM": str})
    assert salva["ID_NovaTech__c"].tolist() == atual["ID_NovaTech__c"].tolist()
    assert salva["Segmento"].tolist() == atual["Segmento"].tolist()


def test_resultados_md_versionado_e_atual(d):
    sem_data = lambda t: t.split("\n", 3)[3]
    assert sem_data((RAIZ / "docs/resultados.md").read_text(encoding="utf-8")) == sem_data(resultados_md(d))


def test_graficos_existem():
    for n in ("1-mapa-de-coortes", "2-curva-de-retencao", "3-segmentos", "4-teste-do-risco"):
        assert (RAIZ / "imagens" / f"{n}.png").stat().st_size > 20_000


# ---------- rigor: acaso, escolha da regra e sensibilidade ----------

def test_p_valor_do_teste_z():
    # 21 de 92 contra 21 de 166: z = 2,12
    assert round(F.p_valor(21, 92, 21, 166), 3) == 0.034
    assert F.p_valor(10, 100, 10, 100) == pytest.approx(1.0)


def test_nenhum_segmento_do_rfm_se_afasta_do_acaso(d):
    for corte in ("2024-11-30", "2025-11-30"):
        t = F.tabela_do_teste(d, pd.Timestamp(corte))
        rfm = t.drop(index=["Com sinal de risco", "Sem sinal de risco", "Todos"])
        assert (rfm["p_valor"] > 0.05).all(), corte


def test_sinal_de_risco_significativo_nos_dois_cortes(d):
    p = [F.tabela_do_teste(d, pd.Timestamp(c)).loc["Com sinal de risco", "p_valor"] for c in ("2024-11-30", "2025-11-30")]
    assert [round(x, 3) for x in p] == [0.018, 0.034]


def test_regra_escolhida_e_a_melhor_de_2024(d):
    c = F.candidatas(d)
    assert len(c) == 5 and c[c["marca"] <= 0.5]["razao"].idxmax() == F.ESCOLHIDA
    # e é a mesma regra que o RFM usa
    df = F.rfm(d, pd.Timestamp("2024-11-30"))
    assert (F.CANDIDATAS[F.ESCOLHIDA](df["chamados_6m"], df["atrasos_6m"]) == df["sinal_de_risco"]).all()


def test_ltv_escolhido_e_o_mais_conservador(d):
    s = R.sensibilidade_ltv(d)
    lt = R.ltv(d)
    assert s["ltv"].idxmin() == "meses 12 a 24" and s["ltv"].min() == pytest.approx(lt["ltv_curva"])
    assert lt["ltv_formula"] < s["ltv"].min()


@pytest.mark.xfail(strict=True, reason="achado: a cauda vai até o infinito, e depois de 6 anos a perda acelera")
def test_ltv_para_em_10_anos(d):
    # em 3 bases de 14 anos, a perda de receita sai de 1,3% ao mês (meses 12 a 24) para 2,7% (meses 96 a 150):
    # a cauda até o infinito superestima 17%, a de 10 anos erra -8% (resultados/cauda_ltv.csv)
    c = R.curva(d)["receita"]
    lt = R.ltv(d)
    sobrevive = 1 - lt["perda_mensal_receita"]
    dez_anos = c.loc[:24].sum() + sum(c[24] * sobrevive ** j for j in range(1, 120 - 24 + 1))
    assert round(lt["meses_receita"], 1) == round(dez_anos, 1)


def test_sinal_de_risco_vale_em_clientes_nunca_vistos():
    # teste cego: 10 bases novas (seeds 1 a 10), dois cortes cada, regra fixa escolhida na seed 42
    t = pd.read_csv(RAIZ / "resultados" / "teste_cego.csv")
    cego = t[t["seed"] != 42]
    for regra, minimo in [("sinal de risco", 15), ("RFM alto valor parado", 0)]:
        g = cego[cego["regra"] == regra]
        assert len(g) == 20
        assert (g["taxa_marcados"] > g["taxa_resto"]).sum() >= minimo
    # o RFM clássico não passa do acaso em nenhum dos 20
    assert (cego[cego["regra"] == "RFM alto valor parado"]["p_valor"] >= 0.05).all()
