"""Capture the real local Streamlit controls with Chrome through CDP."""

import asyncio
import base64
import json
from pathlib import Path
from subprocess import DEVNULL, Popen
import sys
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import URLError
from urllib.request import urlopen

from websockets.asyncio.client import connect

HERE = Path(__file__).resolve().parents[1]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 8767
CDP = 8768


def wait_url(url):
    for _ in range(80):
        try:
            with urlopen(url, timeout=2) as response:
                return response.read()
        except (OSError, URLError):
            sleep(0.25)
    raise RuntimeError(f"Unavailable local service: {url}")


async def take(target):
    async with connect(target, max_size=20 * 1024 * 1024) as connection:
        sequence = 0

        async def call(method, **parameters):
            nonlocal sequence
            sequence += 1
            await connection.send(json.dumps({"id": sequence, "method": method, "params": parameters}))
            while True:
                reply = json.loads(await connection.recv())
                if reply.get("id") == sequence:
                    if "error" in reply:
                        raise RuntimeError(reply["error"])
                    return reply["result"]

        async def js(source):
            result = await call("Runtime.evaluate", expression=source, returnByValue=True)
            if "exceptionDetails" in result:
                raise RuntimeError(result["exceptionDetails"])
            return result["result"].get("value")

        async def wait_for(text):
            for _ in range(120):
                if await js(f"document.body.innerText.includes({json.dumps(text)})"):
                    return
                await asyncio.sleep(0.3)
            raise RuntimeError(f"Missing browser text: {text}")

        async def snapshot(name):
            await asyncio.sleep(0.7)
            data = await call("Page.captureScreenshot", format="png")
            (HERE / f"captures/{name}.png").write_bytes(base64.b64decode(data["data"]))

        await call("Emulation.setDeviceMetricsOverride", width=1440, height=1080, deviceScaleFactor=1, mobile=False)
        await call("Page.navigate", url=f"http://127.0.0.1:{PORT}")
        await wait_for("Explore formal capacity")
        await snapshot("objectives")
        for _ in range(40):
            clicked = await js("""(() => {
                const button = [...document.querySelectorAll('button')].find(
                    e => e.textContent.includes('Explore formal capacity') && !e.disabled);
                if (!button) return false;
                button.click();
                return true;
            })()""")
            if clicked:
                break
            await asyncio.sleep(0.25)
        else:
            raise RuntimeError("Explore formal capacity button was unavailable")
        await wait_for("Measured after exploration")
        await js("""[...document.querySelectorAll('h3')].find(e => e.innerText.includes('Capacity assessment')).scrollIntoView()""")
        await snapshot("measured-capacity")
        await js("""[...document.querySelectorAll('h3')].find(e => e.innerText.includes('Benchmark evaluation')).scrollIntoView()""")
        await snapshot("benchmark-evaluation")


def main():
    with TemporaryDirectory(prefix="kgrag-bis-c-chrome-") as profile, (HERE / "traces/capture-app.log").open("w") as log:
        server = Popen([sys.executable, "-m", "streamlit", "run", str(HERE / "controles/capture_app.py"),
                        "--server.headless", "true", "--server.port", str(PORT),
                        "--server.address", "127.0.0.1", "--browser.gatherUsageStats", "false"],
                       stdout=log, stderr=log)
        browser = None
        try:
            wait_url(f"http://127.0.0.1:{PORT}/_stcore/health")
            browser = Popen([CHROME, "--headless=new", f"--remote-debugging-port={CDP}",
                             f"--user-data-dir={profile}", "--no-first-run", "--disable-background-networking",
                             "about:blank"], stdout=DEVNULL, stderr=DEVNULL)
            pages = json.loads(wait_url(f"http://127.0.0.1:{CDP}/json/list"))
            asyncio.run(take(next(page["webSocketDebuggerUrl"] for page in pages if page["type"] == "page")))
        finally:
            if browser is not None:
                browser.terminate()
                browser.wait()
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()
