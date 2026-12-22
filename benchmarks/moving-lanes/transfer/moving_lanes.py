"""Read a crossing from its visible player, banks and horizontal moving spans."""
from dataclasses import dataclass
from io import BytesIO
import re

import numpy as np
from PIL import Image


def crossing_keys(controls, goal):
    controls, goal = controls.lower(), goal.lower()
    if not (re.search(r'\b(?:traffic|cars?|vehicles?)\b', goal)
            and re.search(r'\b(?:river|water)\b', goal)
            and re.search(r'\b(?:logs?|rafts?|platforms?)\b', goal)
            and re.search(r'\b(?:cross|across|reach|bank|bridge|opposite)\b', goal)
            and not re.search(r"\b(?:do not|don't|never)\s+(?:cross|reach)\b", goal)):
        return None
    for clause in re.split(r'[.;]', controls):
        if (not re.search(r'\b(?:move|hop|jump|steer|walk)\b', clause)
                or re.search(r'\b(?:camera|scroll|pan)\b', clause)):
            continue
        if 'arrow' in clause:
            return 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'ArrowDown'
        if 'wasd' in clause:
            return 'w', 'a', 'd', 's'
    return None


@dataclass
class Board:
    left: int
    top: int
    pitch: float
    width: int
    x: float
    row: int
    divider: int
    banks: tuple
    strips: np.ndarray
    visible: np.ndarray
    goals: tuple = ()


