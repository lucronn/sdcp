"""Exercise the actual spectator in Chrome against a controllable eight-slot publisher."""
import argparse
import io
import json
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zlib import crc32

from PIL import Image
from playwright.sync_api import sync_playwright


def check(template):
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        root = Path(temp)
        (root / 'index.html').write_bytes(template.read_bytes())
        stalled_request = threading.Event()
        class Handler(SimpleHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_GET(self):
                if self.path == '/status.json' and stalled_request.is_set():
                    time.sleep(5)
                super().do_GET()
            def copyfile(self, *args):
                try: super().copyfile(*args)
                except (BrokenPipeError, ConnectionResetError): pass
        http = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=root))
        threading.Thread(target=http.serve_forever, daemon=True).start()
        mode_checks = []
        def publish(value):
            tmp = root / 'updated.json'
            tmp.write_text(json.dumps(value))
            tmp.replace(root / 'status.json')
        def observation(turn, frame, *, session='first', mismatch=False):
            slot = f'frame-{turn%8}.jpg'
            image = io.BytesIO()
            Image.new('RGB', (64, 48), (124, 22, 68)).save(image, 'JPEG')
            data = image.getvalue()
            (root / slot).write_bytes(data)
            state = dict(phase='Playing', turn=turn, seconds=turn / 10, frame=frame,
                         image=slot, image_crc32=(crc32(data) + int(mismatch)) % 2**32,
                         point=[10,20], keys=[], width=64, height=48, decision_ms=2, action='skip')
            if session: state['session'] = session
            publish(state)
        browser = pw.chromium.launch(channel='chrome')
        page = browser.new_page()
        def expect_mode(suffix, timeout=1600):
            page.locator('#mode').filter(has_text=suffix).wait_for(timeout=timeout)
            mode_checks.append(suffix)
        observation(1, 4)
        page.goto(f'http://127.0.0.1:{http.server_port}/')
        page.evaluate("""() => {
            const mode = document.querySelector('#mode');
            window.labels = [];
            new MutationObserver(() => window.labels.push([mode.textContent, performance.now()]))
                .observe(mode, {childList:true});
        }""")
        expect_mode('Checking for progress')
        expect_mode('Last received observation', 4800)
        observation(2, 8)
        expect_mode('Checking for progress')
        observation(3, 12)
        expect_mode('Live agent observations')
        prior = page.locator('#frame').get_attribute('src')
        observation(11, 44, mismatch=True)
        page.wait_for_timeout(500)
        assert page.locator('#frame').get_attribute('src') == prior
        stalled_request.set()
        expect_mode('Last received observation', 4300)
        labels = page.evaluate('window.labels')
        last_live = next(t for name,t in reversed(labels) if 'Live agent' in name)
        last_stall = next(t for name,t in reversed(labels) if 'Last received' in name)
        stall = (last_stall - last_live) / 1000
        assert 3.9 <= stall <= 4.6, stall
        assert page.locator('#mark').is_hidden()
        stalled_request.clear()
        observation(12, 48, session='second')
        expect_mode('Checking for progress', 5500)
        observation(13, 52, session='second')
        expect_mode('Live agent observations')
        observation(1, 3, session='second')
        expect_mode('Checking for progress')
        observation(1, 4, session=None)
        page.wait_for_timeout(350)
        observation(2, 8, session=None)
        expect_mode('Live agent observations')
        complete = dict(phase='Complete', replay='example.webm', turn=2, errors=0)
        publish(complete)
        expect_mode('Completed Kaggle practice · Session replay')
        assert page.locator('#frame').is_hidden() and page.locator('#replay').is_visible()
        tag = '<script id="recorded-run" type="application/json">'
        archive = template.read_text().replace(tag+'</script>', tag+json.dumps(complete)+'</script>', 1)
        (root / 'saved.html').write_text(archive)
        publish(dict(phase='Playing'))
        page.goto(f'http://127.0.0.1:{http.server_port}/saved.html')
        expect_mode('Completed Kaggle practice · Session replay')
        assert page.locator('#replay').is_visible()
        http.shutdown()
        return {'mode_checks': mode_checks, 'stall_after_seconds':round(stall,3),
                'held_request_seconds':5, 'overwritten_slot_kept_last_image':True,
                'unchanged_jpeg_with_advancing_game_clock_accepted':True}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('template', type=Path)
    parser.add_argument('--receipt',type=Path)
    args = parser.parse_args()
    result = json.dumps(check(args.template),indent=2)
    if args.receipt: args.receipt.write_text(result+'\n')
    print(result)
