# Painel de RevOps no Power BI · NovaTech

[![CI](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/powerbi-revops-kpis/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/powerbi-revops-kpis)](https://github.com/amaral-code/powerbi-revops-kpis/releases)

[English](README.en.md)

Painel executivo de receita da NovaTech, uma SaaS B2B fictícia, com MRR, churn, LTV, CAC, cobertura de pipeline e um forecast que acerta 87% do trimestre sem olhar o futuro. É um projeto `.pbip`: o modelo (TMDL) e o relatório (PBIR) ficam em texto no git, e cada número do painel é conferido contra uma referência em pandas.

![Visão executiva](imagens/1-visao-executiva.jpg)

## Como explicar em 1 minuto

1. **Problema:** a diretoria via receita, aquisição e pipeline em planilhas separadas. O forecast era o pipeline × a probabilidade da etapa no CRM, e ninguém tinha medido quanto ele errava.
2. **Decisão:** Power BI com o projeto em texto (`.pbip`), dados do gerador lidos do GitHub e uma referência em pandas para cada medida. Alternativas e custo em [docs/decisoes.md](docs/decisoes.md).
3. **Engenharia:**
   - uma foto do pipeline no primeiro dia de cada trimestre, reconstruída pelo histórico de etapas;
   - 30 medidas DAX;
   - uma relação inativa com `USERELATIONSHIP` para o CAC por coorte;
   - 84 testes que leem o modelo e o relatório como texto.
4. **Prova:** com o painel aberto no Power BI Desktop, `python -m revops conferir` compara o DAX com o pandas: **458 de 458 números iguais**. O forecast foi medido em 11 seeds.
5. **O que deu errado:** o CAC do trimestre dividia o custo das campanhas pelos clientes que começaram no trimestre. Só 25% assinam no trimestre do lead, e o erro era de 25%. O cartão de destaque dizia R$ 1.477 e LTV/CAC de 85x; pela coorte, são R$ 2.283 e 55x.

## Onde ele entra

```mermaid
flowchart LR
    G["01 gerador<br/>v1.1.0, seed 42"] -->|"7 CSVs no git"| PQ["Power Query<br/>8 tabelas"]
    PQ --> DAX["30 medidas DAX"]
    DAX --> P["3 páginas<br/>PDF na release"]
    G --> PD["referência em pandas"]
    DAX <-->|"conferir: 458/458"| PD
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Dados | gerador do projeto 01, 7 CSVs | GitHub (o Power Query lê pela web) | quem abre atualiza dos mesmos dados |
| Modelo | Power Query (M) e DAX, em TMDL | Power BI Desktop | modelo semântico, versionado como texto |
| Relatório | 3 páginas em PBIR | Power BI Desktop; PDF na release | um JSON por visual: dá para revisar e testar |
| Referência | pandas (`revops/metricas.py`) | local e CI | prova independente de cada número |
| Conferência | ADOMD no modelo aberto (`ferramentas/dax.ps1`) | Windows, com o Desktop aberto | DAX contra pandas, número a número |
| Testes | pytest | CI, sem Power BI | 84 testes: referência, CSVs, modelo e relatório |
| Robustez | `experimentos/seeds.py` | local | forecast e CAC em 11 seeds |

## Resultado

No último trimestre completo, **2026 T3**:

| MRR (set) | Clientes | Churn mensal (12 meses) | LTV | CAC | LTV/CAC | Payback |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R$ 872.197 | 366 | 1,89% | R$ 125.951 | R$ 2.283 (parcial) | 55,2x | 1,0 mês |

O CAC de T3 é parcial porque os clientes das campanhas de T3 ainda estão chegando: a coorte só fecha 4 meses depois do trimestre, e o painel avisa isso no título dos cartões. Pelo ritmo típico de chegada, deve fechar perto de R$ 1.900. Em 2026 T2, já com a coorte completa, o CAC foi de R$ 1.453. O MRR chegou a R$ 928.579 em novembro, e o churn de 12 meses caiu de 2,95% (abril de 2025) para 1,66%.

**Três recomendações:**

1. **Somar a linha de base ao forecast.**
   - 45% da receita ganha nasce e fecha dentro do mesmo trimestre, e o pipeline do primeiro dia não tem como vê-la.
   - Só com isso, a acurácia média sobe de **33%** (forecast A) para **74%** (B).
2. **Recalibrar as probabilidades das etapas no CRM.**
   - Todas subestimam: Qualificação ganha 39% (o CRM diz 10%), Descoberta 48% (25%), Proposta 61% (50%), Negociação 81% (75%).
   - Com as duas mudanças (forecast C, só com o que se sabia no dia), a acurácia média chega a **87%**.
3. **Rever a verba de eventos.**
   - Evento leva **38% do gasto** de mídia (R$ 578 mil) e tem CAC de **R$ 11.121**, 32 vezes o de indicação (R$ 351).
   - Testar mover parte da verba para indicação e e-mail, acompanhando o CAC por coorte na página Aquisição.

## O forecast fora da seed 42

O forecast foi desenhado olhando a seed 42. Em 11 seeds ([experimento](experimentos/seeds.py), [resultado](resultados/seeds.csv)):

| Forecast | Acurácia média, seed 42 | Faixa nas 11 seeds | Viés (forecast ÷ ganho − 1) |
| --- | ---: | ---: | ---: |
| A: pipeline × probabilidade do CRM | 33% | 32% a 38% | −63% a −69% |
| B: A + linha de base | 74% | 69% a 75% | −26% a −32% |
| C: taxa histórica + linha de base | 87% | 82% a 90% | −3% a −12% |

O método vale fora da seed 42, mas o C fica sempre abaixo do realizado, e o pior trimestre chega a 49% (seed 3). O viés vem da linha de base: a média dos 4 trimestres anteriores fica atrás de uma empresa que cresce. Três alternativas foram testadas: só o último trimestre, uma razão sobre o pipeline e o ano anterior × crescimento. Nenhuma foi melhor ([decisões](docs/decisoes.md)).

## Falhas e achados

| O que aconteceu | Como apareceu | O que mudou |
| --- | --- | --- |
| CAC do trimestre contava clientes trazidos por campanhas de outros trimestres; erro mediano de 25% (até 133% em outras seeds) | experimento em 11 seeds, 10/12; teste xfail antes do conserto | CAC pela coorte das campanhas (relação inativa + `USERELATIONSHIP`), aviso de coorte aberta nos cartões |
| A referência em pandas quebrava num trimestre sem venda ganha | seed 7, `ZeroDivisionError` | acurácia e cobertura vazias, como no `DIVIDE` do DAX |
| "87% de acurácia, nenhum trimestre abaixo de 72%" era da seed 42 | o mesmo experimento | README com a faixa das 11 seeds e o viés |

## Limites

- **CAC só de mídia, LTV sem margem.** O banco não tem salário de vendedor nem custo de servir. Por isso o LTV/CAC fica entre 30x e 89x nas coortes completas: compare canais entre si, não contra o 3x do mercado.
- **O CAC do trimestre mais recente é parcial** por até 4 meses. O painel avisa, mas o número só fica final depois disso.
- **O forecast C subestima** de 3% a 12% nas seeds.
- **Cobertura contra o realizado:** não há meta de vendas no banco.
- **As imagens das páginas Aquisição e Pipeline e o PDF são da versão anterior.** O gráfico "CAC por trimestre" ainda mostra o CAC por calendário. Gerar o PDF e as imagens novas exige exportar pelo Power BI Desktop à mão. A imagem da Visão executiva acima já é a nova.

## Como usar

1. Instale o [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (gratuito, Windows).
2. Abra `NovaTech RevOps.pbip` e clique em **Atualizar**. Na primeira vez, o acesso à web é **Anônimo**.

Referência e testes, sem Power BI:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest -q                            # 84 testes
python -m revops metricas            # números de 2026 T3
python -m revops conferir            # com o painel aberto no Power BI Desktop (Windows)
python experimentos/seeds.py 42 1 2  # forecast e CAC em outras seeds (cerca de 1 min por seed)
```

O que fazer quando algo não bate: [docs/runbook.md](docs/runbook.md). Definição de cada medida: [docs/metricas.md](docs/metricas.md).

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | lint com ruff; testes do modelo, do relatório e da referência |
| Release (`release.yml`) | tag `v*` | roda os testes, empacota o projeto .pbip com os dados e publica a release com o PDF |
| Dependabot | todo mês | atualiza actions e dependências; o CI decide se entra |

## Estrutura

```
NovaTech RevOps.pbip
NovaTech RevOps.SemanticModel/   modelo em TMDL: Power Query, relações e as 30 medidas
NovaTech RevOps.Report/          3 páginas em PBIR (um JSON por visual)
dados/                           7 CSVs do gerador v1.1.0 (28.417 linhas)
revops/                          dados, referência em pandas e conferência
experimentos/, resultados/       forecast e CAC em 11 seeds
ferramentas/dax.ps1              roda DAX no modelo aberto no Power BI Desktop
docs/                            medidas, decisões, runbook, conferência e PDF
tests/                           84 testes
```

## Licença

MIT
