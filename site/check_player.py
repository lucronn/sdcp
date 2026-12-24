"""Open the journal, the featured replay and every recording in the latest milestone."""
import argparse
from contextlib import contextmanager, suppress
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import time_ns

from playwright.sync_api import sync_playwright
from RangeHTTPServer import RangeRequestHandler


@contextmanager
def serve(target):
    if target.startswith(("http://", "https://")):
        yield target.rstrip("/") + "/"
        return
    directory = Path(target).resolve(strict=True)
    class Handler(RangeRequestHandler):
        def log_message(self, *args):
            pass
        def copyfile(self, source, outputfile):
            # Closing a replay cancels any byte range the browser is still fetching.
            with suppress(BrokenPipeError, ConnectionResetError):
                super().copyfile(source, outputfile)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=directory)) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def play_latest_recordings(page):
    latest = page.locator(".latest a")
    milestone = latest.get_attribute("href")
    latest.click()
    entry = page.locator(milestone)
    entry.locator("summary").wait_for()
    recordings = entry.locator("a[data-play]").evaluate_all(
        "(links) => [...new Set(links.map(link => link.dataset.play))]"
    )
    manifest = page.locator("#progress-catalog").evaluate(
        "(element) => JSON.parse(element.textContent).milestones[0].recordings"
    )
    assert set(recordings) == set(manifest), (recordings, manifest)
    for recording in recordings:
        link = entry.locator(f'a[data-play="{recording}"]').first
        if not link.is_visible():
            entry.locator("details.all-recordings:not([open]) > summary").click()
        link.click()
        page.wait_for_function("""() => {
            const video = document.querySelector('dialog[open] video');
            if (video) return video.videoWidth > 0 && (video.currentTime > 0 || video.ended);
            return document.querySelector('dialog[open] img')?.naturalWidth > 0;
        }""")
        page.locator("#close").click()
        page.locator("dialog[open]").wait_for(state="hidden")
    return len(recordings)


def check_bookmarks(page, url):
    page.goto(url + "#latest", wait_until="domcontentloaded")
    latest = page.locator(".latest a").get_attribute("href")
    page.wait_for_function("id => document.getElementById(id)?.open", arg=latest[1:])
    assert page.evaluate("location.hash") == "#latest"

    page.goto(url + "#latest-replay", wait_until="domcontentloaded")
    feature = page.locator(".featured")
    if feature.count():
        recording = feature.get_attribute("data-play")
        page.wait_for_function("""id => {
            const data = JSON.parse(document.getElementById("progress-catalog").textContent);
            const expected = data.recordings.find(record => record.id === id);
            const view = document.querySelector("dialog[open] video, dialog[open] img");
            return expected && view?.src === new URL(expected.url, document.baseURI).href &&
                (view.readyState >= 2 || view.naturalWidth > 0);
        }""", arg=recording)
    else:
        page.locator('[data-section="replays"][aria-current]').wait_for()
    assert page.evaluate("location.hash") == "#latest-replay"


def check_selected_demos(page, url):
    page.goto(url + "#demos", wait_until="domcontentloaded")
    page.locator('[data-section="milestones"][aria-current]').wait_for()
    demos = page.locator("#demos a[data-play]").all()
    assert demos, "The homepage has no selected demonstrations"
    for link in demos:
        recording = link.get_attribute("data-play")
        assert link.get_attribute("href") == "#" + recording
        link.click()
        page.wait_for_function("""id => {
            const video = document.querySelector('dialog[open] video');
            return location.hash === '#' + id && video?.videoWidth > 0 && video.currentTime > 0;
        }""", arg=recording)
        evidence = page.locator('#player-links a[href^="#milestone-"]').first
        target = evidence.get_attribute("href")
        assert page.locator(f'{target} a[data-play="{recording}"]').count(), target
        page.locator("#close").click()
        page.wait_for_function("location.hash === '#demos' && !document.querySelector('dialog[open]')")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    print("Played", len(demos), "selected demonstrations with links to their milestones")


