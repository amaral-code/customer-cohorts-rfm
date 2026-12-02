"""Os quatro gráficos do README (seaborn). Cor só onde carrega significado: o risco em vermelho."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sem janela: roda no CI e em servidor
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd
import seaborn as sns

from . import retencao as R
from . import rfm as F

AZUL, CINZA, VERMELHO, VERDE = "#2A6FDB", "#9AA5B1", "#C8372D", "#2E8B57"
sns.set_theme(style="whitegrid", font_scale=0.95)
# percentual com vírgula, como no resto do projeto
PCT = mtick.FuncFormatter(lambda v, _: f"{v:.0f}%")


def pct(v: float) -> str:
    return f"{v * 100:.1f}%".replace(".", ",")


def _salvar(fig, caminho: Path):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)


def mapa_de_coortes(d: dict, caminho: Path):
    logo, _, tamanho = R.matrizes(d)
    logo.index = [str(p) for p in logo.index]
    fig, ax = plt.subplots(figsize=(13, 9))
    sns.heatmap(logo * 100, cmap="Blues", vmin=30, vmax=100, ax=ax, cbar_kws={"label": "clientes que continuam (%)"},
                xticklabels=6, yticklabels=3)
    ax.grid(False)
    ax.set_xlabel("meses desde a entrada")
    ax.set_ylabel("coorte (mês da primeira fatura)")
    ax.set_title("Retenção de clientes por coorte mensal (45 coortes, 562 clientes)", loc="left", fontweight="bold")
    _salvar(fig, caminho)


def curva_de_retencao(d: dict, caminho: Path):
    c = R.curva(d)
    lt = R.ltv(d)
    c = c[c["coortes"] >= 10]  # com menos de 10 coortes a média vira ruído
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(c.index, c["receita"] * 100, color=AZUL, lw=2.4, label="receita (com expansão)")
    ax.plot(c.index, c["clientes"] * 100, color=CINZA, lw=2.4, label="clientes")
    for nome, cor in (("receita", AZUL), ("clientes", CINZA)):
        s = R.curva(d)[nome]
        perda = lt[f"perda_mensal_{nome}"]
        ks = range(R.FIM_CURVA, 61)
        ax.plot(list(ks), [s[R.FIM_CURVA] * (1 - perda) ** (k - R.FIM_CURVA) * 100 for k in ks], color=cor, lw=1.4, ls=":")
    ax.axvline(12, color="#555", lw=0.8, ls="--")
    ax.annotate(f"mês 12: {c.loc[12, 'clientes']:.0%} dos clientes, {c.loc[12, 'receita']:.0%} da receita",
                xy=(12, c.loc[12, "clientes"] * 100), xytext=(15, 92), fontsize=9,
                arrowprops={"arrowstyle": "-", "color": "#555"})
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylim(20, 102)
    ax.set_xlabel("meses desde a entrada (pontilhado: cauda estimada com a perda média dos meses 12 a 24)")
    ax.set_title("Curva de retenção média das coortes", loc="left", fontweight="bold")
    ax.legend(frameon=False, loc="lower left")
    _salvar(fig, caminho)


def segmentos(d: dict, caminho: Path):
    r = F.resumo_segmentos(d).drop(index="Perdidos")
    cores = [VERMELHO if s == "Em risco" else AZUL for s in r.index]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    axes[0].barh(r.index, r["clientes"], color=cores)
    axes[0].set_title("Clientes ativos", loc="left", fontweight="bold")
    axes[1].barh(r.index, r["mrr"] / 1000, color=cores)
    axes[1].set_title("MRR (R$ mil)", loc="left", fontweight="bold")
    for ax, col, fmt in ((axes[0], "clientes", "{:.0f}"), (axes[1], "mrr", "R$ {:.0f} mil")):
        for y, v in enumerate(r[col]):
            ax.text((v if col == "clientes" else v / 1000), y, "  " + fmt.format(v if col == "clientes" else v / 1000),
                    va="center", fontsize=9)
        ax.margins(x=0.25)
    axes[0].invert_yaxis()
    fig.suptitle(f"Segmentos em {F.CORTE:%d/%m/%Y} (fora os {int(F.resumo_segmentos(d).loc['Perdidos', 'clientes'])} perdidos)",
                 x=0.01, ha="left", fontweight="bold")
    _salvar(fig, caminho)


def teste(d: dict, caminho: Path, corte=pd.Timestamp("2025-11-30")):
    t = F.tabela_do_teste(d, corte)
    media = t.loc["Todos", "taxa"]
    t = t.drop(index="Todos").sort_values("taxa")
    cores = [VERMELHO if g == "Com sinal de risco" else VERDE if g == "Sem sinal de risco" else CINZA for g in t.index]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.barh([f"{g} ({n})" for g, n in zip(t.index, t["clientes"])], t["taxa"] * 100, color=cores)
    ax.axvline(media * 100, color="#333", lw=1, ls="--")
    ax.text(media * 100, -0.75, f" média {pct(media)}", fontsize=9)
    for y, v in enumerate(t["taxa"]):
        ax.text(v * 100, y, f"  {pct(v)}", va="center", fontsize=9)
    ax.xaxis.set_major_formatter(PCT)
    ax.margins(x=0.15)
    ax.set_title(f"Quem cancelou nos 12 meses depois de {corte:%d/%m/%Y}, por grupo no dia do corte",
                 loc="left", fontweight="bold")
    ax.set_xlabel("cancelaram em 12 meses (cinza: segmentos do RFM; vermelho e verde: sinal de risco)")
    _salvar(fig, caminho)


def todos(d: dict, pasta: Path) -> list[Path]:
    saidas = {"1-mapa-de-coortes.png": mapa_de_coortes, "2-curva-de-retencao.png": curva_de_retencao,
              "3-segmentos.png": segmentos, "4-teste-do-risco.png": teste}
    for nome, f in saidas.items():
        f(d, pasta / nome)
    return [pasta / n for n in saidas]
