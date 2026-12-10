"""O projeto do Power BI conferido como texto: modelo (TMDL), relatório (PBIR) e documentação andam juntos."""
import json
import re
from pathlib import Path

import pytest

from revops.conferencia import igual, relatorio_md

RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "NovaTech RevOps.SemanticModel" / "definition"
PAGINAS = RAIZ / "NovaTech RevOps.Report" / "definition" / "pages"
NOME = r"(?:'([^']+)'|([^\s=']+))"


def tabelas():
    """{tabela: {"colunas": set, "medidas": {nome: bloco}}} lido dos .tmdl."""
    out = {}
    for arq in (MODELO / "tables").glob("*.tmdl"):
        texto = arq.read_text(encoding="utf-8")
        nome = arq.stem
        colunas = {a or b for a, b in re.findall(rf"^\tcolumn {NOME}", texto, re.M)}
        medidas = {}
        partes = re.split(r"^\tmeasure (?:'[^']+'|[^\s=']+) =", texto, flags=re.M)
        nomes = re.findall(rf"^\tmeasure {NOME} =", texto, re.M)
        for (a, b), bloco in zip(nomes, partes[1:]):
            medidas[a or b] = bloco.split("\n\tcolumn ")[0].split("\n\t///")[0].split("\n\tmeasure ")[0]
        out[nome] = {"colunas": colunas, "medidas": medidas, "texto": texto}
    return out


def visuais():
    for v in PAGINAS.glob("*/visuals/*/visual.json"):
        yield v.parts[-4], json.loads(v.read_text(encoding="utf-8"))


def campos(obj):
    """Toda referência a medida ou coluna dentro de um JSON do relatório."""
    if isinstance(obj, dict):
        for tipo in ("Measure", "Column"):
            if tipo in obj and "Property" in obj[tipo]:
                ent = obj[tipo]["Expression"]["SourceRef"].get("Entity")
                if ent:
                    yield tipo, ent, obj[tipo]["Property"]
        for v in obj.values():
            yield from campos(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from campos(v)


T = tabelas()
MEDIDAS = T["Medidas"]["medidas"]
TEXTO = {"Situação da coorte"}


def test_modelo_tem_as_8_tabelas_e_a_de_medidas():
    assert set(T) == {"Medidas", "Calendario", "Faturas", "Clientes", "Campanhas", "Canais", "Oportunidades",
                      "Pipeline no início do trimestre", "Calibração das etapas"}
    assert len(MEDIDAS) == 30


@pytest.mark.parametrize("medida", sorted(MEDIDAS))
def test_medida_com_descricao_formato_e_pasta(medida):
    texto = T["Medidas"]["texto"]
    assert re.search(rf"/// .+\n\tmeasure '{re.escape(medida)}' =", texto) or \
        re.search(rf"/// .+\n\tmeasure {re.escape(medida)} =", texto), "sem descrição (///)"
    # medida de texto não tem formato numérico
    assert ("formatString:" in MEDIDAS[medida] or medida in TEXTO) and "displayFolder:" in MEDIDAS[medida]


@pytest.mark.parametrize("medida", sorted(MEDIDAS))
def test_medida_documentada(medida):
    assert f"`{medida}`" in (RAIZ / "docs/metricas.md").read_text(encoding="utf-8")


def test_medidas_so_citam_o_que_existe():
    for nome, bloco in MEDIDAS.items():
        for ref in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", bloco):
            assert ref in MEDIDAS, f"{nome} cita [{ref}]"
        for tab, col in re.findall(r"'?([\wÀ-ú ]+?)'?\[([^\]]+)\]", bloco):
            tab = tab.strip()
            if tab and tab in T:
                assert col in T[tab]["colunas"], f"{nome}: {tab}[{col}]"


def test_relacoes_ligam_colunas_que_existem():
    texto = (MODELO / "relationships.tmdl").read_text(encoding="utf-8")
    pares = re.findall(r"(?:from|to)Column: (?:'([^']+)'|(\w+))\.(?:'([^']+)'|(\S+))", texto)
    assert len(pares) == 16  # 8 relações
    # só a do CAC fica inativa: a medida a liga com USERELATIONSHIP
    assert texto.count("isActive: false") == 1 and "USERELATIONSHIP ( Clientes[Início da campanha]" in T["Medidas"]["texto"]
    for a, b, c, d in pares:
        assert (c or d) in T[a or b]["colunas"]


def test_visuais_so_usam_campos_do_modelo():
    usados = 0
    for _, v in visuais():
        for tipo, tab, campo in campos(v):
            usados += 1
            if tipo == "Measure":
                assert campo in T[tab]["medidas"], campo
            else:
                assert campo in T[tab]["colunas"], f"{tab}[{campo}]"
    assert usados > 30


def test_paginas_cabem_no_canvas_e_nomes_unicos():
    nomes = set()
    for pagina, v in visuais():
        p = v["position"]
        assert p["x"] >= 0 and p["y"] >= 0 and p["x"] + p["width"] <= 1920 and p["y"] + p["height"] <= 1080, v["name"]
        assert (pagina, v["name"]) not in nomes
        nomes.add((pagina, v["name"]))
    assert len(nomes) == 26
    ordem = json.loads((PAGINAS / "pages.json").read_text(encoding="utf-8"))["pageOrder"]
    assert ordem == ["executiva", "aquisicao", "forecast"]


def test_painel_abre_no_ultimo_trimestre_completo():
    v = json.loads((PAGINAS / "executiva/visuals/filtroTrimestre/visual.json").read_text(encoding="utf-8"))
    valores = json.dumps(v["visual"]["objects"]["general"], ensure_ascii=False)
    assert "'2026 T3'" in valores
    pg = json.loads((PAGINAS / "executiva/page.json").read_text(encoding="utf-8"))
    # os gráficos de linha mostram a série inteira, não só os 3 meses do trimestre escolhido
    assert {(i["source"], i["target"], i["type"]) for i in pg["visualInteractions"]} == {
        ("filtroTrimestre", "linhaMrr", "NoFilter"), ("filtroTrimestre", "linhaChurn", "NoFilter")}


def test_fonte_de_dados_e_o_github_e_nao_uma_pasta_local():
    texto = (MODELO / "expressions.tmdl").read_text(encoding="utf-8")
    assert 'FonteDados = "https://raw.githubusercontent.com/amaral-code/powerbi-revops-kpis/main/dados/"' in texto
    for arq in RAIZ.glob("NovaTech RevOps.*/**/*"):
        if arq.is_file() and arq.suffix in (".tmdl", ".json", ".pbir", ".pbism") and ".pbi" not in arq.parts:
            assert not re.search(r"[A-Z]:\\\\?Users", arq.read_text(encoding="utf-8")), arq


def test_conferencia_compara_vazio_e_numero():
    assert igual(None, float("nan")) and igual(1.0, 1.0 + 1e-12) and not igual(None, 0.0) and not igual(1.0, 1.01)
    texto = relatorio_md([("g", "a", 1, 1, True), ("g", "b", 2, 3, False)])
    assert "**1 de 2 números iguais.**" in texto and "| g | b | 2 | 3 |" in texto


def test_arquivo_ignora_niveis_de_privacidade():
    # sem isso o Power BI pede o nível de privacidade do GitHub a cada atualização, porque o
    # Clientes e a foto do pipeline juntam CSVs diferentes; os dados são públicos
    assert "\t\tfastCombine" in (MODELO / "model.tmdl").read_text(encoding="utf-8")
