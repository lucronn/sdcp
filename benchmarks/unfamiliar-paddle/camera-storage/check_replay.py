"""Exercise the shipped replay in Chrome and independently hash the displayed canvas."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from statistics import mean,median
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
        for width,mode,game in ((1280,'changed','river'),(1280,'full','river'),(380,'changed','river'),
                                (1280,'changed','paddle'),(1280,'changed','columns')):
            page=browser.new_page(viewport=dict(width=width,height=920))
            errors=[]
            fetched=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:fetched.append(urlparse(r.url).path))
            first=4946 if game=='river' else 1
            page.goto(base.rstrip('/')+f'/?decode={mode}&game={game}#frame-{first}')
            def wait(tick):
                page.wait_for_function('n => { const s=document.querySelector("#state"); return s.dataset.frame===String(n) || s.textContent.includes("failed"); }',arg=tick,timeout=12000)
                assert page.locator('#state').get_attribute('data-frame')==str(tick),page.locator('#state').inner_text()
            wait(first)
            index_path='camera.json?v=3' if game=='river' else game+'/camera.json?v=3'
            manifest=page.evaluate("async path => (await fetch(path)).json()",index_path)
            hashes=0
            row_counts=[]
            durations=[]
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
                    if i:
                        row_counts.append(int(page.locator('#state').get_attribute('data-rows')))
                        durations.append(float(page.locator('#state').get_attribute('data-decode-ms')))
                page.locator('#back').click()
                wait(first+39)
                page.locator('#play').click()
                wait(first+40)
                assert page.locator('#next').is_disabled()
            else:
                page.locator('#next').click()
                wait(first+1)
                page.locator('#back').click()
                wait(first)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            requests=[p for p in fetched if '/updates/' in p]
            assert len(requests)==len(set(requests)) and not any(p.endswith(('.jpg','.png')) for p in fetched)
            reached=manifest['frames'] if width==1280 else manifest['frames'][:2]
            assert len(requests)==sum(row['bytes']>0 for row in reached)
            measurement=dict(original_canvas_hashes=hashes,update_requests=len(requests),full_jpeg_requests=0,
                             page_errors=errors)
            if row_counts:
                measurement.update(rows_per_update=row_counts,mean_rows=mean(row_counts),
                                   source_rows=manifest['height'],decode_ms=durations,median_decode_ms=median(durations))
                if mode=='full':
                    assert set(row_counts)=={manifest['height']}
            result[f'{game}-{width}-{mode}']=measurement
            page.close()
        result['chrome']=browser.version
        browser.close()
    return result


def timing(base):
    runs=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        for mode in ('changed','full','full','changed','changed','full'):
            page=browser.new_page(viewport=dict(width=1280,height=920))
            page.goto(base.rstrip('/')+'/?decode='+mode+'#frame-4946')
            page.wait_for_function('document.querySelector("#state").dataset.frame==="4946"')
            observed=page.evaluate("""async () => {
                const state=document.querySelector('#state'), slider=document.querySelector('#frame');
                const times=[], rows=[];
                for(let i=1;i<=40;i++){
                    slider.value=i;
                    slider.dispatchEvent(new Event('input'));
                    const deadline=performance.now()+10000;
                    while(state.dataset.frame!==String(4946+i)){
                        if(performance.now()>deadline) throw Error(state.textContent);
                        await new Promise(resolve=>setTimeout(resolve,1));
                    }
                    times.push(Number(state.dataset.decodeMs));
                    rows.push(Number(state.dataset.rows));
                }
                return {times,rows};
            }""")
            runs.append(dict(mode=mode,**observed,median_ms=median(observed['times']),
                             mean_rows=mean(observed['rows'])))
            page.close()
        version=browser.version
        browser.close()
    return dict(chrome=version,runs=runs,median_ms={
        mode:median(t for run in runs if run['mode']==mode for t in run['times'])
        for mode in ('changed','full')})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url')
    p.add_argument('--output',type=Path)
    p.add_argument('--timing',action='store_true',help='Compare six counterbalanced receiver runs')
    args=p.parse_args()
    run=timing if args.timing else check
    if args.url:
        result=run(args.url)
    else:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=SITE)) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                result=run(f'http://127.0.0.1:{server.server_port}/camera-replay/')
            finally:
                server.shutdown()
                thread.join()
    print(json.dumps(result))
    if args.output:
        args.output.write_text(json.dumps(result,indent=2)+'\n')
