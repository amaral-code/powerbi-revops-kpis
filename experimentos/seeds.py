"""Os números do painel valem fora da seed 42?

O painel foi desenhado olhando a seed 42. Roda as mesmas medidas (revops/metricas.py) em outras seeds do gerador:
- forecast: acurácia média e a pior de A, B e C, e o viés (forecast acima ou abaixo do ganho);
- CAC: o do painel (custo das campanhas do trimestre ÷ clientes que começaram no trimestre) contra o da coorte
  (custo ÷ clientes que vieram dos leads daquelas campanhas, quando quer que tenham virado cliente).

    python experimentos/seeds.py 42 1 2 ...     # grava resultados/seeds.csv
"""
import csv
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novatech.config import Config  # noqa: E402
from novatech.generate import generate  # noqa: E402

from revops import metricas as M  # noqa: E402
from revops.dados import ler, tabelas  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]


def medir(seed: int) -> dict:
    # o mesmo caminho do painel: gera, grava em CSV e lê como revops.dados.ler
    with tempfile.TemporaryDirectory() as pasta:
        for nome, df in tabelas(generate(Config(seed=seed))).items():
            df.to_csv(Path(pasta) / f"{nome}.csv", index=False, lineterminator="\n", date_format="%Y-%m-%d")
        d = ler(Path(pasta))
    linha = {"seed": seed}
    try:
        f = M.forecast(d).loc[M.AVALIACAO[0]:M.AVALIACAO[1]]
        for k in "abc":
            linha[f"acuracia_{k}"] = round(float(f[f"acuracia_{k}"].mean()), 3)
            linha[f"pior_{k}"] = round(float(f[f"acuracia_{k}"].min()), 3)
            linha[f"vies_{k}"] = round(float((f[f"forecast_{k}"].sum() / f["ganho"].sum()) - 1), 3)
    except ZeroDivisionError:
        linha["forecast"] = "quebrou: trimestre sem nenhuma venda ganha"
    t = M.trimestral(d)
    contas = d["accounts"].set_index("account_id")["source_lead_id"]
    campanha = contas.map(d["leads"].set_index("lead_id")["campaign_id"])
    inicio = campanha.map(d["campaigns"].set_index("campaign_id")["start_date"])
    coorte = M._tri(inicio[M.clientes(d).index]).value_counts()
    cac_coorte = t["custo"] / coorte
    cac_calendario = t["custo"] / t["novos"]  # como era: custo do trimestre ÷ quem começou no trimestre
    erro = (cac_calendario / cac_coorte - 1).loc["2024-01-01":"2026-04-01"]  # coortes completas
    q = M.ULTIMO_TRIMESTRE_COMPLETO
    linha["cac_erro_abs_mediano"] = round(float(erro.abs().median()), 3)
    linha["cac_erro_abs_max"] = round(float(erro.abs().max()), 3)
    linha["cac_t3_calendario"] = round(float(cac_calendario[q]))
    linha["cac_t3_coorte_parcial"] = round(float(cac_coorte[q]))
    return linha


def main(seeds: list[int]) -> None:
    linhas = []
    for s in seeds:
        linhas.append(medir(s))
        print(linhas[-1], flush=True)
    (RAIZ / "resultados").mkdir(exist_ok=True)
    with open(RAIZ / "resultados" / "seeds.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for x in linhas for k in x)))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [42])
