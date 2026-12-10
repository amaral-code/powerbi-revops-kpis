# Decisões

## O que foi decidido

| Decisão | Motivo |
| --- | --- |
| Projeto `.pbip` (TMDL e PBIR) em vez de `.pbix` | o modelo e o relatório viram texto: diff no git, revisão e testes sem abrir o Power BI |
| Power Query lendo os CSVs do GitHub | quem abre o painel atualiza dos mesmos dados, sem pasta local |
| Foto do pipeline no primeiro dia de cada trimestre, reconstruída pelo histórico de etapas | o forecast só pode usar o que se sabia naquele dia |
| Referência de cada medida em pandas, conferida contra o DAX | o número do painel tem prova independente |
| Forecast C: taxa histórica da etapa (só com o que já tinha fechado) + linha de base | 87% de acurácia média sem olhar o futuro |
| **CAC pela coorte das campanhas** (desvio 1) | só 25% dos clientes assinam no trimestre do lead |
| **Linha de base mantida, com o viés registrado** (desvio 2) | 3 alternativas testadas em 11 seeds, nenhuma melhor |

## Alternativas e custo

| Pergunta | Escolhido | Alternativas | O que custou a escolha |
| --- | --- | --- | --- |
| Ferramenta | Power BI Desktop | Tableau (projeto 10), Looker Studio, Streamlit (projeto 29) | Só roda no Windows e a conferência precisa do Desktop aberto. Em troca, DAX e modelo semântico, os mais pedidos em vaga de BI |
| Formato | `.pbip` | `.pbix` binário | Mais arquivos, e o PBIR ainda é preview em algumas versões |
| Publicação | PDF e imagens no repositório | Power BI Service (precisa de conta corporativa), Publicar na Web | Sem painel ao vivo na internet. A conta gratuita não publica |
| CAC por trimestre | coorte das campanhas, com relação inativa e `USERELATIONSHIP` | calendário (como era); atribuição em várias etapas | O último trimestre fica parcial por até 4 meses, e o painel precisa avisar |
| Linha de base do forecast | média dos 4 trimestres anteriores | último trimestre; razão sobre o pipeline do primeiro dia; mesmo trimestre do ano anterior × crescimento | Viés de −6% na mediana das seeds: a média fica atrás de uma empresa que cresce |

## Desvios

1. **O CAC contava clientes que outras campanhas trouxeram.** O CAC dividia o custo das campanhas do trimestre pelos
   clientes que começaram no trimestre. Mas só 25% assinam no trimestre do lead (mediana de 67 dias; o último chega 122
   dias depois do fim do trimestre). Contra a coorte das campanhas, o CAC do calendário errava 25% na mediana dos
   trimestres completos da seed 42 (até 34%), e até 133% em outras seeds. O cartão de 2026 T3 mostrava R$ 1.477, o
   melhor da série, e LTV/CAC de 85,3x. Pela coorte, que ainda está aberta: R$ 2.283 e 55,2x. Pela chegada típica (83%
   dos clientes até 61 dias depois do trimestre), deve fechar perto de R$ 1.900.
2. **Os 87% eram da seed 42.** Em 11 seeds, o forecast C fica entre 82% e 90% (mediana 85%), sempre abaixo do realizado
   (−3% a −12%), e o pior trimestre chega a 49%, e não a 72%. A parte do pipeline acerta; o viés vem da linha de base:
   R$ 4,89 milhões previstos contra R$ 5,66 milhões que nasceram no trimestre. Último trimestre (82%), razão sobre o
   pipeline (85%) e ano anterior × crescimento (81%) não foram melhores que a média de 4 trimestres (85%).
3. **A referência quebrava num trimestre sem venda ganha.** Na seed 7, 2023 T1 não tem venda ganha, e o pandas parava
   com `ZeroDivisionError`. Agora acurácia e cobertura ficam vazias, como no `DIVIDE` do DAX.
