# RevOps Dashboard in Power BI · NovaTech

[![CI](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/powerbi-revops-kpis)](https://github.com/amaral-code/powerbi-revops-kpis/releases)

[Português](README.md)

An executive revenue dashboard for NovaTech, a fictional B2B SaaS. It shows MRR, churn, LTV, CAC and pipeline coverage, plus a forecast that hits 87% of the quarter without looking into the future. It is a `.pbip` project, so the model (TMDL) and the report (PBIR) live in git as text. Every number on the dashboard is checked against a pandas reference.

![Executive view](imagens/1-visao-executiva.jpg)

## Explain it in 1 minute

1. **Problem:** leadership tracked revenue, acquisition and pipeline in separate spreadsheets. The forecast was the pipeline times the CRM stage probability, and nobody had measured how wrong it was.
2. **Decision:** Power BI with the project stored as text (`.pbip`), generator data read from GitHub, and a pandas reference for every measure. Alternatives and their costs are in [docs/decisoes.md](docs/decisoes.md).
3. **Engineering:**
   - a pipeline snapshot on the first day of each quarter, rebuilt from stage history;
   - 30 DAX measures;
   - an inactive relationship with `USERELATIONSHIP` for cohort CAC;
   - 84 tests that read the model and the report as text.
4. **Proof:** with the dashboard open in Power BI Desktop, `python -m revops conferir` compares DAX with pandas: **458 of 458 numbers match**. The forecast was measured over 11 seeds.
5. **What went wrong:** quarterly CAC divided the quarter's campaign cost by the customers who started that quarter. Only 25% of customers sign up in their lead's quarter, so the error was 25%. The headline card said R$ 1,477 and an LTV/CAC of 85x. By cohort, it is R$ 2,283 and 55x.

## Where it fits

```mermaid
flowchart LR
    G["01 generator<br/>v1.1.0, seed 42"] -->|"7 CSVs in git"| PQ["Power Query<br/>8 tables"]
    PQ --> DAX["30 DAX measures"]
    DAX --> P["3 pages<br/>PDF in the release"]
    G --> PD["pandas reference"]
    DAX <-->|"conferir: 458/458"| PD
```

## What ran where

| Piece | Tool | Where | Why |
| --- | --- | --- | --- |
| Data | project 01 generator, 7 CSVs | GitHub (Power Query reads them from the web) | anyone who opens it refreshes from the same data |
| Model | Power Query (M) and DAX, as TMDL | Power BI Desktop | semantic model, versioned as text |
| Report | 3 pages in PBIR | Power BI Desktop; PDF in the release | one JSON file per visual, so it can be reviewed and tested |
| Reference | pandas (`revops/metricas.py`) | local and CI | independent proof of every number |
| Check | ADOMD against the open model (`ferramentas/dax.ps1`) | Windows, with Desktop open | DAX vs pandas, number by number |
| Tests | pytest | CI, no Power BI | 84 tests: reference, CSVs, model and report |
| Robustness | `experimentos/seeds.py` | local | forecast and CAC over 11 seeds |

## Results

In the last complete quarter, **2026 Q3**:

| MRR (Sep) | Customers | Monthly churn (12 months) | LTV | CAC | LTV/CAC | Payback |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R$ 872,197 | 366 | 1.89% | R$ 125,951 | R$ 2,283 (partial) | 55.2x | 1.0 month |

The Q3 CAC is partial because customers from Q3 campaigns are still arriving. A cohort only closes 4 months after its quarter ends, and the card titles say so. At the usual arrival pace, it should end near R$ 1,900. In 2026 Q2, with the cohort complete, CAC was R$ 1,453.

**Three recommendations:**

1. **Add the baseline to the forecast.**
   - 45% of won revenue is created and closed within the same quarter, so the first-day pipeline cannot see it.
   - That alone lifts mean accuracy from **33%** (forecast A) to **74%** (B).
2. **Recalibrate the CRM stage probabilities.**
   - Every stage wins more than its setting: Qualification 39% (CRM says 10%), Discovery 48% (25%), Proposal 61% (50%), Negotiation 81% (75%).
   - With both changes (forecast C, using only what was known on the day), mean accuracy reaches **87%**.
3. **Review event spend.**
   - Events take **38% of media spend** (R$ 578k) at a CAC of **R$ 11,121**, 32 times that of referrals (R$ 351).
   - Test moving part of that budget to referrals and email, tracking cohort CAC on the Acquisition page.

## The forecast beyond seed 42

The forecast was designed by looking at seed 42. Over 11 seeds ([experiment](experimentos/seeds.py), [results](resultados/seeds.csv)):

| Forecast | Mean accuracy, seed 42 | Range over 11 seeds | Bias (forecast ÷ won − 1) |
| --- | ---: | ---: | ---: |
| A: pipeline × CRM probability | 33% | 32% to 38% | −63% to −69% |
| B: A + baseline | 74% | 69% to 75% | −26% to −32% |
| C: historical rate + baseline | 87% | 82% to 90% | −3% to −12% |

The method holds beyond seed 42, but C always comes in below actuals, and its worst quarter drops to 49% (seed 3). The bias comes from the baseline: an average of the previous 4 quarters lags a growing business. Three alternatives were tested: last quarter only, a ratio on the pipeline, and last year times growth. None did better.

## Failures and findings

| What happened | How it showed | What changed |
| --- | --- | --- |
| Quarterly CAC counted customers brought in by other quarters' campaigns; median error 25% (up to 133% in other seeds) | 11-seed experiment, Dec 10; xfail test before the fix | CAC by campaign cohort (inactive relationship + `USERELATIONSHIP`), with an open-cohort warning on the cards |
| The pandas reference crashed on a quarter with no won deals | seed 7, `ZeroDivisionError` | accuracy and coverage are now blank, like DAX `DIVIDE` |
| "87% accuracy, no quarter below 72%" was true only for seed 42 | same experiment | README shows the 11-seed range and the bias |

## Limits

- **CAC is media-only and LTV has no margin.** The data has no sales payroll and no cost to serve. That is why LTV/CAC sits between 30x and 89x for complete cohorts. Compare channels with each other, not with the market's 3x.
- **The latest quarter's CAC is partial** for up to 4 months.
- **Forecast C under-forecasts** by 3% to 12% across seeds.
- **Coverage is measured against actuals,** because the data has no sales quota.
- **The Acquisition and Pipeline page images and the PDF are from the previous version.** Their "CAC by quarter" chart still uses the calendar CAC. Exporting new ones has to be done by hand from Power BI Desktop.

## How to use

1. Install [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (free, Windows).
2. Open `NovaTech RevOps.pbip` and click **Refresh**. The first time, choose **Anonymous** for web access.

```bash
pip install -r requirements.txt
pytest -q                            # 84 tests
python -m revops conferir            # with the dashboard open in Power BI Desktop
python experimentos/seeds.py 42 1 2  # forecast and CAC on other seeds
```

Runbook: [docs/runbook.md](docs/runbook.md). Measure definitions: [docs/metricas.md](docs/metricas.md).

## License

MIT
