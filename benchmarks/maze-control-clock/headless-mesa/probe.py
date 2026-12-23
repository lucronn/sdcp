"""Report the stock headless browser's renderer without starting a game."""

from argparse import ArgumentParser
import asyncio
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


async def browser_report():
    from gga.browser import chromium_args, chromium_env
    from playwright.async_api import async_playwright

    args = chromium_args(True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, args=args, env=chromium_env(args))
        try:
            await browser.new_page()
            session = await browser.new_browser_cdp_session()
            command = await session.send("Browser.getBrowserCommandLine")
            binary = Path(command["arguments"][0]).resolve(strict=True)
            with binary.open("rb") as stream:
                checksum = file_digest(stream, "sha256").hexdigest()
            graphics = (await session.send("SystemInfo.getInfo"))["gpu"]
            return {
                "architecture": platform.machine(), "browser": browser.version,
                "executable": binary.name, "browser_sha256": checksum,
                "renderer": graphics.get("auxAttributes", {}).get("glRenderer"),
                "webgl": graphics.get("featureStatus", {}).get("webgl"),
            }
        finally:
            await browser.close()


def probe(stage, output):
    from play import MESA, STOCK, ORDERS

    results = {}
    for profile in ORDERS[platform.machine()]:
        name = f"sdcp-maze-probe-{profile}-{os.getpid()}"
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--cap-drop", "ALL",
               "--shm-size", "1g", "--user", f"{os.getuid()}:{os.getgid()}",
               "-v", f"{stage / 'kit'}:/kit:ro", "-v", f"{Path(__file__).resolve()}:/probe.py:ro",
               "-e", "GGA_HEADLESS=1", "-e", "PYTHONPATH=/kit"]
        if profile == "mesa":
            cmd += ["-e", "EGL_PLATFORM=surfaceless"]
        cmd += [MESA if profile == "mesa" else STOCK, "python", "/probe.py", "--inside"]
        start = time.monotonic()
        try:
            results[profile] = json.loads(subprocess.check_output(cmd, text=True, timeout=60))
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "--force", name], stdout=subprocess.DEVNULL, check=False)
            results[profile] = {"error": "No browser report within 60 seconds"}
        except (subprocess.CalledProcessError, ValueError, OSError) as error:
            results[profile] = {"error": str(error)}
        results[profile]["wall_s"] = round(time.monotonic() - start, 3)
    results["workflow_run"] = os.environ.get("GITHUB_RUN_ID")
    output.write_text(json.dumps(results, indent=2) + "\n")
    print(output.read_text(), end="")


if __name__ == "__main__":
    if sys.argv[1:] == ["--inside"]:
        print(json.dumps(asyncio.run(browser_report())))
    else:
        cli = ArgumentParser(description=__doc__)
        cli.add_argument("stage", type=Path)
        cli.add_argument("output", type=Path)
        args = cli.parse_args()
        probe(args.stage.resolve(), args.output)
