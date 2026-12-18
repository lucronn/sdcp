"""Confirm a pictured racing finish and retire the completed attempt's model request."""
from hashlib import sha256
from pathlib import Path
import sys

from PIL import ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'race-reply-window'))
from guard import PendingDriver, read_race_score, track_image

BLUE = bytes(255 if value >= 64 else 0 for value in range(256))


def inspect_picture(jpeg):
    try:
        board = track_image(jpeg, expected_size=(640, 640))
    except (ValueError, OSError, TypeError):
        return 'unknown', None
    if board is None:
        return 'unknown', None
    red, _, blue = board.split()
    ink = ImageChops.subtract(blue, red).point(BLUE)
    def count(box):
        return ink.crop(box).histogram()[255]
    if count((30,8,226,51)) <= 500:
        kind, value = read_race_score(board)
        return ('road', None) if kind=='racing' and value is not None else ('unknown', None)
    # The opening and the finish share the prompt and both score labels.
    boxes = [((48,58,206,80),240), ((96,86,146,102),90), ((148,86,194,102),12),
             ((80,103,158,119),150), ((160,103,203,119),12)]
    if any(count(box) < minimum for box, minimum in boxes) or count((92,81,170,85)) > 8:
        return 'unknown', None
    return 'scoreboard', sha256(ink.crop((80,86,204,119)).tobytes()).hexdigest()


def confirms(frame, current, strip, inspect=inspect_picture):
    if len(strip)<2 or current[0]!='scoreboard':
        return False
    (i,a),(j,b)=strip[-2:]
    return (i,j)==(frame-1,frame) and inspect(a)==current and inspect(b)==current


class RestartDriver(PendingDriver):
    def __init__(self, decide, make_action, local_choice, *, limit=30):
        super().__init__(decide,make_action,guard=True,limit=limit)
        self.local_choice = local_choice
        self.road_seen = False
        self.waiting_for_road = False
        self.check_receipt = False
        self.retry_allowed = False
        self.retired = None

    def step(self, obs, tools):
        if obs.frame<=8:
            return super().step(obs,tools)
        event={}
        current=inspect_picture(obs.image)
        road=current[0]=='road'
        if road:
            self.road_seen=True
            self.waiting_for_road=False
            self.retry_allowed=False
        if self.check_receipt:
            receipt=obs.last_action or {}
            if receipt.get('tool')=='press_key' and receipt.get('ok') is False and self.waiting_for_road:
                self.retry_allowed=True
            self.check_receipt=False

        restart=False
        if current[0]=='scoreboard' and (self.road_seen or self.retry_allowed):
            strip=[(round(t*obs.info['fps']),jpeg) for t,jpeg in obs.frames[-2:]]
            if strip and strip[-1][1]==obs.image and confirms(obs.frame,current,strip):
                choice=self.local_choice(obs)
                restart=choice.tool=='press_key' and choice.params=={'key':'Space'}
        if restart:
            event['kind']='local-restart'
            event['retry']=self.retry_allowed
            if self.pending is not None and self.retired is None:
                self.retired=self.source['id']
                event['invalidated']=self.retired
            self.road_seen=False
            self.waiting_for_road=True
            self.check_receipt=True
            self.retry_allowed=False

        if self.retired is not None and self.pending.done():
            answer=self.pending.result()
            assert answer['id']==self.retired
            self.completed.append(answer)
            event['discarded']=self.retired
            self.pending=None
            self.retired=None

        if restart or self.waiting_for_road or self.retired is not None:
            event.setdefault('kind','wait-for-road' if self.waiting_for_road else 'drain-old-reply')
            self.event=event
            return choice if restart else self.make_action('skip',{})

        move=super().step(obs,tools)
        self.event.update(event)
        return move
