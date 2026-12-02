"""Os CSVs versionados são exatamente o que o gerador v1.1.0 produz."""
from revops import dados


def test_csvs_iguais_ao_gerador(tmp_path):
    linhas = dados.exportar(tmp_path)
    assert linhas == {"campaigns": 112, "leads": 8000, "accounts": 1653, "opportunities": 1894,
                      "opportunity_stage_history": 7270, "subscriptions": 1289, "invoices": 8199}
    for nome in dados.COLUNAS:
        assert (tmp_path / f"{nome}.csv").read_bytes() == (dados.PASTA / f"{nome}.csv").read_bytes(), nome


def test_lead_sem_dado_pessoal():
    cabecalho = (dados.PASTA / "leads.csv").read_text(encoding="utf-8").splitlines()[0]
    assert not {"first_name", "last_name", "email", "phone"} & set(cabecalho.split(","))
