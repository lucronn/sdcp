"""Install the authentic game logic and the pinned organizer in an offline practice kit."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
CASES = {
    "wide": ("faint", (840,680), "2033-06-03", "shade-wide-v1"),
    "narrow": ("faint", (494,760), "2033-06-07", "shade-narrow-v1"),
    "circles": ("circles", (990,620), "2033-06-11", "shade-circles-v1"),
}
UPSTREAM = {
    "faint": ("rahulatrkm/faint","74f7e25e3d83cf2031e66dbc82887460f0f04510",
              "4292952196db730c104b63d5efc375ee74286bb04e39a48bcb1138ebbee0836b"),
    "circles": ("jesusgm/color-hunter","53f9aeb5212bc389b137bb8c814ad79a1b5f3b40",
                "adbb63e198002d8ab0c7a7022b4079a24d53371d4c3fbefb37070b1f39586f70"),
}


def stage(sdk, archive, dest, case):
    game, viewport, _, _ = CASES[case]
    repo, commit, digest = UPSTREAM[game]
    if not archive.exists():
        with urlopen(f"https://codeload.github.com/{repo}/tar.gz/{commit}",timeout=35) as request:
            body=request.read()
        if sha256(body).hexdigest()!=digest: raise ValueError("Unexpected upstream archive")
        archive.write_bytes(body)
    if sha256(archive.read_bytes()).hexdigest()!=digest: raise ValueError("Unexpected upstream archive")
    dest.mkdir(parents=True,exist_ok=False)
    kit = json.loads((HERE.parent/"submission-output/public-roster/hosted-linux/inputs.json").read_bytes())
    for name,pin in kit["files"].items():
        if name.startswith(("gga/","kaggle_evaluation/")):
            data=(sdk/name).read_bytes()
            if sha256(data).hexdigest()!=pin: raise ValueError(f"Changed organizer file {name}")
            item=dest/name
            item.parent.mkdir(parents=True,exist_ok=True)
            item.write_bytes(data)
    target=dest/"assets/board"
    target.mkdir(parents=True)
    with tarfile.open(archive) as bundle:
        for item in bundle:
            if not item.isfile(): continue
            path=Path(*Path(item.name).parts[1:])
            if ".." in path.parts or path.is_absolute(): raise ValueError("Invalid asset path")
            name=str(path)
            if game=="circles" and name.startswith("docs/"):
                path=path.relative_to("docs")
            elif name not in (("LICENSE","index.html") if game=="faint" else ("LICENSE",)):
                continue
            data=bundle.extractfile(item).read()
            if game=="circles" and str(path)=="index.html":
                if data.count(b'"/color-hunter/')!=5: raise ValueError("Unexpected upstream asset roots")
                data=data.replace(b'"/color-hunter/',b'"./')
            local=target/path
            local.parent.mkdir(parents=True,exist_ok=True)
            local.write_bytes(data)
    goal=("Find the one tile whose shade is different from the other tiles in the grid. Clear as many rounds as possible."
          if game=="faint" else "Choose the one circle whose color differs from the rest. Try to reach the highest level.")
    manifest={"default_minutes":0.5,"default_viewport":list(viewport),"games":{"board":{"title":"Perception game",
              "genre":"Puzzle","published":False,"entry":"board/index.html","description":goal,
              "controls":"Click a piece to choose it."}}}
    (dest/"games.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    sdk,archive,dest,case=sys.argv[1:]
    stage(Path(sdk),Path(archive),Path(dest),case)
