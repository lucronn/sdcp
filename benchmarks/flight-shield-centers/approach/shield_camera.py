"""Check native white-shield silhouettes and blue arcs around the moving hull in the original JPEGs."""
from io import BytesIO
from math import dist, hypot
from pathlib import Path
import json

import numpy as np
from PIL import Image

TEMPLATE = json.loads((Path(__file__).with_name("shield-shape.json")).read_bytes())
SHAPE = np.array([[int(x) for x in row] for row in TEMPLATE["mask"]], dtype=bool)


def icon(image, mark):
    x,y = (round((v+.5)*8) for v in mark)
    pixels = np.asarray(image.crop((x-20,y-20,x+21,y+21)),dtype=np.int16)
    low = pixels.min(axis=2)
    white = (low>=184) & (pixels.max(axis=2)-low<=40)
    if white.sum() < SHAPE.sum()*.87:
        return False
    windows = np.lib.stride_tricks.sliding_window_view(white,SHAPE.shape)
    intersection = (windows & SHAPE).sum(axis=(-1,-2))
    union = windows.sum(axis=(-1,-2)) + SHAPE.sum() - intersection
    return bool(np.any(intersection >= .87*union))


def ring(image, ship):
    if ship is None:
        return False
    x,y = (round((v+.5)*8) for v in ship)
    pixels = np.asarray(image.crop((x-100,y-100,x+101,y+101)),dtype=np.int16)
    r,g,b = pixels.transpose(2,0,1)
    yy,xx = np.nonzero((b-r>42) & (b-g>14) & (g-r>12) & (r<150) & (b<215))
    if len(xx)<160:
        return False
    xx, yy = xx.astype(float)-100, yy.astype(float)-100
    design = np.column_stack((2*xx,2*yy,np.ones(len(xx))))
    cx,cy,_ = np.linalg.lstsq(design,xx**2+yy**2,rcond=None)[0]
    radii = np.hypot(xx-cx,yy-cy)
    radius = np.median(radii)
    support = abs(radii-radius) <= 4
    if not 49 <= radius <= 59 or hypot(cx,cy)>42 or np.mean(support)<.75:
        return False
    angles=np.degrees(np.arctan2(yy[support]-cy,xx[support]-cx))%360
    bins=np.bincount((angles//30).astype(int),minlength=12)
    return bool(np.count_nonzero(bins>=6)>=6)


def inspect(game, packets):
    from agent import game_frame, player_ship, white_pixels, flight_shields
    # The released detector nominates locations. The independent native-size
    # silhouette confirms the object even while it is missing from the small image.
    candidates = set()
    for view in packets:
        key=view["image"]
        im,_=game_frame((game/"pictures"/(key+".jpg")).read_bytes())
        r,g,b=im.split()
        candidates.update(flight_shields(r,g,b,white_pixels(r,g,b)))
    candidates=sorted(candidates)
    frames=[]
    for packet in packets:
        for elapsed,key in packet["recent"]:
            raw=(game/"pictures"/(key+".jpg")).read_bytes()
            im,size=game_frame(raw)
            if size != (1600,1000):
                raise ValueError("The independent shield reader requires the original 1600 by 1000 camera")
            r,g,b=im.split()
            hull=player_ship(r,g,b,white_pixels(r,g,b))
            with Image.open(BytesIO(raw)) as native:
                marks = [p for p in candidates if icon(native,p)]
                protected = ring(native,hull)
            frames.append(dict(frame=round(elapsed*20),jpeg=key,ship=hull,marks=marks,ring=protected))
    return frames


def pickups(frames):
    events=[]
    for i in range(6,len(frames)-1):
        now,following=frames[i:i+2]
        if not now["ring"] or not following["ring"] or now["jpeg"]==following["jpeg"]:
            continue
        if any(row["ring"] for row in frames[i-5:i]) or events and now["frame"]-events[-1]["frame"]<12:
            continue
        history=frames[max(0,i-10):i]
        spots={tuple(p) for row in history for p in row["marks"]}
        for spot in sorted(spots):
            before=[r for r in history if spot in map(tuple,r["marks"])]
            if len(before)<2 or now["frame"]-before[-1]["frame"]>6:
                continue
            close=any(r["ship"] and dist(r["ship"],spot)<=15 for r in before)
            gone=all(spot not in map(tuple,r["marks"]) for r in (now,following))
            if close and gone and now["ship"] and dist(now["ship"],spot)<=18:
                events.append(dict(frame=now["frame"],seconds=now["frame"]/20,position=spot,
                                   icon_frames=[r["frame"] for r in before[-2:]],
                                   ring_frames=[now["frame"],following["frame"]]))
                break
    return events


def appearances(frames, events):
    result=[]
    for spot in sorted({tuple(p) for row in frames for p in row["marks"]}):
        sightings=[r for r in frames if spot in map(tuple,r["marks"])]
        groups=[]
        for row in sightings:
            if not groups or row["frame"]-groups[-1][-1]["frame"]>20:
                groups.append([])
            groups[-1].append(row)
        for group in groups:
            if len(group)<2:
                continue
            first,last=group[0]["frame"],group[-1]["frame"]
            near=[dist(r["ship"],spot) for r in group if r["ship"]]
            matches=[ev["frame"] for ev in events if tuple(ev["position"])==spot and first<=ev["frame"]<=last+6]
            result.append(dict(position=spot,first=first,last=last,pictures=len(group),
                               closest_px=round(min(near),2) if near else None,confirmed_ring_frames=matches))
    return result
