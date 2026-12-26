import asyncio, hashlib, importlib.util, json, os, sys, time
from io import BytesIO
from pathlib import Path
from PIL import Image,ImageChops
from gga.spec import GameSpec
from gga.browser import GameBrowser
from gga.protocol import Observation
from build_submission import build_notebook

CONTROLS='Click on a tile to slide it towards the hole.'
GOAL='Slide the tiles into numerical order from the top left, with the hole in the bottom right corner.'
SEEDS={3:[108,876,15013],4:[40219,77531,93017]}
class SeededBrowser(GameBrowser):
 def __init__(self,side,fragment,width):
  super().__init__(GameSpec('external_tiles','', '',GOAL,'tiles/fifteen.html',(width,700),CONTROLS,10))
  self.fragment=str(side)+'x'+str(side)+fragment
 async def _load(self):
  self._url=self._url.split('#')[0]+'#'+self.fragment
  await super()._load()
def package(path):
 code=build_notebook(path.read_text())['cells'][0]['source']; module=type(sys)('qualification_candidate')
 sys.modules[module.__name__]=module
 exec(compile(''.join(code[1:]),str(path), 'exec'),module.__dict__)
 return module.Agent
def observation(browser,jpeg,ack):
 width,height=browser.viewport
 return Observation(jpeg,browser.elapsed(),{'controls':CONTROLS,'description':GOAL,'width':width,'height':height,'fps':20,'grid_frames':4},held=browser.held(),last_action=ack,frame=browser.episode_frame)
def labels(jpeg,side,width,y0,*,height=None):
 # Fixture-side centers come from the independently rendered, labeled reference.
 im=Image.open(BytesIO(jpeg)).convert('L').resize((width,700),Image.Resampling.BOX); x0=width//2-24*(side-1)
 out=[]
 for r in range(side if height is None else height):
  for c in range(side):
   x=x0+c*48;y=y0+r*48
   area=im.crop((x-15,y-14,x+16,y+15)); lo,hi=area.getextrema()
   if hi-lo<40:out.append(0);continue
   pixels=area.point([255 if z<(hi+lo)/2 else 0 for z in range(256)])
   out.append(int.from_bytes(pixels.convert('1').tobytes(),'big'))
 return out
def decode(jpeg,side,width,reference,*,height=None):
 values=[]
 y0,glyphs=reference
 for ink in labels(jpeg,side,width,y0,height=height):
  if not ink: values.append(0);continue
  scores=sorted((((ink^glyph).bit_count()/max(1,(ink|glyph).bit_count())),i+1) for i,glyph in enumerate(glyphs[:-1]))
  values.append(scores[0][1] if scores[0][0]<.19 and scores[1][0]-scores[0][0]>.075 else -1)
 return values
