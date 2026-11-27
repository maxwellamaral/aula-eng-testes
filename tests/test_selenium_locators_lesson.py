"""Verifica a migração, o conteúdo, os slides, o laboratório e a ponte interativa da Aula 06B."""
import html
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.render_apostila import validate_includes

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "docs/06b-automacao-testes-funcionais"
MATERIALS = ROOT / "assets/materials/06b-automacao-testes-funcionais/selenium-locators"


def test_selenium_locators_migrated_cleanly():
    expected = {
        "locators.html",
        "exemplo_locators.py",
        "exemplo_faker.py",
        "pyproject.toml",
        "uv.lock",
        "README.md",
    }
    assert MATERIALS.is_dir()
    actual = {p.name for p in MATERIALS.iterdir()}
    assert actual == expected
    assert not (ROOT / "scratch/selenium-locators").exists()
    compile((MATERIALS / "exemplo_faker.py").read_text(encoding="utf-8"), "exemplo_faker.py", "exec")


def test_lesson_content_and_parity_with_materials():
    content = (LESSON / "_content.qmd").read_text(encoding="utf-8")
    index_qmd = (LESSON / "index.qmd").read_text(encoding="utf-8")

    intro_p1 = (
        "Em Engenharia de Testes, o Selenium pode ser categorizado como uma ferramenta "
        "de automação de testes funcionais de interface web — também chamados de testes "
        "de UI ou de ponta a ponta (E2E), quando verificam um fluxo completo pela interface."
    )
    intro_p2 = (
        "Ele é uma ferramenta de apoio à execução dos testes; não é, por si só, uma "
        "metodologia nem um framework completo de testes. Em Python, costuma ser "
        "combinado com `pytest` ou `unittest` para estruturar os casos, preparar o "
        "ambiente e verificar resultados."
    )
    assert intro_p1 in content
    assert intro_p2.replace("`pytest`", "pytest").replace("`unittest`", "unittest") in content.replace("`", "")

    for citation in (
        "@engsoftmoderna",
        "@percival2024early",
        "@pressman2016",
        "@seleniumLocators",
        "@seleniumInteractions",
        "@seleniumWaits",
        "@seleniumFinders",
        "@fakerDocs",
        "@amaralSpecsSCGP2026",
    ):
        assert citation in content
    assert "https://www.selenium.dev/pt-br/documentation/webdriver/elements/finders/" in content
    assert "https://github.com/maxwellamaral/maxwellamaral.github.io/tree/main/specs" in content
    assert "## Conhecimento extra: preenchendo formulários com `Faker`" in content

    html_blocks = re.findall(r"```html\n(.*?)\n```", content, re.S)
    assert html_blocks, "Bloco integral de locators.html ausente em _content.qmd"
    normalize_ws = lambda s: re.sub(r"\s+", " ", s).strip()
    assert normalize_ws(html_blocks[0]) == normalize_ws((MATERIALS / "locators.html").read_text(encoding="utf-8"))

    pyodide_blocks = re.findall(r"```\{pyodide-python\}\n(.*?)\n```", content, re.S)
    assert len(pyodide_blocks) == 6
    assert pyodide_blocks[4].strip() == (MATERIALS / "exemplo_locators.py").read_text(encoding="utf-8").strip()
    assert 'micropip.install("faker")' in pyodide_blocks[5]
    assert "seed_instance" in pyodide_blocks[5]

    material_links = re.findall(r"\(\.\./\.\./assets/materials/06b-automacao-testes-funcionais/[^)]+\)", index_qmd)
    assert material_links
    for rel in material_links:
        target = LESSON / rel.strip("()")
        assert target.is_file(), f"Arquivo ausente referenciado em index.qmd: {target}"

    validate_includes()


def test_lesson_references_existing_images():
    content = (LESSON / "_content.qmd").read_text(encoding="utf-8")
    images = set(re.findall(r"/assets/images/06b-automacao-testes-funcionais/[^)\s\"'<>]+\.png", content))
    assert len(images) == 5
    for image in images:
        png_path = ROOT / image.lstrip("/")
        assert png_path.is_file(), f"Imagem ausente em _content.qmd: {image}"
        assert png_path.with_suffix(".svg").is_file(), f"Fonte SVG ausente para: {image}"


