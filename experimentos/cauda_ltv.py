"""A cauda do LTV vale depois do mês 24?

O LTV usa a curva observada até o mês 24 e, depois, uma cauda geométrica com a perda média dos meses 12 a 24, até o
infinito. Para saber se a perda continua igual, gera 3 bases de 14 anos (2013 a 2026) com o gerador do projeto 01 e
mede a curva de receita até onde há ao menos 40 clientes observáveis.

    python experimentos/cauda_ltv.py 42 1 2      # cerca de 4 minutos; grava resultados/cauda_ltv.csv
"""
import csv
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

RAIZ = Path(__file__).resolve().parents[1]
FIM = pd.Period("2026-11", "M")


def curva_longa(seeds: list[int]) -> pd.DataFrame:
    partes = []
    for s in seeds:
        f = generate(Config(seed=s, start=date(2013, 1, 1), end=date(2026, 11, 30)))["invoices"].copy()
        f["account_id"] = f"{s}-" + f["account_id"]
        partes.append(f)
    f = pd.concat(partes)
    f["mes"] = pd.to_datetime(f["invoice_date"]).dt.to_period("M")
    coorte = f.groupby("account_id")["mes"].min()
    f["k"] = (f["mes"] - f["account_id"].map(coorte)).map(lambda p: p.n)
    receita = f.groupby(["account_id", "k"])["amount"].sum().unstack().fillna(0)
    idade = coorte.map(lambda c: (FIM - c).n)
    linhas = []
    for k in range(receita.shape[1]):
        obs = idade[idade >= k].index
        if len(obs) < 40:
            break
        linhas.append({"k": k, "clientes": len(obs), "receita": receita.loc[obs, k].sum() / receita.loc[obs, 0].sum()})
    return pd.DataFrame(linhas).set_index("k")


def main(seeds: list[int]) -> None:
    c = curva_longa(seeds)
    r, kmax = c["receita"], c.index.max()
    sob = (r[24] / r[12]) ** (1 / 12)
    tarde = (r[kmax] / r[96]) ** (1 / (kmax - 96))
    verdade = r.loc[:kmax].sum() + r[kmax] * tarde / (1 - tarde)
    infinito = r.loc[:24].sum() + r[24] * sob / (1 - sob)
    dez_anos = r.loc[:24].sum() + sum(r[24] * sob ** j for j in range(1, 120 - 24 + 1))
    linhas = [{"medida": f"perda mensal de receita, meses {a} a {b}", "valor": round(1 - (r[b] / r[a]) ** (1 / (b - a)), 4)}
              for a, b in [(12, 24), (24, 48), (48, 72), (72, 96), (96, kmax)]]
    linhas += [{"medida": "meses de receita, verdade (observado + cauda tardia)", "valor": round(verdade, 1)},
               {"medida": "meses de receita, cauda até o infinito", "valor": round(infinito, 1)},
               {"medida": "meses de receita, cauda até 10 anos", "valor": round(dez_anos, 1)},
               {"medida": "erro da cauda até o infinito", "valor": round(infinito / verdade - 1, 3)},
               {"medida": "erro da cauda até 10 anos", "valor": round(dez_anos / verdade - 1, 3)},
               {"medida": f"último mês observado (clientes: {int(c.loc[kmax, 'clientes'])})", "valor": int(kmax)}]
    for x in linhas:
        print(f"{x['medida']}: {x['valor']}")
    (RAIZ / "resultados").mkdir(exist_ok=True)
    with open(RAIZ / "resultados" / "cauda_ltv.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["medida", "valor"], lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [42, 1, 2])
