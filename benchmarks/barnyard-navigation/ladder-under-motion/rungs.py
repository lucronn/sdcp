"""Locate a run of equally spaced horizontal gold rungs in a rendered crop."""
from statistics import median

import numpy as np


def runs(mask):
    transitions = np.diff(np.r_[False, mask, False].astype(np.int8))
    return zip(np.flatnonzero(transitions == 1), np.flatnonzero(transitions == -1))


def center(image, cursor=None):
    rgb = np.asarray(image.convert('RGB'), dtype=np.int16)
    red, green, blue = rgb.transpose(2, 0, 1)
    gold = (red > 165) & (green > 108) & (red - blue > 77) & (green - blue > 42)
    if cursor is not None:
        x, y = map(round, cursor)
        gold[max(0,y-20):max(0,y+21), max(0,x-20):max(0,x+21)] = False
    groups = []
    for y, line in enumerate(gold):
        for left, stop in runs(line):
            if not 7 <= stop-left <= image.width//2:
                continue
            for group in groups:
                if abs(group[0][1] - left) <= 3 and abs(group[0][2] - stop) <= 3:
                    break
            else:
                group = []
                groups.append(group)
            group.append((y,int(left),int(stop)))
    centers = []
    for group in groups:
        bands = []
        for y, left, stop in group:
            if not bands or y > bands[-1][-1] + 1:
                bands.append([])
            bands[-1].append(y)
        heights = [median(band) for band in bands if 1 <= len(band) <= 5]
        gaps = np.diff(heights)
        if len(gaps) < 3 or min(gaps) < 5 or max(gaps) > 30 or max(abs(gaps-median(gaps))) > 2:
            continue
        centers.append(float(median((left+stop-1)/2 for _,left,stop in group)))
    return centers[0] if len(centers) == 1 else None
