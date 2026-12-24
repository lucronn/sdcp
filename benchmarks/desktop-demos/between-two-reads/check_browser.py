"""Verify the public matcher, original pixels and word-selection controls in Chrome."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[3]/'site'


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(base):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome",headless=True)
        for width in (380,1280):
            page = browser.new_page(viewport={"width":width,"height":900})
            errors = []
            page.on('pageerror',lambda err: errors.append(str(err)))
            page.goto(base.rstrip('/')+'/#orbit-436')
            page.get_by_text('No match for “orbit”',exact=True).wait_for()
            assert page.locator('#clock').inner_text().startswith('Frame 436')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('#case').select_option('flint')
            assert not page.locator('#middle').is_visible()
            page.locator('#reveal').click()
            page.get_by_text('No match for “flint”',exact=True).wait_for()
            page.locator('#next').click()
            page.get_by_text('Confirmed “flint”',exact=True).wait_for()
            page.locator('#target').select_option('orbit')
            page.get_by_text('No match for “orbit”',exact=True).wait_for()
            if width == 1280:
                counts = page.evaluate("""async () => {
                  const {loadMatcher} = await import('./matcher.js');
                  const match = await loadMatcher();
                  const {cases} = await (await fetch('readings.json')).json();
                  let fields=0, wrong=0, confirmed=0;
                  for (const row of cases) for (const shot of row.sequence) {
                    for (const target of cases) {
                      const accepted = await match(row,shot,target);
                      if (accepted !== (row===target && shot.state==='present')) {
                        throw Error(row.word+' '+shot.frame+' '+target.word);
                      }
                      if (row!==target) wrong++;
                      if (accepted) confirmed++;
                    }
                    fields++;
                  }
                  return {fields,wrong,confirmed};
                }""")
                assert counts['fields']==165 and counts['wrong']==1155
                print(counts)
            assert not errors, errors
            print(f'{width}px Chrome controls and native PNGs passed')
            page.close()
        browser.close()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--url')
    args = cli.parse_args()
    if args.url:
        check(args.url)
    else:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietFiles,directory=SITE)) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                check(f'http://127.0.0.1:{server.server_port}/word-history/')
            finally:
                server.shutdown()
