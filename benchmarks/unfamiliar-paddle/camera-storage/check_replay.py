"""Exercise the shipped replay in Chrome and independently hash the displayed canvas."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

SITE=Path(__file__).resolve().parents[3]/'site'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(base):
    result={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        for width in (1280,380):
            page=browser.new_page(viewport=dict(width=width,height=920))
            errors=[]
            fetched=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:fetched.append(urlparse(r.url).path))
            page.goto(base.rstrip('/')+'/#frame-4946')
            def wait(tick):
                page.wait_for_function('n => { const s=document.querySelector("#state"); return s.dataset.frame===String(n) || s.textContent.includes("failed"); }',arg=tick,timeout=12000)
                assert page.locator('#state').get_attribute('data-frame')==str(tick),page.locator('#state').inner_text()
            wait(4946)
            manifest=page.evaluate("async () => (await fetch('camera.json')).json()")
            hashes=0
            if width==1280:
                for i,row in enumerate(manifest['frames']):
                    if i:
                        page.locator('#next').click()
                    wait(row['frame'])
                    original=page.evaluate("""async()=>{const c=document.querySelector('#picture');
                      const rgba=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                      const rgb=new Uint8Array(c.width*c.height*3);
                      for(let i=0;i<c.width*c.height;i++){rgb[i*3]=rgba[i*4];rgb[i*3+1]=rgba[i*4+1];rgb[i*3+2]=rgba[i*4+2];}
                      const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',rgb));
                      return Array.from(hash,b=>b.toString(16).padStart(2,'0')).join('');}""")
                    assert original==row['rgb']
                    hashes+=1
                page.locator('#back').click()
                wait(4985)
                page.locator('#play').click()
                wait(4986)
                assert page.locator('#next').is_disabled()
            else:
                page.locator('#next').click()
                wait(4947)
                page.locator('#back').click()
                wait(4946)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            requests=[p for p in fetched if '/updates/' in p]
            assert len(requests)==len(set(requests)) and not any(p.endswith(('.jpg','.png')) for p in fetched)
            result[str(width)]=dict(original_canvas_hashes=hashes,update_requests=len(requests),full_jpeg_requests=0,
                                    page_errors=errors)
            page.close()
        result['chrome']=browser.version
        browser.close()
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url')
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    if args.url:
        result=check(args.url)
    else:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=SITE)) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                result=check(f'http://127.0.0.1:{server.server_port}/camera-replay/')
            finally:
                server.shutdown()
                thread.join()
    print(json.dumps(result))
    if args.output:
        args.output.write_text(json.dumps(result,indent=2)+'\n')
