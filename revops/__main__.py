"""python -m revops dados      exporta as 7 tabelas do gerador para dados/
python -m revops metricas   imprime os números de referência (2026 T3)
python -m revops conferir   compara o painel aberto no Power BI Desktop com a referência (docs/conferencia.md)"""
import argparse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m revops", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["dados", "metricas", "conferir"])
    a = p.parse_args(argv)
    if a.comando == "dados":
        from .dados import exportar
        for nome, n in exportar().items():
            print(f"{nome}: {n} linhas")
    elif a.comando == "metricas":
        from .metricas import resumo
        for k, v in resumo().items():
            print(f"{k}: {v:,.4f}")
    else:
        from .conferencia import comparar, relatorio_md
        texto = relatorio_md(comparar())
        (RAIZ / "docs/conferencia.md").write_text(texto, encoding="utf-8", newline="\n")
        print(texto)


if __name__ == "__main__":
    main()
