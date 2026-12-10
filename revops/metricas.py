"""Cada medida do painel calculada em pandas, com a mesma definição do DAX.

Serve de prova: o número que o Power BI mostra precisa bater com o daqui (docs/conferencia.md).
Mês é o primeiro dia do mês; trimestre é o primeiro dia do trimestre.
"""
import pandas as pd

from .dados import ler

# probabilidades das etapas no CRM do projeto 02 (OpportunityStage)
PROBABILIDADE = {"Qualificação": 0.10, "Descoberta": 0.25, "Proposta": 0.50, "Negociação": 0.75}
# o gerador vai até 30/11/2026: o painel abre no último trimestre completo, 2026 T3 (mês de referência: setembro)
ULTIMO_TRIMESTRE_COMPLETO = pd.Timestamp("2026-07-01")
MES_DE_REFERENCIA = pd.Timestamp("2026-09-01")
FIM_DOS_DADOS = pd.Timestamp("2026-11-30")
# o último cliente de uma campanha chega até 122 dias depois do fim do trimestre dela: a coorte só fecha depois disso
COORTE_FECHA_EM_DIAS = 123
# o forecast precisa de 4 trimestres anteriores para a linha de base: avalia de 2024 T1 em diante
AVALIACAO = (pd.Timestamp("2024-01-01"), ULTIMO_TRIMESTRE_COMPLETO)


def _mes(s: pd.Series) -> pd.Series:
    return s.dt.to_period("M").dt.start_time


def _tri(s: pd.Series) -> pd.Series:
    return s.dt.to_period("Q").dt.start_time


def clientes(d: dict) -> pd.DataFrame:
    """Uma linha por cliente (conta com assinatura): início, canal de origem e mês do churn."""
    s = d["subscriptions"]
    c = s.groupby("account_id").agg(inicio=("start_date", "min"), fim=("end_date", "max"),
                                    ativas=("status", lambda x: (x == "ativa").sum()))
    canal = d["accounts"].set_index("account_id")["source_lead_id"].map(d["leads"].set_index("lead_id")["channel"])
    c["canal"] = canal
    # o trimestre da campanha que trouxe o lead: é ele que paga este cliente no CAC
    campanha = d["accounts"].set_index("account_id")["source_lead_id"].map(d["leads"].set_index("lead_id")["campaign_id"])
    c["tri_campanha"] = _tri(campanha.map(d["campaigns"].set_index("campaign_id")["start_date"]).reindex(c.index))
    # churn: nenhuma assinatura ativa; o mês é o da última assinatura que terminou
    c["mes_churn"] = _mes(c["fim"]).where(c["ativas"] == 0)
    c["tri_inicio"] = _tri(c["inicio"])
    return c


def mensal(d: dict) -> pd.DataFrame:
    """MRR, clientes ativos, ARPA, churn de 12 meses e LTV, mês a mês."""
    f = d["invoices"].assign(mes=lambda x: _mes(x["invoice_date"]))
    m = f.groupby("mes").agg(mrr=("amount", "sum"), ativos=("account_id", "nunique"))
    m["arpa"] = m["mrr"] / m["ativos"]
    churns = clientes(d)["mes_churn"].value_counts().reindex(m.index, fill_value=0)
    # janela de 12 meses: churns ÷ clientes-mês faturados (a definição do projeto 01, em janela móvel)
    m["churns"] = churns
    m["churn_12m"] = churns.rolling(12, min_periods=12).sum() / m["ativos"].rolling(12, min_periods=12).sum()
    m["ltv"] = m["arpa"] / m["churn_12m"]
    return m