def test_isolated_quarto_render_includes_images_and_pyodide(tmp_path):
    assert "engine: markdown" in (LESSON / "index.qmd").read_text(encoding="utf-8")
    if not shutil.which("quarto"):
        pytest.skip("quarto indisponível no PATH")

    staged = tmp_path / "site"
    staged.mkdir()
    shutil.copy2(ROOT / "_quarto.yml", staged / "_quarto.yml")
    shutil.copytree(ROOT / "_extensions", staged / "_extensions")
    shutil.copytree(ROOT / "assets", staged / "assets")
    (staged / "docs").mkdir()
    shutil.copy2(ROOT / "docs/references.bib", staged / "docs/references.bib")
    shutil.copytree(LESSON, staged / "docs/06b-automacao-testes-funcionais")

    result = subprocess.run(
        ["quarto", "render", "docs/06b-automacao-testes-funcionais/index.qmd"],
        cwd=staged,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, f"Falha ao renderizar: {result.stderr}"

    rendered_html = (staged / "_site/docs/06b-automacao-testes-funcionais/index.html").read_text(encoding="utf-8")
    for image_name in (
        "piramide-testes-selenium.png",
        "arquitetura-papel-selenium.png",
        "mapa-localizadores-dom.png",
        "sincronizacao-webdriverwait.png",
        "faker-dados-sinteticos.png",
    ):
        assert f'<img src="../../assets/images/06b-automacao-testes-funcionais/{image_name}"' in rendered_html
        assert (staged / "_site/assets/images/06b-automacao-testes-funcionais" / image_name).is_file()

    assert "globalThis.qpyodideCellDetails = [" in rendered_html
    assert "FormularioContatoTest" in rendered_html
    assert "FormularioComFakerTest" in rendered_html
    assert "selenium-pyodide-bridge.js" in rendered_html


def test_slides_and_code_examples_integrity():
    slides = (LESSON / "slides.qmd").read_text(encoding="utf-8")
    fragment = (LESSON / "_exemplos-codigo.html").read_text(encoding="utf-8")

    examples = re.findall(
        r'<template id="codigo-(\d+)"[^>]*><pre><code>(.*?)</code></pre></template>',
        fragment,
        re.S,
    )
    assert [num for num, _ in examples] == ["1", "2", "3", "4"]
    decoded = [html.unescape(re.sub(r"<[^>]+>", "", code)).strip() for _, code in examples]
    assert decoded[0] == (MATERIALS / "locators.html").read_text(encoding="utf-8").strip()
    assert decoded[1] == (MATERIALS / "exemplo_locators.py").read_text(encoding="utf-8").strip()
    assert "class FormularioContatoTest(unittest.TestCase):" in decoded[2]
    assert decoded[3] == (MATERIALS / "exemplo_faker.py").read_text(encoding="utf-8").strip()

    targets = re.findall(r'data-code-example="(codigo-\d+)"', slides)
    assert set(targets) == {"codigo-1", "codigo-2", "codigo-3", "codigo-4"}
    assert "custom-tooltip" in slides and "tooltip-box" in slides
    assert not re.search(r'<span[^>]*\btitle="', slides)

    slide_images = set(
        re.findall(r"\.\./\.\./assets/images/06b-automacao-testes-funcionais/[^)\s\"'<>]+\.png", slides)
    )
    assert len(slide_images) == 5
    for rel in slide_images:
        assert (LESSON / rel).is_file(), f"Imagem ausente nos slides: {rel}"


def test_slides_code_examples_modal_interactions(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    fragment = (LESSON / "_exemplos-codigo.html").read_text(encoding="utf-8")
    fixture = tmp_path / "slides_modal.html"
    fixture.write_text(
        '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
        f'<link rel="stylesheet" href="{(ROOT / "assets/css/code-examples.css").as_uri()}">'
        '<a id="trigger" href="#codigo-1" data-code-example="codigo-1">Ver código completo</a>'
        + fragment
        + f'<script src="{(ROOT / "assets/js/code-examples.js").as_uri()}"></script></html>',
        encoding="utf-8",
    )

    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(fixture.as_uri())

        page.locator("#trigger").click()
        dialog = page.locator("#code-examples-dialog")
        assert dialog.is_visible()
        for cid in ("codigo-1", "codigo-2", "codigo-3", "codigo-4"):
            page.locator("#code-examples-select").select_option(cid)
            assert page.locator("#code-examples-content code span").count() > 0

        page.get_by_role("button", name="Expandir janela", exact=True).click()
        page.keyboard.press("Escape")
        assert not dialog.is_visible()
        assert not errors
        browser.close()


def test_laboratory_structure_present():
    lab = (LESSON / "laboratorio.qmd").read_text(encoding="utf-8")
    for heading in (
        "## 1. Objetivos de aprendizagem",
        "## 2. Pré-requisitos e materiais necessários",
        "## 3. Etapas práticas",
        "## 4. Evidências esperadas",
        "## 5. Critérios de conclusão",
        "## 6. Referências e materiais relacionados",
    ):
        assert heading in lab
    for ref in ("exemplo_locators.py", "exemplo_faker.py", "locators.html", "@amaralSpecsSCGP2026"):
        assert ref in lab


def test_selenium_bridge_dom_interactions(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    fixture = tmp_path / "workbench.html"
    fixture.write_text(
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        f'<link rel="stylesheet" href="{(ROOT / "assets/css/styles.css").as_uri()}">'
        "</head><body class=\"quarto-dark\">"
        '<section id="selenium-live-workbench" class="selenium-live-workbench">'
        '<div class="selenium-live-toolbar">'
        '<div class="selenium-live-meta">'
        '<code id="selenium-preview-url" class="selenium-live-url">file:///home/pyodide/locators.html</code>'
        '<span id="selenium-preview-status" class="selenium-live-status" data-state="ready">Pronto</span>'
        "</div>"
        '<div class="selenium-live-actions">'
        '<button type="button" id="selenium-preview-pin" class="selenium-live-btn" aria-pressed="false">Fixar prévia ao rolar</button>'
        '<button type="button" id="selenium-preview-reset" class="selenium-live-btn">Restaurar formulário</button>'
        "</div></div>"
        '<iframe id="selenium-target-frame" class="selenium-live-frame"></iframe>'
        "</section>"
        f'<script src="{(ROOT / "assets/js/selenium-pyodide-bridge.js").as_uri()}"></script>'
        "</body></html>",
        encoding="utf-8",
    )

    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(fixture.as_uri())

        resultado = page.evaluate(
            """() => {
                const b = window.__vvtsSeleniumBridge;
                b.openUrl("file:///home/pyodide/locators.html");

                const fname = b.findNodes(null, "id", "fname")[0];
                b.clearElement(fname);
                b.sendKeysToElement(fname, "Ada");

                const lname = b.findNodes(null, "name", "lname")[0];
                b.clearElement(lname);
                b.sendKeysToElement(lname, "Lovelace");

                const female = b.findNodes(null, "css selector", "input[name='gender'][value='f']")[0];
                b.clickElement(female);

                const newsletter = b.findNodes(
                    null,
                    "xpath",
                    "//label[normalize-space()='Newsletter:']/following-sibling::input"
                )[0];
                b.clickElement(newsletter);

                const infoCount = b.findNodes(null, "class name", "information").length;
                const linkTags = b.findNodes(null, "tag name", "a").map(el => b.elementText(el));
                const exactLink = b.findNodes(null, "link text", "Selenium Official Page")[0];
                const href = b.getAttributeValue(exactLink, "href");
                const partialText = b.elementText(b.findNodes(null, "partial link text", "Official")[0]);

                const submitBtn = b.findNodes(null, "css selector", "button[type='submit']")[0];
                b.clickElement(submitBtn);

                const resultText = b.elementText(b.findNodes(null, "id", "resultado")[0]);
                return { infoCount, linkTags, href, partialText, resultText };
            }"""
        )

        assert resultado == {
            "infoCount": 2,
            "linkTags": ["Selenium Official Page"],
            "href": "https://www.selenium.dev/",
            "partialText": "Selenium Official Page",
            "resultText": "Enviado: Ada Lovelace; gênero: f; newsletter: sim.",
        }

        page.locator("#selenium-preview-pin").click()
        assert page.locator("#selenium-live-workbench").evaluate("el => el.classList.contains('is-pinned')")
        assert page.locator("#selenium-preview-pin").get_attribute("aria-pressed") == "true"

        page.locator("#selenium-preview-reset").click()
        reset_state = page.evaluate(
            """() => {
                const b = window.__vvtsSeleniumBridge;
                return {
                    fname: b.getAttributeValue(b.findNodes(null, "id", "fname")[0], "value"),
                    lname: b.getAttributeValue(b.findNodes(null, "name", "lname")[0], "value"),
                    resultado: b.elementText(b.findNodes(null, "id", "resultado")[0])
                };
            }"""
        )
        assert reset_state == {
            "fname": "Jane",
            "lname": "Doe",
            "resultado": "Resultado e interações aparecerão aqui.",
        }
        assert not errors
        browser.close()
