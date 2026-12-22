"""Measure the actual hinted square and the button silhouette on prior Linux stills."""
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
from PIL import Image
import minefield as field

HERE=Path(__file__).resolve().parent

def measure():
    results={}
    original=HERE.parent/"pennant/linux"
    for letter in "fgh":
        path=original/letter/"trial"
        with Image.open(path/"opening.jpg") as first:
            grid=field.opening_grid(np.asarray(first.convert("L"),np.int16))
        with Image.open(path/"finish.jpg") as last:
            pic=last.convert("RGB")
        gray=np.asarray(pic.convert("L"),np.int16)
        board=tuple(field.COVERED if field.raised(tile) else 0 for tile in grid.tiles(gray))
        button=field.flag_button(pic,gray,grid)
        assert button and not button[0]
        old=field.visible_flags(grid,pic,board)
        new=field.visible_flags(grid,pic,board,button)
        assert not old and len(new)==1
        index,=new
        red=field.red_ink(np.asarray(pic,np.int16))
        tile=list(grid.tiles(red))[index]
        y,x=np.nonzero(tile)
        results[letter]=dict(index=index, top_inset=int(y.min()), tile_height=tile.shape[0],
            original_minimum=int(np.ceil(.12*tile.shape[0])),
            picture=sha256((path/"finish.jpg").read_bytes()).hexdigest())
    return results

if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
