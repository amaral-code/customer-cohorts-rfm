"""O teste cego que faltava: a regra de risco escolhida na seed 42 funciona em clientes nunca vistos?

Cada seed do gerador (projeto 01) é uma base nova de clientes, gerada pelo mesmo processo. A regra
("3+ chamados ou 1 atraso em 6 meses") foi escolhida na seed 42 e fica fixa. Para cada seed e corte, mede o
cancelamento em 12 meses com e sem o sinal, a parte dos cancelamentos que o sinal pegou, o p-valor, e o mesmo
para o "em risco" do RFM clássico (alto valor parado).

    python experimentos/teste_cego.py 42 1 2 ...     # grava resultados/teste_cego.csv
"""
import csv
import sys
from pathlib import Path

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coortes import dados  # noqa: E402
from coortes import rfm as R  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
CORTES = [pd.Timestamp("2024-11-30"), pd.Timestamp("2025-11-30")]


def carregar(seed: int) -> dict:
    g = generate(Config(seed=seed))
    out = {n: g[n][cols].copy() for n, cols in dados.TABELAS.items()}
    for df in out.values():
        for c in df.columns:
            if c.endswith(("_date", "_at")):
                df[c] = pd.to_datetime(df[c])
    return out


def grupo(df: pd.DataFrame, marca: pd.Series) -> dict:
    y = df["cancelou_em_12m"]
    a, n1, b, n2 = int(y[marca].sum()), int(marca.sum()), int(y[~marca].sum()), int((~marca).sum())
    return {"marcados": n1, "taxa_marcados": a / n1 if n1 else None, "taxa_resto": b / n2,
            "pegou": a / (a + b) if a + b else None, "p_valor": R.p_valor(a, n1, b, n2) if n1 and n2 else None}


def medir(seed: int) -> list[dict]:
    d = carregar(seed)
    linhas = []
    for corte in CORTES:
        df = R.teste(d, corte)
        base = {"seed": seed, "corte": f"{corte:%Y-%m-%d}", "clientes": len(df),
                "cancelaram": int(df["cancelou_em_12m"].sum())}
        for nome, marca in [("sinal de risco", df["sinal_de_risco"]),
                            ("RFM alto valor parado", df["segmento_rfm"] == "Alto valor parado")]:
            linhas.append({**base, "regra": nome, **{k: (round(v, 4) if isinstance(v, float) else v)
                                                      for k, v in grupo(df, marca).items()}})
    return linhas


def main(seeds: list[int]) -> None:
    linhas = []
    for s in seeds:
        linhas += medir(s)
        print(*[f"{x['seed']} {x['corte']} {x['regra']}: {x['taxa_marcados']} x {x['taxa_resto']} p={x['p_valor']}"
                for x in linhas[-4:]], sep="\n", flush=True)
    (RAIZ / "resultados").mkdir(exist_ok=True)
    with open(RAIZ / "resultados" / "teste_cego.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [42])
