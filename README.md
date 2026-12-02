# Painel de RevOps no Power BI · NovaTech

[![CI](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/powerbi-revops-kpis)](https://github.com/amaral-code/powerbi-revops-kpis/releases)

[English below](#english)

Painel executivo de receita da NovaTech, uma SaaS B2B fictícia: **MRR, churn, LTV, CAC, LTV/CAC, cobertura de pipeline e acurácia do forecast**. Modelagem no Power Query, 28 medidas em DAX e 3 páginas, tudo versionado como texto (projeto `.pbip`: TMDL e PBIR). É o projeto 11 da série e usa os dados do [gerador](https://github.com/amaral-code/novatech-data-generator) (01, v1.1.0).

![Visão executiva](imagens/1-visao-executiva.jpg)

## Problema

A diretoria olhava receita, aquisição e pipeline em planilhas separadas, e o forecast do trimestre era o pipeline ponderado pela probabilidade da etapa no CRM. Ninguém tinha medido quanto esse forecast errava, nem quanto custa trazer um cliente por canal.

## Solução

| Página | O que responde |
| --- | --- |
| **Visão executiva** | MRR, clientes ativos, churn de 12 meses, LTV, CAC, LTV/CAC, payback e clientes novos no trimestre escolhido; MRR e churn mês a mês |
| **Aquisição** | CAC e LTV/CAC por trimestre; custo, clientes novos e CAC por canal |
| **Pipeline e forecast** | forecast do primeiro dia do trimestre contra a receita ganha, acurácia e cobertura por trimestre, probabilidade de cada etapa no CRM contra o histórico |

- **Power Query (M):** 8 tabelas a partir de 7 CSVs, com o calendário, o canal de origem de cada cliente (conta → lead → canal) e a **foto do pipeline no primeiro dia de cada trimestre**: 16 trimestres, com a etapa que cada oportunidade tinha naquele dia, reconstruída pelo histórico de etapas.
- **DAX:** 28 medidas em 3 pastas (Receita, Aquisição, Pipeline e forecast), cada uma com descrição e formato. Definições e decisões em [`docs/metricas.md`](docs/metricas.md).
- **Três forecasts:** **A** é o do CRM (pipeline × probabilidade da etapa). **B** soma a **linha de base**: a média, nos 4 trimestres anteriores, da receita que nasceu e fechou dentro do próprio trimestre, que o pipeline do primeiro dia não tem como enxergar. **C** troca a probabilidade do CRM pela **taxa de ganho do histórico**, calculada só com as oportunidades que já tinham fechado naquele dia, e soma a mesma linha de base.
- **Conferência:** cada medida existe também em pandas (`revops/metricas.py`). `python -m revops conferir` roda DAX no modelo aberto no Power BI Desktop e compara os dois: **442 de 442 números iguais** ([`docs/conferencia.md`](docs/conferencia.md)).

## Resultado

No último trimestre completo, **2026 T3**:

| MRR (set) | Clientes | Churn mensal (12 meses) | LTV | CAC | LTV/CAC | Payback |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R$ 872.197 | 366 | 1,89% | R$ 125.951 | R$ 1.477 | 85,3x | 0,6 mês |

O MRR chegou a R$ 928.579 em novembro, e o churn de 12 meses caiu de 2,95% (abril de 2025) para 1,66% (novembro de 2026).

**Três recomendações:**

1. **Somar a linha de base ao forecast.** De 2024 T1 a 2026 T3, **45% da receita ganha nasceu e fechou dentro do mesmo trimestre** (ciclo médio de 36 dias), e por isso o pipeline do primeiro dia cobre só **1,02x** o que é ganho. Só com isso, a acurácia média sobe de **33%** (forecast A) para **74%** (B).
2. **Recalibrar as probabilidades das etapas no CRM.** Todas subestimam: das oportunidades que passaram por Qualificação, **39%** foram ganhas (o CRM diz 10%); Descoberta 48% (25%), Proposta 61% (50%), Negociação 81% (75%). Com as duas mudanças juntas (forecast C, sem usar nenhum dado do futuro), a acurácia média chega a **87%**, e nenhum trimestre fica abaixo de 72%.
3. **Rever a verba de eventos.** Evento leva **38% do gasto** de mídia (R$ 578 mil) e tem CAC de **R$ 11.121**, 4,3 vezes o do Google Ads e 32 vezes o de indicação (R$ 351). Testar mover parte da verba para indicação e e-mail, medindo o CAC trimestre a trimestre na página Aquisição.

![Aquisição](imagens/2-aquisicao.jpg)
![Pipeline e forecast](imagens/3-pipeline-e-forecast.jpg)

**Limites** (o do CAC também está escrito na página Aquisição): o CAC é só de mídia (o banco não tem custo do time comercial), por isso o LTV/CAC fica entre 24x e 85x desde 2024; o LTV é de receita, sem margem; a cobertura é contra o realizado, porque não há meta de vendas. A data prevista de fechamento não entra no forecast: no gerador ela é igual à data real, e usá-la seria usar o futuro.

O PDF das 3 páginas está em [`docs/NovaTech RevOps.pdf`](docs/NovaTech%20RevOps.pdf).

## Como usar

1. Instale o [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (gratuito, Windows).
2. Abra `NovaTech RevOps.pbip` e clique em **Atualizar**. O parâmetro `FonteDados` lê os CSVs deste repositório no GitHub: na primeira vez, o Power BI pergunta como acessar a web, e a resposta é **Anônimo**. O arquivo ignora os níveis de privacidade (os dados são públicos), então não aparece a pergunta de privacidade a cada atualização. Para ler de uma pasta local, troque o parâmetro pelo caminho da pasta `dados`, terminado em `\`.

Referência e testes (sem Power BI):

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest -q                            # 77 testes
python -m revops metricas            # números de 2026 T3
python -m revops conferir            # com o painel aberto no Power BI Desktop (Windows)
```

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | lint com ruff; testes do modelo, do relatório e da referência em pandas |
| Release (`release.yml`) | tag `v*` | roda os testes de novo, gera o projeto .pbip com os dados e o PDF do painel e publica a release sozinho |
| Dependabot | todo mês | pull request para atualizar actions e dependências; o CI decide se entra |

Nova versão: `git tag vX.Y.Z && git push origin vX.Y.Z`.

## Estrutura

```
NovaTech RevOps.pbip
NovaTech RevOps.SemanticModel/   modelo em TMDL: Power Query, relações e as 28 medidas
NovaTech RevOps.Report/          3 páginas em PBIR (um JSON por visual)
dados/                           7 CSVs do gerador v1.1.0 (28.417 linhas)
revops/                          exportação dos dados, referência em pandas e conferência
ferramentas/dax.ps1              roda DAX no modelo aberto no Power BI Desktop
docs/                            medidas, conferência e o PDF do painel
tests/                           referência, CSVs, modelo e relatório conferidos como texto
```

---

## English

Executive revenue dashboard for NovaTech, a fictional B2B SaaS: **MRR, churn, LTV, CAC, LTV/CAC, pipeline coverage and forecast accuracy**. Modeling in Power Query, 28 DAX measures and 3 pages, all versioned as text (`.pbip` project: TMDL and PBIR). Project 11 of a series, built on the [data generator](https://github.com/amaral-code/novatech-data-generator).

**Problem.** Revenue, acquisition and pipeline lived in separate spreadsheets, and the quarterly forecast was the pipeline weighted by CRM stage probabilities. Nobody had measured how wrong that forecast was, or what a customer costs per channel.

**Solution.** Power Query builds 8 tables from 7 CSVs, including a **snapshot of the pipeline on the first day of each quarter** (16 quarters), with each opportunity's stage on that day rebuilt from stage history. 28 DAX measures in three folders. Three forecasts: **A** = pipeline × CRM stage probability; **B** = A + a **baseline**, the average revenue created and closed within the same quarter over the previous four quarters; **C** = pipeline × historical stage win rate (only deals already closed on that day) + the same baseline. Every measure is also computed in pandas, and `python -m revops conferir` runs DAX against the model open in Power BI Desktop: **442 of 442 numbers match**.

**Result.** In 2026 Q3: MRR R$ 872,197, 366 customers, 1.89% monthly churn (12-month window), LTV R$ 125,951, CAC R$ 1,477, LTV/CAC 85.3x. Three recommendations: (1) **add the baseline to the forecast**: 45% of won revenue is created and closed within the quarter, so first-day pipeline covers only 1.02x of it; accuracy goes from **33% to 74%**; (2) **recalibrate CRM stage probabilities**: every stage wins more than configured (Qualification 39% vs 10%); both together (forecast C, no future data) reach **87%**; (3) **review event spend**: 38% of media spend at a CAC of R$ 11,121, 32x referrals. Limits: CAC is media-only (no sales payroll in the data), LTV is revenue-based (no margin), coverage is against actuals (no quota).

**How to use.** Open `NovaTech RevOps.pbip` in Power BI Desktop (free) and click Refresh: the `FonteDados` parameter reads the CSVs from this GitHub repository (choose **Anonymous** the first time).

## Licença · License

MIT