def read_board(jpeg):
    with Image.open(BytesIO(jpeg)) as img:
        img.draft('RGB', (max(1, img.width // 2), max(1, img.height // 2)))
        rgb = np.asarray(img.convert('RGB'))
    red, green, blue = (rgb[:, :, i] for i in range(3))
    # One saturated square in an otherwise neutral playfield.
    dimmest = np.minimum(np.minimum(red, green), blue)
    color = np.maximum(np.maximum(red, green), blue) - dimmest
    ys, xs = np.nonzero(color > 110)
    if len(xs) < 30:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    height, width = int(y1 - y0 + 1), int(x1 - x0 + 1)
    if not .76 * height <= width <= 1.24 * height or len(xs) < .75 * width * height:
        return None
    x, y = (int(x0) + int(x1)) / 2, (int(y0) + int(y1)) / 2
    across = np.flatnonzero(dimmest[round(y)] < 231)
    down = np.flatnonzero(dimmest[:, round(x)] < 231)
    if not len(across) or not len(down):
        return None
    left, right = int(across[0]), int(across[-1]) + 1
    top, bottom = int(down[0]), int(down[-1]) + 1
    rows = round((bottom - top) / height)
    if not 5 <= rows <= 24:
        return None
    pitch = (bottom - top) / rows
    if not .83 * width <= pitch <= 1.22 * width or right - left < 4 * pitch:
        return None
    row = int((y - top) // pitch)
    if not 0 <= row < rows or abs((y - top) / pitch - row - .5) > .18:
        return None
    centers = np.minimum(bottom - 1, (top + (np.arange(rows) + .5) * pitch).astype(int))
    strips = red[centers, left:right] > 95
    visible = np.ones(strips.shape, dtype=bool)
    visible[row, max(0, x0-left-1):min(right-left, x1-left+2)] = False
    light_fraction = (strips & visible).sum(axis=1) / np.maximum(visible.sum(axis=1), 1)
    banks = tuple(bool(v) for v in light_fraction > .97)
    dividers = [i for i in range(1, rows-1) if banks[i] and not banks[i-1] and not banks[i+1]]
    if not banks[0] or not banks[-1] or len(dividers) != 1:
        return None
    return Board(left, top, pitch, right-left, x-left, row, dividers[0], banks, strips, visible)


def lane_shift(old, current, row):
    """Match observed vertical edges of the lane between two camera times."""
    a = old.strips[row].astype(np.int8)
    b = current.strips[row].astype(np.int8)
    limit = max(2, round(current.pitch * .64))
    edges = np.flatnonzero((np.diff(a) != 0) & old.visible[row, 1:] & old.visible[row, :-1])
    after = np.flatnonzero((np.diff(b) != 0) & current.visible[row, 1:] & current.visible[row, :-1])
    # The page border stays still as the lane scrolls past it.
    edges = edges[(edges > 1) & (edges < len(a)-3)]
    after = after[(after > 1) & (after < len(b)-3)]
    matches = [int(y-x) for x in edges for y in after
               if abs(y-x) <= limit and a[x] == b[y]]
    if not matches:
        return None
    return float(np.median(matches))


@dataclass
class Lane:
    kind: str
    speed: float
    spans: list

    def clearance(self, x, start, end):
        return self.swept_clearance(x, start, x, end)

    def swept_clearance(self, x, start, target, end):
        first, last = x - self.speed * start, target - self.speed * end
        lo, hi = min(first, last), max(first, last)
        return max((min(lo - left, right - hi) for left, right in self.spans), default=-1e6)


def lanes_before_move(old, current, seconds, shift=lane_shift):
    if ((old.left, old.top, old.width, old.banks) !=
            (current.left, current.top, current.width, current.banks)):
        return None
    lanes = []
    for i, bank in enumerate(current.banks):
        if bank:
            spans = list(current.goals) if i == 0 and current.goals else [(0, current.width)]
            lanes.append(Lane('goal' if i == 0 and current.goals else 'bank', 0, spans))
            continue
        kind = 'water' if i < current.divider else 'road'
        delta = shift(old, current, i)
        if delta is None:
            lanes.append(Lane(kind, 0, []))
            continue
        safe = current.strips[i].copy() if kind == 'water' else ~current.strips[i]
        # A landed player hides the surface underneath. Extend a visible safe span
        # only if its two ends, on either side of the player, agree.
        hidden = np.flatnonzero(~current.visible[i])
        if len(hidden):
            a, b = int(hidden[0]), int(hidden[-1])
            safe[a:b+1] = a > 0 and b+1 < len(safe) and safe[a-1] and safe[b+1]
        boundaries = np.flatnonzero(np.diff(np.r_[False, safe, False]))
        lanes.append(Lane(kind, delta / seconds, list(zip(boundaries[::2].tolist(), boundaries[1::2].tolist()))))
    return lanes


def next_hop(board, lanes, step, delay, uncertainty=0.):
    if board.row == 0:
        return None
    width = board.pitch
    # Keep distinct reachable positions as the banks and moving rafts change.
    paths = [(board.row, board.x, 0., None)]
    directions = ((-1, 0), (0, 0), (0, -1), (0, 1), (1, 0))
    for depth in range(5):
        following = {}
        for row, x, total, first in paths:
            for direction in directions:
                dy, dx = direction
                dest = row + dy
                if not 0 <= dest < len(lanes):
                    continue
                lane = lanes[dest]
                start = depth * step + delay
                end = (depth + 1) * step + delay
                if board.goals and lanes[row].kind == 'road' and direction != (0,0):
                    if lanes[row].clearance(x,depth*step,start+uncertainty) < width*.42:
                        continue
                carried = lanes[row].speed * delay if lanes[row].kind == 'water' else 0
                landing = x + carried + dx * width
                if lane.kind == 'water':
                    margin = lane.clearance(landing, start, start)
                    final_x = landing + lane.speed * (step - delay)
                    minimum = width * .15
                else:
                    margin = lane.clearance(landing, max(0., start-uncertainty), end+uncertainty)
                    final_x = landing
                    minimum = width * (.51 if lane.kind == 'road' else .16 if lane.kind == 'goal' else .40)
                if (margin < minimum or min(landing, final_x) < width * .48
                        or max(landing, final_x) > board.width - width * .48):
                    continue
                result = total + (board.row - dest) * 3 - abs(dx) * .12
                result += min(1., (margin - minimum) / width) * .08
                result -= abs(final_x - board.width / 2) / board.width * .035
                key = dest, round(final_x / (width * .12))
                if key not in following or result > following[key][2]:
                    following[key] = dest, final_x, result, direction if depth == 0 else first
        if not following:
            break
        paths = sorted(following.values(), key=lambda path: path[2], reverse=True)[:28]
    return max(paths, key=lambda path: path[2])[3]


def road_to_pavement(board, lanes, turn, delay, camera_frame, partial=True):
    """Prefer a complete road passage, or a safe approach within the visible traffic."""
    if board.row <= board.divider:
        return None
    pitch = board.pitch
    # A wait uses one decision slot. A hop takes two before its landing is seen.
    slots = (board.row - board.divider) * 2 + 6
    paths = [{} for _ in range(slots + 1)]
    paths[0][board.row, 0] = (None, float("inf"))
    approach = None
    for tick, frontier in enumerate(paths):
        arrived = [path for (row, _), path in frontier.items() if row == board.divider]
        if arrived:
            return max(arrived, key=lambda path: path[1])[0]
        start = tick * turn
        enter = start + delay - camera_frame/2
        leave = start + delay + camera_frame/2
        for (row, column), (first, worst) in frontier.items():
            lane = lanes[row]
            x = board.x + column*pitch
            if first is not None and row < board.row:
                available = lane.clearance(x, start, leave)
                if available >= pitch*.45:
                    rank = (board.row-row, -tick, min(available, worst))
                    if approach is None or rank > approach[0]:
                        approach = rank, first
            for dy, dx in ((-1,0),(0,0),(0,-1),(0,1)):
                waiting = (dy, dx) == (0,0)
                due = tick + (1 if waiting else 2)
                dest, target = row+dy, x+dx*pitch
                if due > slots or not pitch*.48 <= target <= board.width-pitch*.48:
                    continue
                end = due*turn
                if waiting:
                    clearance = lane.clearance(x, start, end)
                elif dx:
                    # The frog moves horizontally while both it and traffic occupy this lane.
                    begins = max(start, enter-camera_frame)
                    finishes = min(end, leave+camera_frame)
                    clearance = min(lane.clearance(x, start, begins),
                                    lane.swept_clearance(x, begins, target, finishes),
                                    lane.clearance(target, finishes, end))
                else:
                    clearance = min(lane.clearance(x, start, leave),
                                    lanes[dest].clearance(target, enter, end))
                if clearance < pitch*.45:
                    continue
                margin = min(worst, clearance)
                key = dest, column+dx
                previous = paths[due].get(key)
                if previous is None or margin > previous[1]:
                    paths[due][key] = ((dy,dx) if first is None else first, margin)
    # Future traffic outside the photographed lane cannot certify the whole route.
    # Re-read it on arrival. Keep the last reachable square clear through the
    # observed command delay so a subsequent decision can take effect.
    if partial and approach is not None and all(lanes[i].spans for i in range(board.divider+1, board.row)):
        return approach[1]
    return None


class TrafficHistory:
    """Reconstruct incoming road margins once consecutive pictures repeat."""
    def __init__(self):
        self.cameras = []

    def record(self, seconds, board):
        if board is None:
            return
        cameras = self.cameras
        if cameras and (seconds <= cameras[-1][0] or cameras[-1][1].shape != board.strips.shape):
            cameras.clear()
        cameras.append((seconds, board.strips, board.visible))
        if len(cameras) > 240:
            del cameras[0]

    def repeated(self, row, turn):
        cameras = self.cameras
        if len(cameras) < 10:
            return None
        now, current, visible = cameras[-1]
        sample = slice(3,-3,3)
        signature = current[row,sample]
        if min(signature.sum(), (~signature).sum()) < 5:
            return None
        def difference(earlier, later):
            _, a, va = earlier
            _, b, vb = later
            valid = va[row,sample] & vb[row,sample]
            if valid.mean() < .70:
                return 1.
            return float(np.count_nonzero((a[row,sample] ^ b[row,sample]) & valid) / valid.sum())
        candidates = []
        for i in range(3,len(cameras)-5):
            period = now-cameras[i][0]
            if difference(cameras[i], cameras[-1]) > .04:
                continue
            differences = []
            for back in (1,2,3):
                if abs(now-cameras[-1-back][0] - (cameras[i][0]-cameras[i-back][0])) > turn*.2:
                    break
                differences.append(difference(cameras[i-back], cameras[-1-back]))
            if len(differences) == 3 and max(differences) <= .04:
                candidates.append((max(differences),period))
        return min(candidates)[1] if candidates else None

    def extend(self, board, lanes, turn, horizon):
        if not self.cameras:
            return
        now = self.cameras[-1][0]
        for row in range(board.divider+1, len(lanes)-1):
            lane = lanes[row]
            if not lane.spans or abs(lane.speed)*horizon < board.pitch:
                continue
            period = self.repeated(row,turn)
            if period is None:
                continue
            pad = min(board.width*2, int(abs(lane.speed)*horizon)+2)
            origin = pad if lane.speed > 0 else 0
            known = np.zeros(board.width+pad, dtype=np.int16)
            blocked = np.zeros_like(known)
            for earlier, strips, visible in self.cameras:
                ahead = earlier + period - now
                if not 0 < ahead <= min(horizon, period):
                    continue
                # Bring the old photograph forward by one observed cycle, then
                # project its visible vehicles back to the current strip.
                offset = origin - round(lane.speed*ahead)
                left, right = max(0,offset), min(len(known),offset+board.width)
                if right <= left:
                    continue
                cols = slice(left-offset,right-offset)
                known[left:right] += visible[row,cols]
                blocked[left:right] += strips[row,cols] & visible[row,cols]
            safe = (known >= 2) & (blocked == 0)
            safe[origin:origin+board.width] = False
            for left,right in lane.spans:
                safe[origin+left:origin+right] = True
            lane.spans = [(left-origin,right-origin) for left,right in runs(safe)]


def half_image(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        image.draft('RGB', (max(1,image.width//2),max(1,image.height//2)))
        return np.asarray(image.convert('RGB')).astype(np.int16)


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return list(zip(edges[::2].tolist(),edges[1::2].tolist()))


def common_color(pixels):
    cells = pixels.reshape(-1,3) // 24
    bins = np.bincount(cells[:,0]*121 + cells[:,1]*11 + cells[:,2])
    index = int(bins.argmax())
    cell = [index//121, index//11%11, index%11]
    return np.median(pixels.reshape(-1,3)[(cells == cell).all(axis=1)],axis=0)


def painted_shift(old, new, row):
    a, b = old.strips[row], new.strips[row]
    if min(a.sum(),(~a).sum(),b.sum(),(~b).sum()) < 4:
        return None
    # Use a common interior sample window, excluding pixels hidden by the player.
    limit = max(2, round(new.pitch*1.55))
    scores = []
    for delta in range(-limit,limit+1):
        before = slice(limit-delta,len(a)-limit-delta)
        after = slice(limit,len(a)-limit)
        valid = old.visible[row,before] & new.visible[row,after]
        if valid.sum() >= new.pitch*2:
            scores.append((np.count_nonzero((a[before] ^ b[after]) & valid)/valid.sum(),abs(delta),delta))
    if not scores or min(scores)[0] > .16:
        return None
    return float(min(scores)[2])


@dataclass
class PaintedCourt:
    bounds: tuple
    pitch: float
    ys: np.ndarray
    divider: int
    background: list
    player_color: np.ndarray
    goals: tuple

    @classmethod
    def calibrate(cls, before, now):
        if before.shape != now.shape:
            return None
        page = now[-1,-1]
        ink = np.max(np.abs(now-page),axis=2) > 42
        xs = np.flatnonzero(ink.mean(axis=0) > .25)
        ys = np.flatnonzero(ink.mean(axis=1) > .25)
        if not len(xs) or not len(ys):
            return None
        left,top,right,bottom = int(xs[0]),int(ys[0]),int(xs[-1])+1,int(ys[-1])+1
        current = now[top:bottom,left:right]
        earlier = before[top:bottom,left:right]
        height,width = current.shape[:2]
        motion = (np.max(np.abs(current-earlier),axis=2)>35).mean(axis=1)
        if motion.max() < .03:
            return None
        estimates = []
        for rows in range(7, min(25,height//7)+1):
            pitch = height / rows
            centers = ((np.arange(rows)+.5)*pitch).astype(int)
            boundaries = (np.arange(1,rows)*pitch).astype(int)
            def band(indices,fraction):
                offset = np.arange(-int(pitch*fraction),int(pitch*fraction)+1)
                return motion[np.clip(indices[:,None]+offset,0,height-1)].mean()
            estimates.append((band(centers,.19) - band(boundaries,.07), rows, pitch, centers))
        if not estimates:
            return None
        _,rows,pitch,centers = max(estimates,key=lambda v:v[0])
        if width < 5*pitch:
            return None
        colors = [common_color(current[max(0,y-1):y+2:2,::2]) for y in centers]
        bottom_color = colors[-1]
        dividers = [i for i in range(2,rows-2) if np.max(np.abs(colors[i]-bottom_color)) < 30
                    and np.max(np.abs(colors[i-1]-bottom_color)) > 48
                    and np.max(np.abs(colors[i+1]-bottom_color)) > 48]
        if len(dividers) != 1 or np.max(np.abs(colors[1]-colors[-2])) < 55:
            return None
        radius = max(2,int(pitch*.33))
        band = current[centers[-1]-radius:centers[-1]+radius+1,2:-2]
        foreground = (np.max(np.abs(band-bottom_color),axis=2)>70) & (band.max(axis=2)-band.min(axis=2)>50)
        groups = [(a,b) for a,b in runs(foreground.sum(axis=0)>1) if .17*pitch < b-a < 1.15*pitch]
        if len(groups) != 1:
            return None
        a,b = groups[0]
        player = common_color(band[:,a:b][foreground[:,a:b]])
        target = np.max(np.abs(current[centers[0]]-colors[0]),axis=1)>45
        goals = tuple((a,b) for a,b in runs(target) if .45*pitch < b-a < 2.5*pitch)
        if len(goals) < 2:
            return None
        return cls((left,top,right,bottom),pitch,centers,dividers[0],colors,player,goals)

    def read(self, rgb):
        left,top,right,bottom = self.bounds
        court = rgb[top:bottom,left:right]
        radius = max(2,int(self.pitch*.33))
        strips = []
        visible = np.ones((len(self.ys),right-left),dtype=bool)
        positions = []
        for i,y in enumerate(self.ys):
            band = court[y-radius:y+radius+1]
            foreground = np.max(np.abs(band-self.player_color),axis=2)<44
            marks = np.flatnonzero(foreground.sum(axis=0) >= 2)
            if len(marks) >= 3 and .18*self.pitch <= marks[-1]-marks[0]+1 <= 1.12*self.pitch:
                positions.append((i,float(np.mean(np.nonzero(foreground)[1]))))
                visible[i,max(0,marks[0]-2):min(right-left,marks[-1]+3)] = False
            obj = np.max(np.abs(band[::2]-self.background[i]),axis=2) > 44
            strip = obj.mean(axis=0) > .22
            # Combine short interior gaps in one painted vehicle or platform.
            for a,b in runs(~strip):
                if a and b<len(strip) and b-a <= .13*self.pitch:
                    strip[a:b] = True
            strips.append(strip)
        if len(positions) != 1:
            return None
        row, x = positions[0]
        banks = tuple(i in (0,self.divider,len(self.ys)-1) for i in range(len(self.ys)))
        return Board(left,top,self.pitch,right-left,x,row,self.divider,banks,np.array(strips),visible,self.goals)

    def vertical_progress(self, jpeg, row, x, dy):
        """Locate the colored piece along the vertical path of a requested hop."""
        left, top, _, _ = self.bounds
        radius = self.pitch * .55
        mid = self.ys[row]
        target = mid + dy * self.pitch
        y0 = max(0, int(min(mid, target) - radius))
        y1 = int(max(mid, target) + radius) + 1
        x0 = max(0, int(x - radius))
        x1 = int(x + radius) + 1
        band = half_image(jpeg)[top+y0:top+y1, left+x0:left+x1]
        ys, xs = np.nonzero(np.max(np.abs(band-self.player_color), axis=2) < 44)
        if len(xs) < max(8, self.pitch**2 * .04) or np.ptp(ys) > self.pitch*.85:
            return None
        return dy * (y0 + float(np.median(ys)) - mid) / self.pitch


class CrossingClock:
    """Measure when a hop changes lanes on the supplied camera clock."""
    def __init__(self):
        self.pending = None
        self.samples = []

    def observe(self, court, frames, step):
        if self.pending is None:
            return
        issued, row, x, dy = self.pending
        for seconds, jpeg in frames:
            age = seconds - issued
            if age <= 0:
                continue
            if age > step * 2:
                self.pending = None
                break
            progress = court.vertical_progress(jpeg, row, x, dy)
            if progress is not None and .5 <= progress <= 1.1:
                self.samples = (self.samples + [age])[-5:]
                self.pending = None
                break

    def delay(self, nominal, frame):
        if not self.samples:
            return nominal
        # The half-row crossing occurred between this camera and its predecessor.
        return max(frame, float(np.median(self.samples)) - frame / 2)


class LaneCrossing:
    def __init__(self, keys):
        self.keys = dict(zip(((-1,0),(0,-1),(0,1),(1,0)), keys))
        self.painted = None
        self.plain = False
        self.last_hop = float('-inf')
        self.clock = CrossingClock()
        self.traffic = TrafficHistory()

    def decide(self, obs):
        recent = getattr(obs, 'frames', ())
        if len(recent) < 2:
            return 'skip', {}
        seconds = obs.elapsed_s - recent[0][0]
        if not .04 <= seconds <= .25:
            return 'skip', {}
        fps = obs.info.get('fps', 20)
        turn = obs.info.get('grid_frames', 4)
        board = None if self.painted else read_board(obs.image)
        if board is not None:
            self.plain = True
        if self.plain:
            earliest = read_board(recent[0][1])
            shift = lane_shift
        else:
            rgb = half_image(obs.image)
            old_rgb = half_image(recent[0][1])
            if self.painted is None:
                self.painted = PaintedCourt.calibrate(old_rgb, rgb)
            if self.painted is None:
                return 'skip', {}
            self.clock.observe(self.painted, recent, 2*turn/fps)
            board = self.painted.read(rgb)
            self.traffic.record(obs.elapsed_s, board)
            if obs.elapsed_s - self.last_hop < (2*turn-.25)/fps:
                return 'skip', {}
            earliest = self.painted.read(old_rgb)
            shift = painted_shift
        if board is None or earliest is None:
            return 'skip', {}
        lanes = lanes_before_move(earliest, board, seconds, shift)
        if lanes is None:
            return 'skip', {}
        step,delay = (2*turn / fps, turn / fps) if self.painted else (turn / fps, 1 / fps)
        uncertainty = 0.
        if self.painted:
            delay = self.clock.delay(1.5*turn/fps, 1/fps)
            uncertainty = .5/fps
        direction = None
        if self.painted and board.row > board.divider:
            self.traffic.extend(board, lanes, turn/fps, ((board.row-board.divider)*2+6)*turn/fps)
            direction = road_to_pavement(board, lanes, turn/fps, delay, 1/fps,
                                         partial=not board.banks[board.row])
            if direction is None and board.banks[board.row]:
                return 'skip', {}
        if direction is None:
            direction = next_hop(board, lanes, step, delay, uncertainty)
        if direction in self.keys:
            if self.painted:
                self.last_hop = obs.elapsed_s
                if direction[0] and lanes[board.row].kind in ('road', 'bank'):
                    self.clock.pending = (obs.elapsed_s, board.row, board.x, direction[0])
                return 'press_key', {'key': self.keys[direction], 'hold_ms': round(1000/fps)}
            return 'press_key', {'key': self.keys[direction]}
        return 'skip', {}