def trimestral(d: dict) -> pd.DataFrame:
    """Custo de aquisição, novos clientes, CAC, LTV/CAC e payback por trimestre.

    O CAC divide o custo das campanhas do trimestre pelos clientes que ELAS trouxeram (coorte), quando quer que
    tenham assinado: só 25% assinam no trimestre do lead. Dividir pelos que começaram no trimestre errava 25%.
    """
    custo = d["campaigns"].assign(tri=lambda x: _tri(x["start_date"])).groupby("tri")["cost"].sum()
    c = clientes(d)
    t = pd.DataFrame({"custo": custo, "novos": c["tri_inicio"].value_counts(),
                      "novos_campanha": c["tri_campanha"].value_counts()}).fillna(0)
    t["cac"] = t["custo"] / t["novos_campanha"].where(t["novos_campanha"] > 0)
    fim_do_tri = t.index.to_series() + pd.offsets.QuarterEnd(0)
    t["coorte_completa"] = fim_do_tri + pd.Timedelta(days=COORTE_FECHA_EM_DIAS) <= FIM_DOS_DADOS
    m = mensal(d)
    # o LTV e a ARPA do trimestre são os do último mês dele que tem fatura
    ultimo = m.assign(tri=_tri(m.index.to_series())).groupby("tri").tail(1).set_index("tri")
    t["ltv"] = ultimo["ltv"]
    t["ltv_cac"] = t["ltv"] / t["cac"]
    t["payback_meses"] = t["cac"] / ultimo["arpa"]
    return t


def por_canal(d: dict) -> pd.DataFrame:
    """CAC por canal no período inteiro: o custo das campanhas do canal ÷ clientes que vieram dele."""
    custo = d["campaigns"].groupby("channel")["cost"].sum()
    novos = clientes(d)["canal"].value_counts()
    c = pd.DataFrame({"custo": custo, "novos": novos})
    c["cac"] = c["custo"] / c["novos"]
    return c.sort_values("cac")


def _etapa_em(d: dict, data: pd.Timestamp) -> pd.DataFrame:
    """Oportunidades abertas na data, com a etapa em que estavam naquele dia (pelo histórico)."""
    o = d["opportunities"]
    abertas = o[(o["created_date"] < data) & (o["closed_date"].isna() | (o["closed_date"] >= data))]
    h = d["opportunity_stage_history"]
    h = h[(h["entered_date"] < data) & h["opportunity_id"].isin(abertas["opportunity_id"])]
    etapa = h.sort_values("entered_date").groupby("opportunity_id")["stage"].last()
    return abertas.set_index("opportunity_id").assign(etapa=etapa)


def _passagens(d: dict) -> pd.DataFrame:
    """Cada etapa aberta por onde passou uma oportunidade já fechada, com o resultado e a data do fechamento."""
    o = d["opportunities"].set_index("opportunity_id")
    fechadas = o[o["stage"].isin(["Fechada Ganha", "Fechada Perdida"])]
    h = d["opportunity_stage_history"]
    h = h[h["opportunity_id"].isin(fechadas.index) & h["stage"].isin(PROBABILIDADE)]
    return h.assign(ganha=h["opportunity_id"].map(fechadas["stage"] == "Fechada Ganha"),
                    fechou=h["opportunity_id"].map(fechadas["closed_date"]))


def snapshot(d: dict) -> pd.DataFrame:
    """O pipeline no primeiro dia de cada trimestre: uma linha por oportunidade aberta.

    probabilidade: a da etapa no CRM. probabilidade_historica: das oportunidades que passaram pela
    etapa e fecharam ANTES daquele dia, quantas foram ganhas (só o que o gerente já podia saber).
    """
    passagens = _passagens(d)
    partes = []
    for tri in pd.period_range("2023Q1", "2026Q4", freq="Q").start_time:
        a = _etapa_em(d, tri)
        taxa = passagens[passagens["fechou"] < tri].groupby("stage")["ganha"].mean()
        partes.append(pd.DataFrame({"tri": tri, "valor": a["amount"], "etapa": a["etapa"],
                                    "probabilidade_historica": a["etapa"].map(taxa)}))
    s = pd.concat(partes).reset_index()
    s["probabilidade"] = s["etapa"].map(PROBABILIDADE)
    return s


