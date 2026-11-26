"""Headless local Chrome smoke, screenshots and browser timings."""
from contextlib import contextmanager
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter, sleep
import urllib.request

from playwright.sync_api import sync_playwright, expect

FIXTURE = Path(__file__).resolve().parents[1]
ROOT = FIXTURE.parent
PREVIOUS = ROOT / "essai-09-pattern-extraction/integration"
MANIFEST = json.loads((PREVIOUS / "manifest.json").read_text())
REFERENCES = json.loads((PREVIOUS / "resultats.json").read_text())
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


@contextmanager
def server(name, port, preload):
    args = [sys.executable, "-m", "enabling_kgrag.cli", "explore", "--port", str(port)]
    if preload:
        args.extend(["--kg", str(ROOT / MANIFEST["entrees"][name]["fichier_relatif_au_depot"]),
                     "--catalogue", str(PREVIOUS / "catalogues" / (name + ".json.gz"))])
    start = perf_counter()
    with (FIXTURE / "traces" / f"server-{name}.log").open("w") as log:
        # Start a new group so cleanup also covers the nested Streamlit process.
        proc = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
        url = f"http://127.0.0.1:{port}"
        try:
            for _ in range(200):
                try:
                    with urllib.request.urlopen(url + "/_stcore/health", timeout=.5) as response:
                        if response.read().strip() == b"ok":
                            break
                except OSError:
                    sleep(.05)
                if proc.poll() is not None:
                    raise RuntimeError(f"Local server exited for {name}")
            else:
                raise RuntimeError(f"Local server did not become ready for {name}")
            yield url, perf_counter() - start, proc.pid
        finally:
            import os
            import signal
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)


def nav(page, name):
    page.get_by_text(name, exact=True).first.click()
    expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible(timeout=40000)


def rss(pid):
    # Include browser separately? This measures Python wrapper and Streamlit child only.
    rows = subprocess.check_output(["ps", "-axo", "pid=,ppid=,rss="], text=True)
    pids = {pid}
    values = [tuple(map(int, row.split())) for row in rows.splitlines() if row.strip()]
    for child, parent, _ in values:
        if parent == pid:
            pids.add(child)
    return sum(memory for child, _, memory in values if child in pids) * 1024


