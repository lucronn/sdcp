"""Paired rolling-course fixture. Policies receive JPEG pictures and public controls."""
import argparse
from collections import Counter
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import random
import sys
from types import SimpleNamespace
from PIL import Image, ImageDraw

BRIEF=json.loads(Path(__file__).with_name('brief.json').read_text())


def policy(path):
    spec=importlib.util.spec_from_file_location('tested_racer',path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module.Agent


class Course:
    def __init__(self, seed):
        self.rng=random.Random(seed);self.tick=0;self.seed=seed
        self.center=self.rng.choice((102,128,150))
        self.x,self.y=self.center,232
        self.hp=100;self.score=self.hits=self.potions=0
        self.tiles=[];self.program=[];self.held=[];self.last=None
        self.vertical=self.steps=0
        self.info=dict(width=400,height=360,fps=20,grid_frames=4,
                       controls=BRIEF['controls'],description=BRIEF['description'])
        self.frames=[]
        self.populate()

    def populate(self):
        # Fresh layouts mix single hazards, staggered gates, and off-line potions.
        tick=self.rng.randint(12,21)
        while tick<1240:
            xx=self.center+self.rng.choice((-42,-28,-16,-8,-3,0,0,0,7,15,29,43))
            self.tiles.append([xx, -6*tick, self.rng.randrange(8,16), self.rng.randrange(8,17), False, False])
            if self.rng.random()<.39:
                side=self.rng.choice((-1,1));self.tiles.append(
                    [xx+side*self.rng.randrange(15,34),-6*tick+self.rng.randrange(-13,13),10,13,False,False])
            if self.rng.random()<.53:
                self.tiles.append([self.center+self.rng.randrange(-43,44),-6*tick-self.rng.randrange(5,95),8,8,True,False])
            tick+=self.rng.randrange(8,23)

    def visible(self):
        for tile in self.tiles:
            y=tile[1]+6*self.tick
            if not tile[5] and -12 < y < 268:
                yield tile, y

    def render(self):
        field=Image.new('RGB',(256,256),(255,222,173));draw=ImageDraw.Draw(field)
        aligned=abs(self.x-self.center)<8
        hue=(92,184,57) if aligned else (112,80,202)
        draw.rectangle((self.center-1,0,self.center+1,255),fill=hue)
        for (tx,_,width,height,potion,_),y in self.visible():
            color=(28,144,250) if potion else (232,146,0)
            draw.rectangle((tx-width//2,y-height//2,tx+(width-1)//2,y+(height-1)//2),fill=color)
        left=self.x-8;top=self.y-8
        draw.rectangle((left,top,left+15,top+15),fill=(13,15,19))
        f=round(16*self.hp/100)
        if f:draw.rectangle((left,top+16-f,left+15,top+15),fill=(29,144,252) if aligned else (106,78,202))
        draw.text((9,9),str(self.score),fill=(28,144,250))
        frame=Image.new('RGB',(400,360),'white')
        frame.paste(field.resize((320,320), Image.Resampling.NEAREST),(40,20))
        out=BytesIO();frame.save(out,'JPEG',quality=86);return out.getvalue()

    def observation(self):
        jpeg=self.render();self.frames.append((self.tick/20,jpeg));self.frames=self.frames[-5:]
        return SimpleNamespace(image=jpeg,info=self.info,frame=self.tick,elapsed_s=self.tick/20,
                               program=self.program,frames=self.frames,last_action=self.last,
                               held={'keys':self.held,'buttons':[]})

    def apply(self,tick):
        for part in self.program:
            if part['start_frame']<=tick<part['end_frame']:
                self.held=part['keys'];break
        # The native control probe showed only the vertical movement for Right+Up.
        dx=('ArrowRight' in self.held)-('ArrowLeft' in self.held)
        dy=('ArrowDown' in self.held)-('ArrowUp' in self.held)
        if dy:dx=0
        self.x=min(248,max(8,self.x+dx*6))
        self.y=min(248,max(8,self.y+dy*6));self.vertical+=bool(dy)
        self.tick+=1;self.steps+=1
        if abs(self.x-self.center)<8:
            self.score+=1
        else:
            self.hp-=.65
        for tile,y in self.visible():
            tx,_,width,height,potion,_=tile
            if abs(self.x-tx)<8+width/2 and abs(self.y-y)<8+height/2:
                if potion:
                    self.hp=min(100,self.hp+24);tile[5]=True;self.potions+=1
                else:
                    self.hp-=7;self.hits+=1
        self.hp=max(0,self.hp)

    def advance(self,action):
        # The screenshot is taken one decision grid before new keys take effect.
        for i in range(4):
            self.apply(self.tick)
            if not self.hp:break
        if action.tool=='sequence':
            start=self.tick;self.program=[]
            for part in action.params['steps']:
                end=start+(part['duration_frames'] or 10000)
                self.program.append({'start_frame':start,'end_frame':end,'keys':part['keys']})
                start=end
        self.last={'ok':True,'tool':action.tool}


def evaluate(constructor,seed):
    game=Course(seed);agent=constructor()
    while game.tick<1200 and game.hp:
        action=agent.step(game.observation(),[])
        game.advance(action)
    return dict(seed=seed,score=game.score,survival_frames=game.tick,health=round(game.hp,2),
                hit_frames=game.hits,potions=game.potions,vertical_frames=game.vertical)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('agent');parser.add_argument('out')
    parser.add_argument('seeds',nargs='+',type=int);args=parser.parse_args()
    constructor=policy(args.agent)
    with Path(args.out).open('x', buffering=1) as stream:
        for seed in args.seeds:print(json.dumps(evaluate(constructor,seed)),file=stream)
