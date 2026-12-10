"""Confere o painel contra a referência: roda DAX no modelo aberto no Power BI Desktop e compara com o pandas.

Precisa do Power BI Desktop aberto com o NovaTech RevOps.pbip e os dados atualizados (só Windows).
"""
import json
import math
import subprocess
import tempfile
from datetime import date
from pathlib import Path

import pandas as pd

from . import metricas as M
from .dados import ler

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "ferramentas" / "dax.ps1"
TOLERANCIA = 1e-9  # relativa: o DAX e o pandas somam em dupla precisão


def dax(consulta: str) -> pd.DataFrame:
    with tempfile.NamedTemporaryFile("w", suffix=".dax", delete=False, encoding="utf-8") as f:
        f.write(consulta)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), f.name],
                       capture_output=True, text=True, encoding="utf-8")
    Path(f.name).unlink()
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    linhas = json.loads(r.stdout or "[]")
    df = pd.DataFrame(linhas if isinstance(linhas, list) else [linhas])
    # o ADOMD devolve "Tabela[Coluna]" ou "[Medida]": fica só o nome
    return df.rename(columns=lambda c: c.split("[")[-1].rstrip("]"))


def vazio(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def igual(a, b) -> bool:
    if vazio(a) or vazio(b):
        return vazio(a) and vazio(b)
    return math.isclose(float(a), float(b), rel_tol=TOLERANCIA, abs_tol=1e-9)


CONSULTAS = {
    "cabecalho": """
EVALUATE CALCULATETABLE ( ROW (
    "mrr", [MRR], "clientes_ativos", [Clientes ativos], "arpa", [ARPA], "churn_12m", [Churn mensal (12 meses)],
    "ltv", [LTV], "cac_tri", [CAC], "ltv_cac_tri", [LTV/CAC], "payback_tri", [Payback do CAC (meses)],
    "novos_tri", [Novos clientes], "acuracia_a", [Acurácia média A], "acuracia_b", [Acurácia média B], "acuracia_c", [Acurácia média C],
    "cobertura_media", [Cobertura média] ), Calendario[Rótulo do trimestre] = "2026 T3" )""",
    "mensal": """
EVALUATE SUMMARIZECOLUMNS ( Calendario[Mês],
    "mrr", [MRR], "ativos", [Clientes ativos], "churn_12m", [Churn mensal (12 meses)], "ltv", [LTV] )""",
    "trimestral": """
EVALUATE SUMMARIZECOLUMNS ( Calendario[Trimestre],
    "custo", [Custo de campanhas], "novos", [Novos clientes], "novos_campanha", [Novos clientes das campanhas],
    "cac", [CAC], "ltv_cac", [LTV/CAC],
    "pipeline", [Pipeline no início], "forecast_a", [Forecast A (só pipeline)], "base", [Linha de base],
    "forecast_b", [Forecast B (pipeline + linha de base)], "forecast_c", [Forecast C (histórico + linha de base)],
    "ganho", [Receita ganha],
    "acuracia_a", [Acurácia do forecast A], "acuracia_b", [Acurácia do forecast B],
    "acuracia_c", [Acurácia do forecast C], "cobertura", [Cobertura do pipeline] )""",
    "canal": """
EVALUATE SUMMARIZECOLUMNS ( Canais[Canal], "custo", [Custo de campanhas], "novos", [Novos clientes], "cac", [CAC] )""",
    "calibracao": """
EVALUATE SUMMARIZECOLUMNS ( 'Calibração das etapas'[Etapa], "taxa_real", [Taxa real de ganho] )""",
}
ROTULO = {"google_ads": "Google Ads", "linkedin_ads": "LinkedIn Ads", "email": "E-mail", "webinar": "Webinar",
          "evento": "Evento", "indicacao": "Indicação", "organico": "Orgânico"}
COLUNAS_TRI = ("custo", "novos", "novos_campanha", "cac", "ltv_cac", "pipeline", "forecast_a", "base", "forecast_b", "forecast_c",
               "ganho", "acuracia_a", "acuracia_b", "acuracia_c", "cobertura")


def referencia_trimestral(d) -> pd.DataFrame:
    f = M.forecast(d)
    t = M.trimestral(d).join(f[[c for c in COLUNAS_TRI if c in f]])
    # sem pipeline no primeiro dia (2023 T1) o DAX devolve vazio, e não zero
    sem = t["pipeline"] == 0
    t.loc[sem, ["pipeline", "forecast_a", "acuracia_a", "cobertura"]] = float("nan")
    return t


def comparar() -> list[tuple[str, str, object, object, bool]]:
    """(grupo, item, painel, referência, bate) para cada número conferido."""
    d = ler()
    out = []

    def add(grupo, item, painel, ref):
        out.append((grupo, item, painel, ref, igual(painel, ref)))

    cab = dax(CONSULTAS["cabecalho"]).iloc[0]
    for k, v in M.resumo(d).items():
        if k in cab:
            add("cabeçalho (2026 T3)", k, cab[k], v)

    pb = dax(CONSULTAS["mensal"])
    pb = pb.set_index(pd.to_datetime(pb["Mês"]))
    for mes, linha in M.mensal(d).iterrows():
        for col in ("mrr", "ativos", "churn_12m", "ltv"):
            add("mensal", f"{mes:%Y-%m} {col}", pb[col].get(mes), linha[col])

    pb = dax(CONSULTAS["trimestral"])
    pb = pb.set_index(pd.to_datetime(pb["Trimestre"]))
    for t, linha in referencia_trimestral(d).iterrows():
        for col in COLUNAS_TRI:
            add("trimestral", f"{t.year} T{t.quarter} {col}", pb[col].get(t) if col in pb else None, linha[col])

    pb = dax(CONSULTAS["canal"]).set_index("Canal")
    for canal, linha in M.por_canal(d).iterrows():
        for col in ("custo", "novos", "cac"):
            add("canal", f"{ROTULO[canal]} {col}", pb[col].get(ROTULO[canal]), linha[col])

    pb = dax(CONSULTAS["calibracao"]).set_index("Etapa")
    for etapa, linha in M.calibracao(d).iterrows():
        add("calibração", etapa, pb["taxa_real"].get(etapa), linha["taxa_real"])
    return out


def relatorio_md(resultado) -> str:
    batem = sum(r[4] for r in resultado)
    grupos = pd.DataFrame(resultado, columns=["grupo", "item", "painel", "ref", "bate"]).groupby("grupo", sort=False)["bate"]
    linhas = ["# Conferência do painel", "",
              f"Em {date.today():%d/%m/%Y}, `python -m revops conferir` rodou DAX no modelo aberto no Power BI Desktop "
              "e comparou cada número com o cálculo em pandas (`revops/metricas.py`), com tolerância relativa de 1e-9.", "",
              f"**{batem} de {len(resultado)} números iguais.**", "",
              "| Grupo | Números | Iguais |", "| --- | ---: | ---: |"]
    linhas += [f"| {g} | {s.size} | {int(s.sum())} |" for g, s in grupos]
    erradas = [r for r in resultado if not r[4]]
    if erradas:
        linhas += ["", "## Diferenças", "", "| Grupo | Item | Painel | Referência |", "| --- | --- | ---: | ---: |"]
        linhas += [f"| {g} | {i} | {p} | {r} |" for g, i, p, r, _ in erradas]
    return "\n".join(linhas) + "\n"
