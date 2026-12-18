"""Feed the exact contested picture sequence into the staged Linux practice observer."""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from urllib.request import urlopen


def run(project, ledger, photos, commit):
    sys.path.insert(0,str(project))
    from maze_terrain_witness import WitnessReadings
    reader=WitnessReadings()
    source=sha256(Path(inspect.getfile(WitnessReadings)).read_bytes()).hexdigest()
    out=[]
    for row in json.loads(ledger.read_bytes()):
        key=row['image_sha256']
        file=photos/(key+'.jpg')
        if not file.is_file():
            url='https://raw.githubusercontent.com/lucronn/sdcp/'+commit+'/benchmarks/maze-pickup-text/pictures/'+file.name
            with urlopen(url,timeout=8) as response:data=response.read()
            assert sha256(data).hexdigest()==key
            photos.mkdir(exist_ok=True);file.write_bytes(data)
        data=file.read_bytes();assert sha256(data).hexdigest()==key
        cells,hud=reader.observe(data,row['frame'],row['grid_frames'],row['previous'])
        assert hud==row['hud']
        out.append(dict(frame=row['frame'],image=key,tile=cells[427],changes=reader.terrain.changes))
    return dict(observer=source,observations=out)


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:4]),sys.argv[4]),indent=2))
