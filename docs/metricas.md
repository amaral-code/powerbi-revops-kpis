# Medidas do painel

As 28 medidas DAX da tabela `Medidas`, em três pastas. Cada uma tem a mesma definição em pandas (`revops/metricas.py`), e `python -m revops conferir` compara as duas ([conferência](conferencia.md)). Valores no trimestre de referência, **2026 T3** (o último completo: o gerador vai até 30/11/2026).

## Receita

| Medida | Definição | 2026 T3 |
| --- | --- | ---: |
| `MRR` | soma das faturas do **último mês** do contexto (um cliente ativo, uma fatura por mês) | R$ 872.197 (set) |
| `Clientes ativos` | clientes com fatura no último mês do contexto | 366 |
| `ARPA` | `MRR` ÷ `Clientes ativos` | R$ 2.383 |
| `Crescimento do MRR` | MRR do mês ÷ MRR do mês anterior − 1 | 5,3% (set) |
| `Churn mensal (12 meses)` | clientes que saíram nos últimos 12 meses ÷ clientes-mês faturados nos mesmos 12 meses | 1,89% |
| `LTV` | `ARPA` ÷ `Churn mensal (12 meses)` | R$ 125.951 |

## Aquisição

| Medida | Definição | 2026 T3 |
| --- | --- | ---: |
| `Custo de campanhas` | custo das campanhas que começaram no período | R$ 100.452 |
| `Novos clientes` | clientes cuja primeira assinatura começou no período | 68 |
| `Novos clientes das campanhas` | clientes cujo lead de origem veio das campanhas do período, quando quer que tenham assinado (relação inativa com `Início da campanha`) | 44 até 30/11 (coorte aberta) |
| `CAC` | `Custo de campanhas` ÷ `Novos clientes das campanhas` | R$ 2.283, parcial |
| `Situação da coorte` | "Coorte completa" quando o trimestre acabou há mais de 123 dias; o último cliente de uma campanha chegou 122 dias depois do fim do trimestre dela | em aberto |
| `LTV/CAC` | `LTV` (do último mês) ÷ `CAC` | 55,2x |
| `Payback do CAC (meses)` | `CAC` ÷ `ARPA` | 1,0 |

## Pipeline e forecast

| Medida | Definição | Valor |
| --- | --- | ---: |
| `Pipeline no início` | valor anual das oportunidades abertas no **primeiro dia** do trimestre | R$ 1.810.752 (T3) |
| `Forecast A (só pipeline)` | pipeline do primeiro dia × probabilidade da etapa **naquele dia** | R$ 572.908 (T3) |
| `Receita ganha` | valor anual das oportunidades ganhas no trimestre | R$ 1.991.694 (T3) |
| `Ganha que nasceu no trimestre` | parte da receita ganha criada e fechada dentro do mesmo trimestre | 45% de 2024 T1 a 2026 T3 |
| `Linha de base` | média de `Ganha que nasceu no trimestre` nos 4 trimestres anteriores | R$ 471.696 (T3) |
| `Forecast B (pipeline + linha de base)` | `Forecast A` + `Linha de base` | R$ 1.044.604 (T3) |
| `Forecast C (histórico + linha de base)` | pipeline do primeiro dia × taxa de ganho da etapa nas oportunidades **já fechadas naquele dia**, + `Linha de base` | R$ 1.424.589 (T3) |
| `Acurácia do forecast A` | 1 − \|forecast − ganho\| ÷ ganho | 29% (T3) |
| `Acurácia do forecast B` | o mesmo, para o forecast B | 52% (T3) |
| `Acurácia do forecast C` | o mesmo, para o forecast C | 72% (T3) |
| `Acurácia média A` | média da acurácia A de 2024 T1 a 2026 T3 (11 trimestres) | **33%** |
| `Acurácia média B` | média da acurácia B no mesmo período | **74%** |
| `Acurácia média C` | média da acurácia C no mesmo período | **87%** |
| `Cobertura do pipeline` | `Pipeline no início` ÷ `Receita ganha` | 0,91x (T3) |
| `Cobertura média` | média da cobertura de 2024 T1 a 2026 T3 | 1,02x |
| `Probabilidade no CRM` | probabilidade da etapa no CRM do projeto 02 (10, 25, 50, 75%) | |
| `Taxa real de ganho` | das oportunidades fechadas que passaram pela etapa, quantas foram ganhas | 39, 48, 61, 81% |

## Decisões de definição

- **O cartão mostra o último mês do trimestre.** MRR, clientes e LTV são fotografias de um mês; o filtro de trimestre pega o último mês dele. Por isso o painel abre em 2026 T3 (setembro), e não em 2026 T4, que só tem outubro e novembro.
- **Churn em janela de 12 meses.** É a taxa por mês do projeto 01 (saídas ÷ clientes-mês), calculada nos últimos 12 meses para um mês ruim não mudar o LTV pela metade. Só existe a partir de fev/2024, quando a janela fica cheia.
- **LTV sem margem.** O banco não tem custo de servir o cliente, então o LTV é de receita. Com margem bruta de 70%, por exemplo, o LTV/CAC de 2026 T3 cairia de 55x para 39x.
- **CAC só de mídia.** O custo é o das campanhas; o banco não tem salário de vendedor. É por isso que o LTV/CAC fica entre 30x e 89x nas coortes completas desde 2024, muito acima do 3x de referência do mercado: o número certo para decidir é o CAC por canal, comparado entre canais.
- **O cliente é do canal do lead que o trouxe** (`accounts.source_lead_id` → `leads.channel`), e a campanha é do canal dela. Todos os 562 clientes têm canal.
- **Forecast reconstruído no primeiro dia do trimestre.** A etapa de cada oportunidade é a do histórico de etapas naquele dia, e não a de hoje: é o que o gerente via quando fez a previsão. A tabela `Pipeline no início do trimestre` é essa foto, montada no Power Query para os 16 trimestres.
- **A data prevista de fechamento não entra.** No gerador ela é igual à data real de fechamento em todas as oportunidades fechadas; usá-la para escolher o que fecha no trimestre seria usar o futuro. O forecast A pondera o pipeline aberto inteiro.
- **Cobertura contra o realizado, e não contra uma meta.** O banco não tem cota de vendas. A cobertura diz quanto pipeline existia no primeiro dia para cada real ganho no trimestre.
- **A probabilidade do forecast C não conhece o futuro.** Para cada trimestre, a taxa de ganho da etapa vem só das oportunidades que fecharam antes do primeiro dia dele (coluna `Probabilidade do histórico`). A taxa do período inteiro, a da tabela de calibração, já sabe como terminaram as oportunidades daquele trimestre: com ela o forecast acertaria 88%, um ponto a mais que o número honesto.
- **Avaliação de 2024 T1 a 2026 T3.** Os forecasts B e C precisam de 4 trimestres anteriores para a linha de base, e 2026 T4 está incompleto.
- **CAC pela coorte, não pelo calendário.** Só 25% dos clientes assinam no trimestre em que o lead chegou (mediana de 67 dias). Dividir o custo do trimestre pelos clientes que começaram nele errava 25% na mediana dos trimestres completos (até 34%; em outras seeds, até 133%). O CAC agora divide o custo das campanhas pelos clientes que elas trouxeram. O preço: a coorte do último trimestre ainda está aberta, e o painel avisa no título dos cartões.
