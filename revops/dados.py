"""As 7 tabelas que o painel lê, tiradas do gerador (projeto 01, v1.1.0, semente 42).

Só as colunas que o painel usa: o lead entra pelo canal, não pelo nome nem pelo e-mail.
"""
from pathlib import Path

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

PASTA = Path(__file__).resolve().parents[1] / "dados"
COLUNAS = {
    "campaigns": ["campaign_id", "channel", "start_date", "end_date", "cost"],
    "leads": ["lead_id", "created_date", "channel", "campaign_id", "status", "converted_date"],
    "accounts": ["account_id", "source_lead_id", "industry", "company_size", "owner_rep_id", "created_date"],
    "opportunities": ["opportunity_id", "account_id", "rep_id", "type", "created_date", "stage",
                      "expected_close_date", "closed_date", "amount"],
    "opportunity_stage_history": ["opportunity_id", "stage", "entered_date"],
    "subscriptions": ["subscription_id", "account_id", "product_id", "start_date", "end_date", "mrr", "status"],
    "invoices": ["invoice_id", "account_id", "invoice_date", "amount", "status"],
}


def tabelas(dados: dict | None = None) -> dict[str, pd.DataFrame]:
    d = dados or generate(Config())
    return {nome: d[nome][cols].copy() for nome, cols in COLUNAS.items()}


def exportar(pasta: Path = PASTA) -> dict[str, int]:
    pasta.mkdir(parents=True, exist_ok=True)
    linhas = {}
    for nome, df in tabelas().items():
        # data sem hora, ponto decimal e UTF-8: o Power Query lê igual em qualquer idioma do Windows
        df.to_csv(pasta / f"{nome}.csv", index=False, encoding="utf-8", lineterminator="\n", date_format="%Y-%m-%d")
        linhas[nome] = len(df)
    return linhas


def ler(pasta: Path = PASTA) -> dict[str, pd.DataFrame]:
    datas = {"campaigns": ["start_date", "end_date"], "leads": ["created_date", "converted_date"],
             "accounts": ["created_date"], "opportunities": ["created_date", "expected_close_date", "closed_date"],
             "opportunity_stage_history": ["entered_date"], "subscriptions": ["start_date", "end_date"],
             "invoices": ["invoice_date"]}
    return {n: pd.read_csv(pasta / f"{n}.csv", parse_dates=datas[n]) for n in COLUNAS}
