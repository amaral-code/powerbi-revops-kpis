"""A referência em pandas: os números do README e as definições que o DAX copia."""
import pandas as pd
import pytest

from revops import metricas as M
from revops.dados import ler


@pytest.fixture(scope="module")
def d():
    return ler()


def test_numeros_do_painel_em_2026_t3(d):
    r = M.resumo(d)
    assert r["mrr"] == 872_197 and r["clientes_ativos"] == 366
    assert round(r["churn_12m"], 4) == 0.0189 and round(r["ltv"]) == 125_951
    # CAC pela coorte das campanhas de 2026 T3, ainda aberta: 44 clientes até 30/11 (eram 68 pelo início)
    assert round(r["cac_tri"]) == 2_283 and r["novos_tri"] == 68
    assert round(r["ltv_cac_tri"], 1) == 55.2 and round(r["payback_tri"], 1) == 1.0


def test_mesmas_definicoes_do_projeto_01(d):
    # MRR de nov/2026 e churn do período inteiro: os números de docs/metricas.md do gerador
    m = M.mensal(d)
    assert m.loc["2026-11-01", "mrr"] == 928_579 and m.loc["2026-11-01", "ativos"] == 390
    assert m["churns"].sum() == 172 and m["ativos"].sum() == 8_199


def test_churn_de_12_meses_so_com_janela_cheia(d):
    m = M.mensal(d)
    # a primeira fatura é de mar/2023: a janela fecha 12 meses em fev/2024
    assert m["churn_12m"].first_valid_index() == pd.Timestamp("2024-02-01")


def test_churn_e_o_mes_da_ultima_assinatura(d):
    c = M.clientes(d)
    ultima_fatura = d["invoices"].assign(mes=lambda x: x["invoice_date"].dt.to_period("M")).groupby("account_id")["mes"].max()
    saiu = c[c["mes_churn"].notna()]
    # o cliente sai no mês seguinte à última fatura
    assert (saiu["mes_churn"].dt.to_period("M") - ultima_fatura[saiu.index]).map(lambda p: p.n).eq(1).all()


def test_cac_por_canal(d):
    c = M.por_canal(d)
    assert list(c.index) == ["indicacao", "email", "organico", "webinar", "google_ads", "linkedin_ads", "evento"]
    assert round(c.loc["evento", "cac"]) == 11_121 and round(c.loc["indicacao", "cac"]) == 351
    assert c["novos"].sum() == len(M.clientes(d)) == 562  # todo cliente tem canal


def test_foto_do_pipeline_nao_usa_o_futuro(d):
    s = M.snapshot(d)
    o = d["opportunities"].set_index("opportunity_id")
    criada = s["opportunity_id"].map(o["created_date"])
    fechada = s["opportunity_id"].map(o["closed_date"])
    assert (criada < s["tri"]).all()
    assert (fechada.isna() | (fechada >= s["tri"])).all()
    assert s["etapa"].isin(M.PROBABILIDADE).all()  # aberta no dia: nenhuma em etapa fechada


def test_forecast_b_acerta_mais_que_o_a(d):
    r = M.resumo(d)
    assert round(r["acuracia_a"], 2) == 0.33 and round(r["acuracia_b"], 2) == 0.74 and round(r["acuracia_c"], 2) == 0.87
    assert round(r["nasceu_no_tri"], 2) == 0.45 and round(r["cobertura_media"], 2) == 1.02


def test_linha_de_base_e_a_media_dos_4_anteriores(d):
    f = M.forecast(d)
    t = pd.Timestamp("2025-07-01")
    anteriores = f.loc[pd.Timestamp("2024-07-01"):pd.Timestamp("2025-04-01"), "nasceu_no_tri"]
    assert len(anteriores) == 4 and f.loc[t, "base"] == pytest.approx(anteriores.mean())
    assert f.loc[:pd.Timestamp("2023-10-01"), "base"].isna().all()


def test_probabilidade_do_crm_subestima_todas_as_etapas(d):
    c = M.calibracao(d)
    assert (c["taxa_real"] > c["probabilidade_crm"]).all()
    assert c["taxa_real"].round(3).tolist() == [0.388, 0.484, 0.613, 0.813]


def test_forecast_c_so_usa_o_que_ja_tinha_fechado(d):
    # a taxa da etapa no trimestre vem só das oportunidades fechadas antes do primeiro dia dele
    s = M.snapshot(d)
    p = M._passagens(d)
    t = pd.Timestamp("2025-01-01")
    esperado = p[p["fechou"] < t].groupby("stage")["ganha"].mean()
    linha = s[(s["tri"] == t)].drop_duplicates("etapa").set_index("etapa")["probabilidade_historica"]
    assert linha.to_dict() == pytest.approx(esperado[linha.index].to_dict())
    # e não a do período inteiro, que conhece o futuro
    assert linha["Qualificação"] != pytest.approx(M.calibracao(d).loc["Qualificação", "taxa_real"])


def test_cac_conta_os_clientes_que_as_campanhas_do_trimestre_trouxeram(d):
    # 2026 T2, coorte completa: as campanhas custaram R$ 82.794 e trouxeram 57 clientes (lead -> campanha)
    t = M.trimestral(d)
    assert round(t.loc["2026-04-01", "cac"]) == round(t.loc["2026-04-01", "custo"] / 57)


def test_forecast_nao_quebra_num_trimestre_sem_venda_ganha(d):
    # na seed 7 a primeira venda ganha é de abril de 2023: 2023 T1 fica com ganho zero
    o = d["opportunities"]
    sem_t1 = {**d, "opportunities": o[~((o["stage"] == "Fechada Ganha") & (o["closed_date"] < "2023-04-01"))]}
    f = M.forecast(sem_t1)
    assert pd.isna(f.loc["2023-01-01", "acuracia_c"])


def test_coorte_so_fecha_quatro_meses_depois_do_trimestre(d):
    t = M.trimestral(d)
    assert t.loc["2026-04-01", "coorte_completa"] and not t.loc["2026-07-01", "coorte_completa"]
    # nenhum cliente chega depois do prazo que marca a coorte como completa
    c = M.clientes(d)
    atraso = (c["inicio"] - (c["tri_campanha"] + pd.offsets.QuarterEnd(0))).dt.days
    assert atraso.max() < M.COORTE_FECHA_EM_DIAS
