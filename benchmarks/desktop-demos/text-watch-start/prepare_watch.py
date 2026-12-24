"""Time archived editor changes through the guest watch, host OCR and ordinary Chrome viewer."""
import argparse
import asyncio
import base64
import io
import json
import math
import platform
import secrets
import shutil
import struct
import sys
import time
import types
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from aiohttp import web
from aiohttp.test_utils import TestServer
from PIL import Image
from playwright.async_api import async_playwright

from deploy.vps import desktop_host, text_readback
from experiments.first_changed_text.replay import Playback, ROOT, digest


class PublishedPair(Playback):
    """Publish independently of when the reader becomes ready."""
    def schedule(self, occluded):
        self.occluded = occluded
        self.published = asyncio.Event()
        self.received_ns = time.monotonic_ns()
        self.arm_ns = None
        def publish():
            self.paint_ns = time.monotonic_ns()
            self.published.set()
        asyncio.get_running_loop().call_later(1 / 60, publish)

    async def next(self):
        if self.step == -1:
            if self.published.is_set():
                raise EOFError('Missed the first publication')
            self.arm_ns = time.monotonic_ns()
        else:
            await self.published.wait()
        packet = await super().next()
        if self.step == 1:
            self.stamp = self.paint_ns
            packet['timestamp_ns'] = str(self.stamp)
            if self.occluded:
                packet['regions'] = []
        return packet


def earlier_module(folder, current, *, installed=None):
    # The old child imports the original text_readback from its own working directory.
    name = 'earlier_sdcp_' + Path(current.__file__).stem
    mod = types.ModuleType(name)
    mod.__file__ = str(installed) if installed is not None else current.__file__
    sys.modules[name] = mod
    exec(compile((folder / Path(mod.__file__).name).read_bytes(), mod.__file__, 'exec'), mod.__dict__)
    return mod


def sources(study):
    cases = json.loads((study / 'holdout.json').read_bytes())['results']
    with ZipFile(study / 'source-pairs.zip') as z:
        for case in cases:
            stem = 'holdout/' + case['trial'] + '-' + case['group']
            pair = []
            for side in ('before', 'after'):
                with Image.open(io.BytesIO(z.read(stem + '-' + side + '.png'))) as image:
                    pair.append(image.convert('RGBA').tobytes())
            assert [digest(data) for data in pair] == case['pixel_hashes']
            yield case, pair


# The only browser interactions choose an observer format and submit the selected area.
# The local server has no desktop input endpoint.
PRESENT = """async ({delay,bounds,occluded}) => {
 const get = id => document.getElementById(id);
 get('read-change').checked=true;
 get('change-format').value='text';
 get('read-text').onclick();
 if(get('read-panel').hidden) throw Error('The local viewer did not open its observation panel');
 if(delay) await new Promise(done=>setTimeout(done,delay));
 const form=get('read-coordinates');
 ['x','y','width','height'].forEach((name,i)=>form.elements[name].value=bounds[i]);
 const status=get('read-status');
 const finish=new Promise((resolve,reject)=>{
   const timeout=setTimeout(()=>{watch.disconnect();reject(Error('Viewer timed out: '+status.textContent))},5000);
   const watch=new MutationObserver(()=>{
     if(occluded ? !status.textContent.startsWith('Watch interrupted') : get('read-result').hidden) return;
     watch.disconnect(); clearTimeout(timeout);
     requestAnimationFrame(()=>requestAnimationFrame(async ()=>{
       const ack=await fetch('/presented',{method:'POST'});
       if(!ack.ok){reject(Error('Display acknowledgement failed'));return}
       resolve({words:get('read-output').textContent,status:status.textContent});
     }));
   });
   watch.observe(status,{childList:true,subtree:true,characterData:true});
 });
 form.requestSubmit();
 return await finish;
}"""