def check_recorded_moment(page, url):
    cue = page.locator('details a[data-play][href*="?t="]').first
    if not cue.count():
        return
    moment = cue.get_attribute("href")
    start = float(moment.rsplit("=", 1)[1])
    milestone = cue.evaluate("a => a.closest('details').id")
    at_moment = """start => {
        const v = document.querySelector('dialog[open] video');
        return v && v.readyState >= 2 && !v.seeking && Math.abs(v.currentTime - start) < 1.5;
    }"""
    page.goto(url + moment, wait_until="domcontentloaded")
    page.wait_for_function(at_moment, arg=start)
    page.goto(url + "#" + milestone, wait_until="domcontentloaded")
    cue.click()
    page.wait_for_function(at_moment, arg=start)
    assert page.evaluate("location.hash") == moment
    page.locator("#close").click()
    page.wait_for_function("id => location.hash === '#' + id && !document.querySelector('dialog[open]')", arg=milestone)
    print("Opened the recorded moment by permalink and journal link at", start, "seconds")


def check_release_bookmark(page, url):
    film = page.locator("#progress-catalog").evaluate(
        "el => JSON.parse(el.textContent).recordings.find(r => r.aliases?.length && r.kind === 'Video' && r.seconds > 3)"
    )
    if not film:
        return
    address = "#" + film["aliases"][0] + "?t=2"
    page.goto(url + address, wait_until="domcontentloaded")
    page.wait_for_function("""src => {
        const v = document.querySelector('dialog[open] video');
        return v && v.readyState >= 2 && !v.seeking && Math.abs(v.currentTime - 2) < 1
            && v.currentSrc === new URL(src + '#t=2', document.baseURI).href;
    }""", arg=film["url"])
    assert page.evaluate("location.hash") == address
    print("Opened a duplicate release's replay bookmark at two seconds")


def check_working_footage(page, base):
    total = page.locator("#progress-catalog").evaluate(
        "el => JSON.parse(el.textContent).recordings.filter(r => r.working).length"
    )
    if not total:
        return
    page.goto(base + "#working-footage", wait_until="domcontentloaded")
    scope = page.locator("#recording-scope")
    assert scope.input_value() == "working"
    first = page.locator("#replays article:not([hidden]) a").first
    movie = first.get_attribute("data-play")
    assert page.locator("#progress-catalog").evaluate(
        "(el,id) => JSON.parse(el.textContent).recordings.find(r=>r.id===id).working", movie
    )
    first.click()
    page.wait_for_function("""() => {
        const v = document.querySelector('dialog[open] video');
        return (v && (v.currentTime > 0 || v.ended)) || document.querySelector('dialog[open] img')?.naturalWidth;
    }""")
    page.locator("#close").click()
    page.wait_for_function("() => location.hash === '#working-footage' && !document.querySelector('dialog[open]')")
    scope.select_option("milestones")
    page.wait_for_function("() => location.hash === '#milestone-recordings'")
    first = page.locator("#replays article:not([hidden]) a").first
    assert page.locator("#progress-catalog").evaluate(
        "(el,id) => JSON.parse(el.textContent).recordings.find(r=>r.id===id).entries.length>0",
        first.get_attribute("data-play")
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    print("Filtered", total, "working recordings and played a fixture recording")


def check_pad_reader(page, base):
    page.goto(base.split("?")[0].rstrip("/")+"/pad-reader/",wait_until="domcontentloaded")
    page.get_by_role("button",name="Title fragment").wait_for()
    assert page.locator("#fill").inner_text()=="41 / 170 pixels"
    assert page.locator("#connected").inner_text()=="0 pixels"
    page.get_by_role("button",name="Revised reader").click()
    assert page.locator('.region[data-rejected="true"]').count()==1
    page.get_by_role("button",name="Upper-left pad").click()
    assert page.locator("#connected").inner_text()=="386 pixels"
    page.get_by_role("button",name="Previous reader").click()
    assert page.locator('.region[data-rejected="true"]').count()==0
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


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
                page.locator("#close").click()
                page.locator("dialog[open]").wait_for(state="hidden")
            count = play_latest_recordings(page)
            check_recorded_moment(page, url)
            check_release_bookmark(page, url)
            check_working_footage(page, url)
            check_bookmarks(page, url)
            check_selected_demos(page, url)
            check_pad_reader(page, base)
            assert not requests, requests
            print(f"{width}px: searched the journal and played the feature and {count} latest recordings without requesting the catalog")
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Built site directory or public URL")
    check(parser.parse_args().target)
