"""Read Linux score digits from labeled camera crops, separately from participant behavior."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

from play import HERE, read
sys.path.insert(0,str(HERE.parents[1]))
from scoreboard import glyphs, match_digit, read_score


def calibrated_reader(author):
    packets=read(author/'pictures.json')
    pictures={round(t*20):v for row in packets for t,v in row['recent']}
    labels=read(HERE/'hud-labels.json')
    bank={str(k):set() for k in range(10)}
    for row in labels:
        assert pictures[row['frame']]==row['image']
        data=(author/'pictures'/(row['image']+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==row['image']
        for char,shape in zip(str(row['points']),glyphs(data),strict=True):
            bank[char].add(int(shape,16))
    assert all(bank.values())

    @lru_cache(maxsize=512)
    def digit(shape):
        return match_digit(shape,bank)

    def score(data):
        return read_score(data,lookup=digit)

    for row in labels:
        data=(author/'pictures'/(row['image']+'.jpg')).read_bytes()
        assert score(data)==row['points']
    return score
