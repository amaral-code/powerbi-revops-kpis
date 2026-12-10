# Runbook

## Abrir e atualizar

1. Abra `NovaTech RevOps.pbip` no Power BI Desktop e clique em **Atualizar**. Na primeira vez, acesso à web: **Anônimo**.
2. Com o painel aberto: `python -m revops conferir`. Reescreve `docs/conferencia.md`; qualquer diferença aparece numa tabela.

## Algo não bate

| Sintoma | Onde olhar |
| --- | --- |
| `conferir` mostra diferença só no CAC | a relação inativa `Clientes.Início da campanha` → `Calendario.Data` e o `USERELATIONSHIP` da medida `Novos clientes das campanhas` |
| `CurrentCatalog XML/A não foi especificada` | o Desktop ainda está carregando o modelo; espere e rode de novo |
| Atualização pede credencial a cada vez | o arquivo deve ignorar os níveis de privacidade (`test_arquivo_ignora_niveis_de_privacidade`) |
| Cartões de CAC dizem "Coorte em aberto" | esperado no trimestre mais recente: o valor só cai. Para decidir, use um trimestre com coorte completa |

## Dados novos

`python -c "from revops.dados import exportar; exportar()"` regrava os 7 CSVs do gerador. Se o fim dos dados mudar, troque
`FIM_DOS_DADOS` em `revops/metricas.py` e a data em `Situação da coorte`, e confira o atraso máximo dos clientes
(`test_coorte_so_fecha_quatro_meses_depois_do_trimestre`).

## Antes de usar um número para decidir

- **CAC e LTV/CAC:** só de mídia, LTV sem margem. Compare canais entre si, não contra o 3x do mercado.
- **Forecast C:** subestima de 3% a 12%. Um trimestre ruim pode ficar em 50% de acurácia.
