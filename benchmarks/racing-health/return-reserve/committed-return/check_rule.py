"""Verify the two installed source variants on stripe edges and unchanged cars."""
from hashlib import sha256
from pathlib import Path
import sys

source,kit,role=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3]
sys.path[:0]=[str(source),str(kit)]
from agent import price_racing_detour
from triplets import HERE
from pair import read

assert sha256((source/'agent.py').read_bytes()).hexdigest()==read(HERE/'builds.json')[role]['agent']
for delta in (-18,-7.5,-7,0,7,7.5,18):
    for new in (-18,-7.5,-7,0,7,7.5,18):
        arrived=abs(delta)>7 and abs(new)<=7
        assert price_racing_detour(127.5+delta,127.5+new,127.5)==(arrived if role=='returning' else not arrived)
print(role,'verified on 49 stripe-boundary combinations')