def forecast(d: dict) -> pd.DataFrame:
    """Forecast do primeiro dia do trimestre contra o que foi ganho nele.

    A: só o pipeline ponderado pela probabilidade da etapa.
    B: A + linha de base, a média do que nasceu e foi ganho dentro do trimestre nos 4 anteriores.
    C: pipeline ponderado pela taxa histórica da etapa (sem olhar o futuro) + linha de base.
    """
    s = snapshot(d)
    t = s.assign(pond=s["valor"] * s["probabilidade"], hist=s["valor"] * s["probabilidade_historica"]).groupby(
        "tri").agg(pipeline=("valor", "sum"), ponderado=("pond", "sum"), ponderado_hist=("hist", "sum"))
    t = t.reindex(pd.period_range("2023Q1", "2026Q4", freq="Q").start_time, fill_value=0)
    o = d["opportunities"]
    g = o[o["stage"] == "Fechada Ganha"].assign(tri=lambda x: _tri(x["closed_date"]))
    t["ganho"] = g.groupby("tri")["amount"].sum().astype(float)
    t["nasceu_no_tri"] = g[_tri(g["created_date"]) == g["tri"]].groupby("tri")["amount"].sum()
    t = t.fillna({"ganho": 0, "nasceu_no_tri": 0})
    t["base"] = t["nasceu_no_tri"].shift(1).rolling(4, min_periods=4).mean()
    t["forecast_a"] = t["ponderado"]
    t["forecast_b"] = t["ponderado"] + t["base"]
    t["forecast_c"] = t["ponderado_hist"] + t["base"]
    # trimestre sem venda ganha (2023 T1 na seed 7): acurácia e cobertura ficam vazias, como no DIVIDE do DAX
    ganho = t["ganho"].where(t["ganho"] > 0)
    for k in ("a", "b", "c"):
        t[f"acuracia_{k}"] = 1 - (t[f"forecast_{k}"] - t["ganho"]).abs() / ganho
    t["cobertura"] = t["pipeline"] / ganho
    return t


def calibracao(d: dict) -> pd.DataFrame:
    """Das oportunidades fechadas que passaram pela etapa, quantas foram ganhas, contra a probabilidade do CRM."""
    c = _passagens(d).groupby("stage")["ganha"].agg(["size", "mean"])
    c.columns = ["passaram", "taxa_real"]
    c["probabilidade_crm"] = c.index.map(PROBABILIDADE)
    return c.loc[list(PROBABILIDADE)]


def resumo(d: dict | None = None) -> dict:
    """Os números do cabeçalho do painel e do README, no trimestre de referência."""
    d = d or ler()
    m, t, f = mensal(d), trimestral(d), forecast(d)
    ini, fim = AVALIACAO
    av = f.loc[ini:fim]
    q = ULTIMO_TRIMESTRE_COMPLETO
    return {
        "mrr": m.loc[MES_DE_REFERENCIA, "mrr"], "clientes_ativos": int(m.loc[MES_DE_REFERENCIA, "ativos"]),
        "arpa": m.loc[MES_DE_REFERENCIA, "arpa"], "churn_12m": m.loc[MES_DE_REFERENCIA, "churn_12m"],
        "ltv": m.loc[MES_DE_REFERENCIA, "ltv"],
        "cac_tri": t.loc[q, "cac"], "ltv_cac_tri": t.loc[q, "ltv_cac"], "payback_tri": t.loc[q, "payback_meses"],
        "novos_tri": int(t.loc[q, "novos"]),
        "acuracia_a": av["acuracia_a"].mean(), "acuracia_b": av["acuracia_b"].mean(),
        "acuracia_c": av["acuracia_c"].mean(),
        "cobertura_media": av["cobertura"].mean(),
        "nasceu_no_tri": (av["nasceu_no_tri"].sum() / av["ganho"].sum()),
    }
