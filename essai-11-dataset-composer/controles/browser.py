"""Exercise Composer with a local Streamlit server and Chrome."""
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

from playwright.sync_api import expect, sync_playwright

from enabling_kgrag import Catalogue
from enabling_kgrag.sampling import validate_plan

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parent
PREVIOUS = ROOT / "essai-10-semantic-pattern-explorer"
sys.path.insert(0, str(PREVIOUS / "controles"))
from browser_smoke import CHROME, nav, rss, server

# Redirect only the server log helper to the current experiment.
import browser_smoke
browser_smoke.FIXTURE = RUN
CATALOGUE = ROOT / "essai-09-pattern-extraction/integration/catalogues/nobel.json.gz"


def main():
    with server("nobel", 8531, preload=True) as (url, launch, pid), sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 1050}, accept_downloads=True)
        page = context.new_page()
        foreign, errors = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("websocket", lambda socket: foreign.append(socket.url)
                if not socket.url.startswith(url.replace("http:", "ws:") + "/") else None)

        def local_only(route):
            if route.request.url.startswith(url + "/"):
                route.continue_()
            else:
                foreign.append(route.request.url)
                route.abort()

        page.route(re.compile("^https?:"), local_only)
        page.goto(url)
        expect(page.get_by_text("The loaded graph matches the catalogue fingerprint.")).to_be_visible(timeout=90000)
        nav(page, "Semantic Pattern Catalogue")
        search = page.get_by_role("textbox", name="Search identifiers, URIs or labels")
        identifier = json.loads((PREVIOUS / "controles/selection-nobel.json").read_text())["pattern_ids"][0]
        search.fill(identifier)
        search.press("Enter")
        expect(page.get_by_text("1 matching patterns · Page 1 of 1")).to_be_visible(timeout=30000)
        page.get_by_role("button", name="Select all matches").click()
        start = perf_counter()
        nav(page, "Dataset Composer")
        expect(page.get_by_text("Allocated structural quota")).to_be_visible(timeout=30000)
        elapsed = perf_counter() - start
        page.get_by_test_id("stSelectbox").filter(has_text="Sampling strategy").locator("input").click()
        page.get_by_role("option", name="custom", exact=True).click()
        weight = page.get_by_role("spinbutton", name=re.compile("Family weight"))
        weight.fill("4")
        weight.press("Enter")
        target = page.get_by_role("spinbutton", name="Target questions")
        target.fill("17")
        target.press("Enter")
        expect(page.get_by_test_id("stMetricValue").get_by_text("17", exact=True)).to_be_visible(timeout=30000)
        page.screenshot(path=RUN / "captures/nobel-ponderation.png")
        download = page.get_by_role("button", name="Export generation plan JSON")
        with page.expect_download() as event:
            download.click()
        location = RUN / "plans/nobel-interface.json"
        event.value.save_as(location)
        plan = validate_plan(Catalogue.load(CATALOGUE), json.loads(location.read_text()))
        assert plan["configuration"]["family_weights"] and list(plan["configuration"]["family_weights"].values()) == [4]
        assert plan["quotas"] == {identifier: 17}
        page.get_by_role("button", name="Inspect", exact=True).click()
        expect(page.get_by_role("heading", name="Pattern Inspector")).to_be_visible()
        nav(page, "Dataset Composer")
        expect(target).to_have_value("17")
        target.fill("3")
        target.press("Enter")
        expect(page.get_by_test_id("stMetricValue").get_by_text("3", exact=True)).to_be_visible(timeout=30000)
        page.locator('input[type=file]').set_input_files(location)
        request = page.get_by_role("button", name="Import JSON")
        expect(request).to_be_enabled(timeout=30000)
        request.click()
        expect(target).to_have_value("17", timeout=30000)
        expect(page.get_by_test_id("stMetricValue").get_by_text("17", exact=True)).to_be_visible(timeout=30000)
        page.locator('input[type=file]').set_input_files(RUN / "plans/nobel-B.json")
        request.click()
        expect(target).to_have_value("1000", timeout=30000)
        expect(page.get_by_test_id("stMetricValue").get_by_text(re.compile(r"^1[\s,]?000$"))).to_be_visible()
        page.get_by_role("heading", name="Structural distributions").evaluate(
            "(heading) => heading.scrollIntoView({block: 'start'})")
        expect(page.get_by_test_id("stDataFrame").first).to_be_in_viewport()
        page.screenshot(path=RUN / "captures/nobel-distributions.png")
        subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "sample", "--catalogue", str(CATALOGUE),
                        "--plan", str(location), "--output", str(RUN / "controles/rejeu-interface.json")], check=True)
        assert json.loads((RUN / "controles/rejeu-interface.json").read_text()) == plan
        nav(page, "Knowledge Graph Overview")
        page.get_by_text("Load local RDF or a catalogue", exact=True).click()
        uploads = page.locator('input[type=file]')
        uploads.nth(0).set_input_files(ROOT / "essai-02-queryfy-local/upstream/org.ttl")
        uploads.nth(2).set_input_files(CATALOGUE.with_name("org.json.gz"))
        page.get_by_role("button", name="Load files").click()
        expect(page.get_by_text("185 catalogue patterns", exact=True)).to_be_visible(timeout=60000)
        expect(page.get_by_text("The loaded graph matches the catalogue fingerprint.")).to_be_visible(timeout=60000)
        nav(page, "Dataset Composer")
        expect(page.get_by_test_id("stMetricValue").get_by_text("0", exact=True)).to_be_visible()
        expect(target).to_have_value("1000")
        page.locator('input[type=file]').set_input_files(location)
        request.click()
        expect(page.get_by_text("Selection is incompatible with the catalogue or graph", exact=True)).to_be_visible()
        assert not foreign and not errors, (foreign, errors)
        report = {"seconds_server_start": launch, "seconds_composer_ready": elapsed,
                  "rss_python_bytes": rss(pid), "external_requests": foreign, "page_errors": errors,
                  "selected": identifier, "quota": 17, "plan_roundtrip": True, "cli_api_ui_parity": True, "kg_switch_rejects_old_plan": True}
        (RUN / "traces/navigateur.json").write_text(json.dumps(report, indent=2) + "\n")
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
