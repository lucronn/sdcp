"""Compare all eight browser results with the original Linux measurements."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "site/appearance-choice/decisions.json"


def check(url):
    cases = json.loads(DATA.read_bytes())["cases"]
    with sync_playwright() as api:
        browser = api.chromium.launch(channel="chrome", headless=True)
        for width in (390, 1280):
            page = browser.new_page(viewport={"width":width,"height":850})
            failures = []
            page.on("pageerror", lambda error: failures.append(str(error)))
            page.goto(url)
            for r in cases:
                page.locator(f'button[value="{r["word"]}"]').click()
                page.locator("#route").select_option(r["route"])
                page.wait_for_function("""([word, frame]) => document.querySelector('#result').textContent.startsWith(word+' ·')
                    && document.querySelector('#frame').textContent.includes('decision frame '+frame+' ·')""",
                    arg=[r["word"], r["frame"]])
                texts = page.locator(".reference span").all_text_contents()
                assert sorted(texts) == ["Pixels changed", "Pixels match"]
                assert ", ".join(map(str,r["point"])) in page.locator("#result").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            controls = page.evaluate("""async () => { const {unique} = await import('./replay.js');
                return [[true,true], [false,false], [true,false], [false,true]].map(unique); }""")
            assert controls == [None,None,0,1] and not failures
            page.close()
        browser.close()
    print("Both layouts, all eight camera routes and four selection controls passed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("url")
    check(cli.parse_args().url)
