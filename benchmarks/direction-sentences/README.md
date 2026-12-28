# Four keys, four sentences

The player knew which way to go. It needed all four keys in one sentence before it would move. With a period or a line break between keys, it stood still for 75 seconds across two games.

I changed how it reads the supplied controls. It groups adjacent key instructions under one movement heading and checks that every direction and key occurs once. The route planners and the games use the same code as the [previous player](../notebook-receipts/README.md). [Reader change](directions.patch)

![Same two games at the same times, before and after the change](comparison.png)

| Live practice | Previous | Revised |
| --- | ---: | ---: |
| Warehouse, 45 seconds | 0 presses | All seven crates parked in 7.0 seconds |
| Number tiles, 30 seconds | 0 presses | 70 verified slides, 648 confirmed merge points |

I held the seed, instructions and starting pictures fixed within each pair. The warehouse win appeared after 34 presses. The tile player sent 73 presses. Two resulting boards were too hard to read and the last move ran out of pictures. I left those three out. The figure shows the last still grid at 25.2 seconds. Its count is the number of presses the game had acknowledged by then. [Camera evidence](verified.json) · [Original pictures and requests, 5.6 MiB](cameras.tar.xz)

## What counted

The organizer takes 20 pictures a second and asks for a decision five times a second. The [old reader](comparison.json) looked only at decision pictures. It verified zero moves. Many tiles were already moving again by the next decision.

I kept that result and used the project's [existing slide judge](../settled-slides/judge.py) on the original 20 Hz stream. It checks the delivered key, the pictured boards and the legal slide between them. I pinned this method and the 46-move minimum before the revised game. The 46th confirmed move came 19.35 seconds in. [Reader checks](fast_evidence.py) · [Freeze](freeze.json)

My [first attempt](first-directions.patch) broke lists that already had a comma or semicolon before a line break. It could also ignore a fifth key introduced with “or.” I rejected it despite a seven-second win and 73 confirmed slides. I added both failures to the tests, froze the new player, drew another seed and played both games again against the recorded control. [First decision pictures](first-comparison.json) · [First full camera check](first-verified.json) · [Regression tests](test_legends.py)

## Did the change generalize?

I tried all 24 key assignments on the same opening pictures for walking, sliding and steering. The previous player got 72 of 72 with semicolons and zero with either periods or line breaks. The revised player got 72 of 72 in all three formats.

After freezing it, I shuffled the key sets and direction order and included later pictures from all three games. It matched 360 expected key presses per format. Across both rounds it stayed idle on all 96 incomplete, contradictory or unrelated instructions. These replays check decisions on recorded observations. The two live games above measure what those decisions achieved. [Previous](baseline.json) · [Seed](draw.json) · [Recorded trials](shuffled.json)

All 1,112 installed tests passed. All 596 starter actions and pictures matched. The private offline CPU save returned 35 matching source cells and seven compiled helpers. I restored its Python files and ran them locally with the same native helpers. All 373 replies in the two games matched, along with both sets of instruction trials and all 298 decisions from the [receipt repair](download-receipts.json). I selected this notebook for practice. [Starters](stock-comparison.json) · [Kaggle](hosted.json) · [Returned instructions](repeat.json) · [Returned games](download-live.json) · [Selection](selection.json)

## Reproduce

Run from this directory with Python 3.12, the practice runner’s dependencies and a C compiler available as `cc`. Set `SOURCE` to the extracted [bar-redraw source](https://github.com/lucronn/sdcp/releases/download/bar-redraw/practice-source.tar.gz) and `KIT` to the extracted API 1.3 organizer kit. Use fresh output paths. The [setup notes](../unfamiliar-game-coverage/README.md) give the archive digest. The [helper installer](../four-in-a-row/build.py) runs the notebook’s build cell locally.

```sh
python -B ../notebook-receipts/rebuild.py "$SOURCE" "$KIT" .. builds
python -B build_legends.py builds/receipts/sdcp-contest.ipynb "$SOURCE" "$KIT" .. revised
python -I -B test_legends.py revised/modules "$KIT"
export INSTALLED="$PWD/revised/source"
cp -R revised/modules "$INSTALLED"
cp "$SOURCE/notebook_imports.py" "$INSTALLED/"
python -B - <<'PY'
from pathlib import Path
from runpy import run_path

install_helpers = run_path("../four-in-a-row/build.py")["install_helpers"]
install_helpers(Path("revised"))
PY
tar -xf openings.tar.xz
tar -xf cameras.tar.xz
python -I -B openings.py "$INSTALLED" "$KIT" .. revised/sdcp-contest.ipynb openings/walk openings/numbers check.json --seed 456689436339718
python -I -B replay_live.py "$INSTALLED" "$KIT" .. revised/sdcp-contest.ipynb candidate/walk/game candidate/numbers/game replies.json
python -B figure.py control candidate paired.png
```

I tested these commands from a fresh extraction of the release. The rebuilt notebook matched byte for byte, the two replays matched every decision and all four board crops matched pixel for pixel. Local compiler and font differences can change the compiled file hashes and the lettering in the figure.

The [opening archive](openings.tar.xz) includes the pictures needed for the first five walk decisions and first sixteen slide decisions. The trail uses the earlier [wide recording](../growing-trail/vacated/trial-wide.tar.xz). For new live games, [play.py](play.py) uses the staged public fixtures. The full audit also checks the installed notebook files and the organizer's server receipt in the original game directory. [Build](build.json) · [Issue 367](https://github.com/lucronn/sdcp/issues/367)