async def run_one(side,seed,width,Agent,ref,out,Before):
 browser=SeededBrowser(side,'%23'+str(seed),width); agent=Agent(); ack={}
 moves=[];initial=None;baseline=[]; tic=time.monotonic();last_board=None; completed=False
 try:
  await browser.start()
  await browser.inputs.advance(12)
  skips=0
  for i in range(350):
   jpeg=await browser._capture()
   board=decode(jpeg,side,width,ref)
   if i==0:
    (out/'initial.jpg').write_bytes(jpeg); initial=board; incumbent=Before()
    for n in range(3):
     oldobs=observation(browser,jpeg,{})
     oldobs.elapsed_s+=.2*n;oldobs.frame+=4*n
     baseline.append(incumbent.step(oldobs,None).tool)
   if seed==40219:
    film=out/'frames';film.mkdir(exist_ok=True)
    im=Image.open(BytesIO(jpeg)).convert('RGB').resize((width,700),Image.Resampling.LANCZOS)
    x=width//2; y=ref[0]-50
    im.crop((x-170,y-20,x+170,y+260)).save(film/f'{i:04d}.jpg',quality=85)
   obs=observation(browser,jpeg,ack); action=agent.step(obs,None)
   if board==list(range(1,side*side))+[0] and action.tool=='skip':
    (out/'finished.jpg').write_bytes(jpeg);completed=True;break
   if action.tool=='skip':
    skips+=1
    if skips>=9:
     (out/'stalled.jpg').write_bytes(jpeg);break
   else:
    skips=0
    if action.tool!='click':raise AssertionError(action)
    x=action.params['x'];y=action.params['y'];col=round((x-width//2+24*(side-1))/48);row=round((y-ref[0])/48)
    if -1 in board or 0 not in board or not 0<=row<side or not 0<=col<side:
     (out/'disputed.jpg').write_bytes(jpeg);raise ValueError(('unverified move',board,(x,y)))
    cell=row*side+col;blank=board.index(0)
    if abs(blank//side-row)+abs(blank%side-col)!=1:raise ValueError(('nonadjacent',board,cell))
    if last_board is not None and board!=last_board:raise ValueError(('unacknowledged move',board,last_board))
    last_board=board.copy();last_board[blank],last_board[cell]=last_board[cell],last_board[blank]
    moves.append({'frame':obs.frame,'board':board,'cell':cell})
   ack=await browser.inputs.start_at_point(action.tool,action.params)
   await browser.inputs.advance(4,hold_last=True)
  result={'side':side,'seed':seed,'width':width,'initial':initial,'final':board,'finished':completed,
          'source_sha256':Agent.qualified_source_hash,'moves':moves,'incumbent_actions':baseline,'turns':i+1,'game_s':browser.elapsed(),'wall_s':time.monotonic()-tic}
  return result
 finally: await browser.close()
async def reference(side,width,folder):
 path=folder/f'reference-{side}-{width}.jpg'
 if not path.exists():
  b=SeededBrowser(side,':'+','.join(map(str,[*range(1,side*side),0])),width)
  try:
   await b.start();await b.inputs.advance(12);path.write_bytes(await b._capture())
  finally: await b.close()
 jpeg=path.read_bytes()
 im=Image.open(BytesIO(jpeg)).convert('L').resize((width,700),Image.Resampling.BOX)
 x=width//2-24*(side-1)
 ink=[y for y in range(180,265) if min(im.getpixel((c,y)) for c in range(x-8,x+9))<80]
 spans=[]
 for y in ink:
  if not spans or spans[-1][-1]+1!=y:spans.append([])
  spans[-1].append(y)
 valid=[v for v in spans if 6<=len(v)<=20]
 # Select the first tile row below the toolbar; the next tile row, if present,
 # is one complete cell lower. A cell bevel cannot imitate a full-height glyph.
 assert valid,(side,spans)
 y0=round((valid[0][0]+valid[0][-1])/2)
 target=labels(jpeg,side,width,y0)
 assert target[-1]==0 and len(set(target))==len(target),(side,y0,spans)
 return y0,target
async def main():
 src=Path(sys.argv[1]).resolve()
 name=sys.argv[2];folder=Path(name);folder.mkdir(exist_ok=True)
 A=package(src); A.qualified_source_hash=hashlib.sha256(src.read_bytes()).hexdigest(); Before=package(Path(__file__).resolve().with_name("before_agent.py"))
 jobs=[]
 for side,seeds in SEEDS.items():
  for j,seed in enumerate(seeds):
   jobs.append((side,seed,[840,800,880,840][j]))
 if len(sys.argv)>3:jobs=jobs[:int(sys.argv[3])]
 limit=asyncio.Semaphore(2)
 async def run(job):
  async with limit:
   side,seed,width=job
   r=await reference(side,width,folder);out=folder/f'{side}-{seed}';out.mkdir(exist_ok=True)
   v=await run_one(side,seed,width,A,r,out,Before);(out/'result.json').write_text(json.dumps(v,indent=1))
   print(name,side,seed,v['finished'],len(v['moves']),v['turns'],flush=True)
   return v
 results=await asyncio.gather(*(run(j) for j in jobs))
 (folder/'summary.json').write_text(json.dumps([{k:v for k,v in row.items() if k!='moves'}|{'moves':len(row['moves'])} for row in results],indent=2))
if __name__=='__main__': asyncio.run(main())
