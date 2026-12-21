"""Open the journal and its featured replay without a separate catalog response."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import time_ns

from playwright.sync_api import sync_playwright


@contextmanager
def serve(target):
    if target.startswith(("http://", "https://")):
        yield target.rstrip("/") + "/"
        return
    directory = Path(target).resolve(strict=True)
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=directory)) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def check(target):
    with serve(target) as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for width in (390, 1366):
            page = browser.new_page(viewport={"width": width, "height": 850})
            requests = []
            def hold(route):
                requests.append(route.request.url)
                route.abort()
            page.route("**/catalog.json*", hold)
            url = f"{base}?page-check={time_ns()}"
            page.goto(url, wait_until="domcontentloaded")
            page.locator('[data-section="milestones"][aria-current]').wait_for()
            page.locator("#search").fill(page.locator(".latest a").inner_text())
            assert page.locator("#milestones [data-item]:visible").count() > 0
            feature = page.locator(".featured")
            if feature.count():
                recording = feature.get_attribute("data-play")
                page.goto(url+"#"+recording)
                player = page.locator("dialog[open]")
                player.wait_for()
                page.locator("#close").click()
                page.locator(".featured").click()
                if player.locator("video").count():
                    page.wait_for_function("document.querySelector('dialog video')?.currentTime > 0.1")
                else:
                    page.wait_for_function("document.querySelector('dialog img')?.naturalWidth > 0")
            assert not requests, requests
            print(f"{width}px: milestone search and featured media verified with zero catalog requests")
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Built site directory or public URL")
    check(parser.parse_args().target)