class Trial:
    def __init__(self, folder, state):
        self.folder = folder
        self.state = state
        self.local_proxy = secrets.token_hex(32)
        child_root = state / 'earlier'
        child_modules = child_root / 'deploy/vps'
        child_modules.mkdir(parents=True)
        (child_root/'desktop').symlink_to(ROOT/'desktop', target_is_directory=True)
        (child_modules/'form_crops.py').symlink_to(ROOT/'deploy/vps/form_crops.py')
        installed = child_modules / 'text_readback.py'
        shutil.copyfile(folder / installed.name, installed)
        self.old = earlier_module(folder, text_readback, installed=installed).TextReader
        self.old_host = earlier_module(folder, desktop_host).DesktopHost
        self.app = web.Application()
        self.app.router.add_get('/', self.html)
        self.app.router.add_get('/desktop/assets/{name}', self.asset)
        self.app.router.add_get('/desktop/video', self.video)
        self.app.router.add_post('/desktop/agent/prepare-read', self.prepare)
        self.app.router.add_post('/desktop/agent/read-text', self.read)
        self.app.router.add_post('/presented', self.presented)

    async def html(self, request):
        html = (ROOT / 'deploy/vps/desktop.html').read_text().replace('OWNER_MODE', 'true')
        return web.Response(text=html, content_type='text/html', headers={'Cache-Control':'no-store'})

    async def asset(self, request):
        name = request.match_info['name']
        if name == 'desktop.js':
            folder = self.folder if self.mode == 'earlier' else ROOT / 'deploy/vps'
            return web.Response(text=(folder / name).read_text(), content_type='text/javascript',
                                headers={'Cache-Control':'no-store'})
        if name == 'desktop.css':
            return web.FileResponse(ROOT / 'deploy/vps/desktop.css')
        return web.Response(text='', content_type='text/javascript')

    async def video(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        relay, previews = self.relay, self.previews
        seq = 0
        while not ws.closed:
            seq += 1
            meta = json.dumps(dict(v=1, type='frame', seq=seq, run_id=relay.run, width=1280,
                                   height=800, pixel_width=1280, pixel_height=800, scale=1)).encode()
            changed = getattr(relay,'published',None)
            picture = previews[1 if changed is not None and changed.is_set() else 0]
            try:
                await ws.send_bytes(struct.pack('!I', len(meta)) + meta + picture)
            except ConnectionResetError:
                break  # Chrome moved to the next page between two preview publications.
            try:
                message = await asyncio.wait_for(ws.receive(), timeout=.2)
            except TimeoutError:
                continue
            if message.type in (web.WSMsgType.CLOSE, web.WSMsgType.CLOSED, web.WSMsgType.CLOSING):
                break
            raise AssertionError('Unexpected message on the local viewer socket')
        return ws

    async def prepare(self, request):
        try:
            response = await self.host.prepare_read(request)
        except web.HTTPException as error:
            self.prepare_status = error.status
            raise
        self.prepare_status = response.status
        return response

    async def read(self, request):
        self.relay.schedule(self.occluded)
        response = await self.host.read_text(request)
        assert response.status == 200
        self.reply = json.loads(response.body)
        return response

    async def presented(self, request):
        self.shown_ns = time.monotonic_ns()
        return web.Response(status=204)

    async def run(self, page, url, mode, case, pair, warm, delay, occluded):
        self.mode, self.occluded = mode, occluded
        self.prepare_status = self.reply = None
        self.relay = PublishedPair(case, pair)
        self.reader = (self.old if mode == 'earlier' else text_readback.TextReader)(lambda: self.relay)
        host_type = self.old_host if mode == 'earlier' else desktop_host.DesktopHost
        self.host = host_type(state=self.state, origin=url.rstrip('/'), proxy_secret=self.local_proxy)
        self.host.change_reader = self.reader
        self.host.text_reader = self.reader
        self.previews = []
        for sample in pair:
            buf = io.BytesIO()
            preview = Image.new('RGB', (1280,800), 'white')
            preview.paste(Image.frombytes('RGBA',(256,256),sample), tuple(case['area'][:2]))
            preview.save(buf,format='JPEG')
            self.previews.append(buf.getvalue())
        try:
            if warm:
                await asyncio.to_thread(self.reader.ocr.prepare)
                assert self.reader.ocr.process
            await page.goto(url, wait_until='load')
            await page.wait_for_function("document.body.dataset.live === 'true'")
            try:
                shown = await page.evaluate(PRESENT, dict(delay=delay,bounds=case['area'],occluded=occluded))
            except Exception:
                print(dict(case=case['trial'], mode=mode, warm=warm, delay=delay,
                           prepared=self.prepare_status, read_response=(self.reply or {}).get('status'),
                           armed=getattr(self.relay,'arm_ns',None)), file=sys.stderr, flush=True)
                raise
            reply = self.reply
            assert self.prepare_status == (403 if mode == 'earlier' else 204)
            if occluded:
                assert reply == {'status':'interrupted'} and not shown['words'] and self.relay.reads == 1
            else:
                expected = case['methods']['text']
                assert reply['text'] == shown['words'] == expected['text']
                assert self.relay.reads == 2 and (reply['baseline_frame'],reply['frame_id']) == ('1','2')
                assert reply['pixel_sha256'] == expected['pixels'] and reply['bounds'] == expected['changed']
                assert reply['context_bounds'] == expected['bounds'] and self.reader.ocr.process
                assert not self.reader.ocr.unavailable
            return dict(arming_ms=(self.relay.arm_ns-self.relay.received_ns)/1e6,
                        visible_ack_ms=(self.shown_ns-self.relay.paint_ns)/1e6, crops=self.relay.reads,
                        evidence={k:v for k,v in reply.items() if k not in ('timestamp_ns','png_base64')},
                        png_sha256=digest(base64.b64decode(reply.get('png_base64',''), validate=True)),
                        prepare_http=self.prepare_status, browser=shown)
        finally:
            await self.reader.close()


async def measure(folder, study, output, state, reverse):
    cases = list(sources(study))
    assert len(cases) == 24
    trial = Trial(folder, state)
    rows = []
    async with TestServer(trial.app) as server, async_playwright() as play:
        browser = None
        try:
            for warm in (False, True):
                for index in range(31):
                    occluded = index == 30
                    case, pair = cases[index % len(cases)]
                    delay = (0,50,200)[index % 3]
                    order = ('earlier','revised') if (index + warm + reverse) % 2 == 0 else ('revised','earlier')
                    row = dict(warm=warm, selection_ms=delay, occluded=occluded, app=case['app'],
                               trial=case['trial'], edit=case['group'], order=order)
                    if index % 6 == 0 or not browser.is_connected():
                        if browser is not None:
                            await browser.close()
                        browser = await play.chromium.launch(channel='chrome')
                        chrome = browser.version
                    page = await browser.new_page(extra_http_headers={'X-SDCP-Proxy':trial.local_proxy,'X-SDCP-Owner':'sdcp'})
                    try:
                        for mode in order:
                            row[mode] = await trial.run(page,str(server.make_url('/')),mode,case,pair,warm,delay,occluded)
                    finally:
                        await page.close()
                    for key in ('crops','png_sha256','evidence','browser'):
                        assert row['earlier'][key] == row['revised'][key]
                    rows.append(row)
                    output.write_text(json.dumps(dict(rows=rows),indent=2)+'\n')
        finally:
            if browser is not None:
                await browser.close()
    results = {}
    for warm, group in ((False,'cold'),(True,'warm')):
        values = [r for r in rows if r['warm']==warm and not r['occluded']]
        results[group] = {}
        for mode in ('earlier','revised'):
            timings = sorted(r[mode]['visible_ack_ms'] for r in values)
            results[group][mode] = dict(median_ms=median(timings),p95_ms=timings[math.ceil(.95*len(timings))-1],
                max_arming_ms=max(r[mode]['arming_ms'] for r in values), by_selection_ms={
                    str(n):median(r[mode]['visible_ack_ms'] for r in values if r['selection_ms']==n) for n in (0,50,200)})
    cold,warm=results['cold'],results['warm']
    qualified = (cold['revised']['median_ms'] <= .75*cold['earlier']['median_ms']
                 and warm['revised']['p95_ms'] <= 1.05*warm['earlier']['p95_ms'])
    output.write_text(json.dumps(dict(system=platform.platform(),python=sys.version,chrome=chrome,
        method='Recorded Linux editor RGBA. Local replay publication to acknowledgement after two Chrome animation callbacks, including loopback HTTP. No VPS or desktop input.',
        qualification=qualified, reversed_order=reverse, summary=results, rows=rows),indent=2)+'\n')
    print(json.dumps(dict(qualification=qualified,summary=results),indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','study','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--reverse',action='store_true',help='Swap which implementation runs first in each matched pair.')
    args=parser.parse_args()
    with TemporaryDirectory() as state:
        asyncio.run(measure(args.baseline,args.study,args.output,Path(state),args.reverse))
