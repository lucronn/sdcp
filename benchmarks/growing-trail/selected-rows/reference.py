"""Record the exact coordinates and RGB values used by the preceding full-frame player."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from camera import BOARDS, HERE, actions, digest, packed, player_for, read, save


def capture(previous,kit,out):
    assert digest(previous/"sdcp-contest.ipynb")==read(HERE/"release.json")["notebook"]
    out.mkdir(parents=True)
    summary={}
    for board in BOARDS:
        player, trail, catalog, records, archive=player_for(previous,kit,board)
        frames={round(t*20):jpeg for obs,_ in records for t,jpeg in obs.frames}
        maps,rows={},[]
        original_observe,original_read=trail.TrailPlayer.observe,trail.Grid.read
        tick=0
        def observe(self,rgb,boxes,now):
            nonlocal tick
            tick=round(now*20)
            return original_observe(self,rgb,boxes,now)
        def grid_read(self,rgb):
            left,top,right,bottom=self.edges
            cx,cy=(left+right)//2,(top+bottom)//2
            border_y,border_x=[top,bottom,cy,cy],[cx,cx,left,right]
            colors=rgb[border_y,border_x].tobytes()+rgb[self.ys[:,None],self.xs].tobytes()
            coordinates=dict(xs=self.xs.tolist(),ys=self.ys.tolist(),border_x=border_x,border_y=border_y,
                             width=rgb.shape[1],height=rgb.shape[0])
            identity=sha256(json.dumps(coordinates,sort_keys=True).encode()).hexdigest()
            maps[identity]=coordinates
            rows.append((tick,sha256(frames[tick]).hexdigest(),identity,sha256(colors).hexdigest()))
            return original_read(self,rgb)
        with patch.object(trail.TrailPlayer,"observe",observe),patch.object(trail.Grid,"read",grid_read):
            checks,_=actions(player,catalog,records)
        assert checks["different"]==0 and checks["turns"]==2999 and len({r[0] for r in rows})==len(rows)
        path=out/f"{board}-full-colors.json.gz"
        packed(path,rows)
        summary[board]=dict(**checks,archive=digest(archive),maps=maps,reads=len(rows),ledger_sha256=digest(path))
    save(out/"full-reader.json",summary)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("previous","kit","out"):p.add_argument(key,type=lambda s:Path(s).resolve())
    capture(**vars(p.parse_args()))
