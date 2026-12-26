"""Camera-guided taps for a documented flap-through-openings game."""
import re

try:
    import numpy as np
except ImportError:
    np = None
from PIL import Image
from thrust_flight import field_bounds, flight_retry_key, gap_flight_goal


def flap_key(controls, goal):
    if not gap_flight_goal(goal) or re.search(r"\b(?:not|never|unless|hold)\b|n't\b", controls):
        return None
    key = r"(space(?:bar)?|arrow ?up|up arrow)"
    for clause in re.split(r"[.;!\n]", controls):
        match = re.search(r"\b(?:tap|press|hit)\s+(?:the )?" + key +
                          r"(?:\s+key)?(?:\s+or\s+" + key + r")?\s+to\s+flap\b", clause)
        if match:
            return "Space" if match[1].startswith("space") else "ArrowUp"
    return None


def read_flight(image, components, anchor=None):
    """Find the compact flyer and opposing pillar rims against each row's sky."""
    if np is None:
        return None
    left, top, right, bottom = field_bounds(image)
    field = np.asarray(image.crop((left, top, right, bottom)), dtype=np.int16)
    h, w = field.shape[:2]
    if min(h, w) < 16:
        return None
    sky = np.median(field[:, ::3], axis=1)[:, None, :]
    # A centered court can end above the page bottom. A visible ground
    # stripe also bounds flight even when the page continues below it.
    jumps = np.max(np.abs(sky[3:] - sky[:-3]),axis=(1,2))
    endings = np.flatnonzero((jumps > 50) & (np.arange(len(jumps)) > .65*h))
    if len(endings):
        h = int(endings[0])+2
        field, sky = field[:h], sky[:h]
    ink = np.max(np.abs(field - sky), axis=2) > 50
    ink[:, :2] = False
    ink[:, -2:] = False
    shapes = components(Image.fromarray(ink.astype(np.uint8) * 255))
    gates = []
    band = max(3, h//10)
    spans = (ink[:band].mean(axis=0)>.60) & (ink[-band:].mean(axis=0)>.60)
    edges = np.flatnonzero(np.diff(np.r_[False,spans,False]))
    for x,r in zip(edges[::2],edges[1::2]):
        if not 2 <= r-x <= .30*w:
            continue
        # Match the two rims' material; a flyer crossing the gap and text
        # painted over a pillar have a different colour from the pillar.
        strip = field[:,x:r]
        samples = np.concatenate((strip[:band],strip[-band:])).reshape(-1,3)
        rim = np.median(samples,axis=0)
        visible = (np.max(np.abs(strip-rim),axis=2)<46).mean(axis=1) >= .48
        breaks = np.flatnonzero(np.diff(np.r_[False,~visible,False]))
        gaps = [(lo,hi) for lo,hi in zip(breaks[::2],breaks[1::2])
                if .12*h < hi-lo < .78*h and 0 < lo < hi < h]
        if len(gaps)==1:
            gates.append((int(x),int(r),int(gaps[0][0]),int(gaps[0][1])))
    actors = []
    for x,t,r,b in shapes:
        cx, cy = (x+r)/2, (t+b)/2
        bw, bh = r-x, b-t
        if not (.085*w < cx < .46*w and .023*w <= bw <= .16*w and
                .018*h <= bh <= .14*h and .57 <= bw/bh <= 2.8):
            continue
        if anchor is not None and abs(cx-anchor) > .05*w:
            continue
        # Short pillars have sprite-sized bounding boxes. Their aligned
        # opposing rim identifies them even when they pass the bird's x.
        if any(min(r,right)-max(x,left) >= .75*bw and
               (b <= high+2 or t >= low-2) for left,right,high,low in gates):
            continue
        filled = ink[t:b, x:r].mean()
        if filled >= .48:
            actors.append((bw*bh*filled, cx, cy, bw, bh))
    actors.sort(reverse=True)
    if not actors or (len(actors)>1 and actors[1][0] > .83*actors[0][0]):
        return None
    _, x,y,bw,bh = actors[0]
    return x,y,bw,bh,h,sorted(g for g in gates if g[1] > x-bw/2)


class FlapFlight:
    def __init__(self, key, controls):
        self.key = key
        self.retry = flight_retry_key(controls)
        self.x = self.last_y = self.last_image = None
        self.last_flap = -100
        self.checked_picture = None
        self.still_since = None
        self.opening_sent = False

    def decide(self, obs, thumbnail, components, locate):
        now = obs.elapsed_s
        picture = obs.image
        if self.last_image != picture:
            self.still_since = now
            self.checked_picture = None
        self.last_image = picture
        small = thumbnail(picture,320)
        scene = read_flight(small, components, self.x)
        if scene and scene[-1]:
            self.opening_sent = True
        if not self.opening_sent and np is not None:
            # Try the documented flap once on a pictured start panel.
            # A broad central banner and side margins distinguish it from
            # a blank frame or a bird already passing the first gate.
            l,t,r,b = field_bounds(small)
            center = np.asarray(small.crop((l,t,r,b)),dtype=np.int16)
            if r-l < .96*small.width and center.size:
                h,w,_ = center.shape
                patch = center[h//3:2*h//3]
                rows = np.max(np.abs(patch[:,w//5:4*w//5]-patch[:,w//12:w//12+1]),axis=2)
                if (rows>48).mean() > .19 and not (scene and scene[-1]):
                    self.opening_sent = True
                    self.last_flap = round(now*obs.info.get("fps",20))
                    return "press_key", {"key":self.key}
        if now-self.still_since >= .35:
            if self.checked_picture == picture:
                return "skip", {}
            self.checked_picture = picture
            full = thumbnail(picture, min(800, obs.info["width"]))
            if self.retry and any(locate(full, word) for word in ("game over!", "game over")):
                self.opening_sent = True
                self.x = self.last_y = None
                self.last_flap = -100
                return "press_key", {"key": self.retry}
            for word in ("start game", "play again", "click to play", "start"):
                point = locate(full, word)
                if point:
                    self.x = self.last_y = None
                    return "click", {"x": int(point[0]*obs.info["width"]), "y": int(point[1]*obs.info["height"])}
            return "skip", {}
        if scene is None:
            return "skip", {}
        x,y,bw,bh,height,gates = scene
        self.x = x
        old = self.last_y
        self.last_y = y
        fps = obs.info.get("fps",20)
        grid = obs.info.get("grid_frames",4)
        frame = round(now*fps)
        if old is None or frame-self.last_flap <= 2*grid or y+bh/2 >= height-1:
            return "skip", {}
        bottom = gates[0][3] if gates else .67*height
        ceiling = gates[0][2] if gates else 0
        # Use the last observed displacement to project the falling arc to
        # each frame where the next command can first affect the picture.
        acceleration = bh/80
        velocity = (y-old)/grid + acceleration*(grid-1)/2
        threshold = bottom - bh*.62
        for wait in range(grid):
            ticks = grid+wait+1
            target = y + velocity*ticks + acceleration*ticks*(ticks+1)/2
            if target <= threshold or (velocity < 0 and y < ceiling+bh):
                continue
            self.last_flap = frame+wait
            if wait == 0:
                return "press_key", {"key":self.key}
            return "sequence", {"steps":[{"keys":[],"duration_frames":wait},
                                         {"keys":[self.key],"duration_frames":1},
                                         {"keys":[],"duration_frames":0}]}
        return "skip", {}
