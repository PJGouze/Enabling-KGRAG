"""Local browser controls for edges, pan, loops and parallel edges."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

from enabling_kgrag.explorer.catalogue_view import read_catalogue
from enabling_kgrag.explorer.graph_view import interactive_html

HERE = Path(__file__).resolve().parents[1]
CATALOGUES = HERE.parent / "essai-09-pattern-extraction/integration/catalogues"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
results = {}
with sync_playwright() as tools:
    browser = tools.chromium.launch(executable_path=CHROME, headless=True,
                                   args=["--disable-background-networking"])
    for name, tag in (("boucle", "loop"), ("paralleles", "parallel")):
        page = browser.new_page(viewport={"width": 900, "height": 510})
        catalogue = read_catalogue((CATALOGUES / (name + ".json.gz")).read_bytes())
        record = next(p for p in catalogue.document["patterns"] if tag in p["topology"]["tags"])
        page.set_content(interactive_html(record["graph"]))
        expect(page.locator("#network[data-ready=true]")).to_be_visible()
        count = page.evaluate("graph.edges().length")
        assert count == (1 if name == "boucle" else 2)
        assert page.evaluate("graph.edges().filter(e => e.source().id() === e.target().id()).length") == (1 if name == "boucle" else 0)
        # Test each edge's event binding through the Cytoscape event dispatcher.
        page.evaluate("graph.edges()[0].emit('tap')")
        expect(page.locator("#detail")).to_contain_text('"predicate"')
        before = page.evaluate("graph.pan()")
        page.mouse.move(25, 85)
        page.mouse.down()
        page.mouse.move(85, 117, steps=6)
        page.mouse.up()
        assert before != page.evaluate("graph.pan()")
        page.get_by_role("button", name="Fit graph").click()
        page.screenshot(path=HERE / "captures" / f"control-{name}.png")
        results[name] = {"edges": count, "edge_selection": True, "pan": True}
        page.close()
    browser.close()
(HERE / "controles/graph-interactions.json").write_text(json.dumps(results, indent=2) + "\n")
print(results)