def exercise(browser, name, port):
    with server(name, port, preload=name != "org") as (url, launch, pid):
        context = browser.new_context(viewport={"width": 1440, "height": 1050}, accept_downloads=True)
        page = context.new_page()
        errors = []
        remote = []
        page.on("pageerror", lambda err: errors.append(str(err)))

        def local_only(route):
            if route.request.url.startswith(url + "/"):
                route.continue_()
            else:
                remote.append(route.request.url)
                route.abort()

        page.route(re.compile("^https?:"), local_only)
        start = perf_counter()
        page.goto(url)
        expect(page.get_by_role("heading", name="Knowledge Graph Overview")).to_be_visible(timeout=60000)
        if name == "org":
            expect(page.get_by_text("Load local RDF or a catalogue")).to_be_visible()
            inputs = page.locator('input[type=file]')
            inputs.nth(0).set_input_files(ROOT / MANIFEST["entrees"][name]["fichier_relatif_au_depot"])
            inputs.nth(2).set_input_files(PREVIOUS / "catalogues/org.json.gz")
            page.get_by_role("button", name="Load files").click()
        expect(page.get_by_text("The loaded graph matches the catalogue fingerprint.")).to_be_visible(timeout=60000)
        overview_time = perf_counter() - start
        start = perf_counter()
        nav(page, "Semantic Pattern Catalogue")
        expect(page.get_by_role("button", name="Inspect", exact=True).first).to_be_visible(timeout=40000)
        catalogue_time = perf_counter() - start
        if name != "org-negatif":
            page.screenshot(path=FIXTURE / "captures" / f"{name}-catalogue.png")
        target = REFERENCES["graphs"][name]["references"]["ORG" if name.startswith("org") else "N04"]["id"]
        search = page.get_by_role("textbox", name="Search identifiers, URIs or labels")
        start = perf_counter()
        search.fill(target)
        search.press("Enter")
        expect(page.get_by_text("1 matching patterns · Page 1 of 1")).to_be_visible(timeout=30000)
        filter_time = perf_counter() - start
        page.get_by_role("button", name="Select", exact=True).click()
        start = perf_counter()
        page.get_by_role("button", name="Inspect", exact=True).click()
        graph = page.frame_locator("iframe").first
        expect(graph.locator('#network[data-ready="true"]')).to_be_visible(timeout=30000)
        render_time = perf_counter() - start
        embedded = page.locator("iframe").first.element_handle().content_frame()
        before = embedded.evaluate("graph.zoom()")
        graph.get_by_role("button", name="Zoom in").click()
        assert embedded.evaluate("graph.zoom()") > before
        graph.get_by_role("button", name="Fit graph").click()
        point = embedded.evaluate("graph.nodes()[0].renderedPosition()")
        graph.locator("#network").click(position=point)
        expect(graph.locator("#detail")).to_contain_text('"kind"')
        data = json.loads(graph.locator("#motif-data").text_content())
        assert sum("source" in x["data"] for x in data) == (3 if name.startswith("org") else 5)
        if name != "org-negatif":
            page.locator("[data-testid=stMain]").evaluate("(el) => { el.scrollTop = 0; }")
            page.screenshot(path=FIXTURE / "captures" / f"{name}-inspector.png")
        start = perf_counter()
        page.get_by_role("button", name="Recalculate support").click()
        expect(page.get_by_text("Operation complete.", exact=True)).to_be_visible(timeout=25000)
        expect(page.get_by_text("Last recount · whole motif")).to_be_visible(timeout=25000)
        recount_time = perf_counter() - start
        page.get_by_role("button", name="Open evidence").click()
        expect(page.get_by_text("Witness verification · verified")).to_be_visible()
        expect(graph.locator('#network[data-ready="true"]')).to_be_visible(timeout=30000)
        if name == "org":
            page.screenshot(path=FIXTURE / "captures" / "org-evidence.png")
            page.get_by_role("button", name="Reconstruct bounded proofs").click()
            expect(page.get_by_text(re.compile(r"\d+ reconstructed bindings"))).to_be_visible(timeout=25000)
        nav(page, "Dataset Composer")
        with page.expect_download() as event:
            page.get_by_role("button", name="Export selection JSON").click()
        output = FIXTURE / "controles" / f"selection-{name}.json"
        event.value.save_as(output)
        exported = json.loads(output.read_text())
        assert exported["pattern_ids"] == [target]
        if name == "org":
            # Launch discovery through the UI and verify the cache on the second identical request.
            nav(page, "Knowledge Graph Overview")
            page.get_by_text("Extraction configuration", exact=True).click()
            page.get_by_role("button", name="Run extraction").click()
            expect(page.get_by_text("Operation complete.", exact=True)).to_be_visible(timeout=30000)
            expect(page.get_by_text("The loaded graph matches the catalogue fingerprint.")).to_be_visible()
            click = page.get_by_role("button", name="Run extraction")
            expect(click).to_be_visible(timeout=10000)
            click.click()
            expect(page.get_by_text("Loaded cached extraction for this graph and configuration.")).to_be_visible()
            page.get_by_text("Load local RDF or a catalogue").click()
            inputs = page.locator("input[type=file]")
            inputs.nth(2).set_input_files([])
            inputs.nth(0).set_input_files(ROOT / MANIFEST["entrees"]["org-negatif"]["fichier_relatif_au_depot"])
            page.get_by_role("button", name="Load files").click()
            expect(page.get_by_text("0 selected for dataset composition")).to_be_visible()
            expect(page.get_by_text("The loaded graph matches the catalogue fingerprint.")).not_to_be_visible()
        assert not page.get_by_test_id("stException").count()
        assert not remote, remote
        assert not errors, errors
        memory = rss(pid)
        context.close()
        return {"startup_seconds": launch, "overview_and_load_seconds": overview_time,
                "catalogue_page_seconds": catalogue_time, "filter_seconds": filter_time,
                "inspector_render_seconds": render_time, "worker_recount_seconds": recount_time,
                "python_rss_bytes_end": memory, "external_requests": len(remote),
                "selected_pattern_id": target, "scenario": "upload" if name == "org" else "startup files"}


def main():
    report = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME, headless=True,
                                              args=["--disable-background-networking"])
        try:
            for offset, name in enumerate(("org", "org-negatif", "nobel-small", "nobel")):
                report[name] = exercise(browser, name, 18731 + offset)
                print(name, report[name], flush=True)
                (FIXTURE / "controles/browser.json").write_text(json.dumps(report, indent=2) + "\n")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
