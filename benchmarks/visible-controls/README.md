# Four wins on familiar games, four draws at zero on new ones

I kept [#385](../number-instructions/selection.json) as my practice player. I needed to beat it on three of six games I could study and two of four games written after I froze the code. I beat it on four of the first six. On the new games both players spent all 596 turns apiece waiting. [Decision](selection.json) · [Original plan](https://github.com/lucronn/sdcp/issues/388)

[Watch the six familiar games](../../media/practice-demos/visible-controls/known.mp4) · [Watch the four new games](../../media/practice-demos/visible-controls/fresh.mp4)

| Game | #385 | #388 | What changed |
| --- | ---: | ---: | --- |
| Breakwater Rally | 0 | 8 | The player recognized joined arrow key names and picked the ball out of its fading trail. |
| Aurora Range | 0 | 8 | It tracked the moving gold target separately from the red obstacles. |
| Jewel Trays | 0 | 8 | It recognized matching shapes and dragged one jewel when the rules allowed either dragging or two clicks. |
| Night Shift Freight | 3 | 8 | It planned pushes and remembered a delivery pad when the robot covered it. |
| Parcel Dash | 0 | 0 | Both waited. |
| Orchard Ferry | 0 | 0 | Both waited. |

Each game has eight possible points. The [recordings](known/cameras/) cover every turn, including the two games I left alone. [Scores](known/results.json) · [Earlier player replay](known/parent-replay.json) · [New player replay](known/trial-replay.json)

## What stopped the first move

Every new game had a successful opening check. Both players then saw identical pictures for all 30 seconds of each game. The new player’s slowest reply took 24.9 ms of its 200 ms allowance. The problems showed up before it chose a move.

| New game | #385 | #388 | Where the new player stopped |
| --- | ---: | ---: | --- |
| Tide Rally | 0 | 0 | The game waited for the player to serve. The player waited for the ball to move. All 596 pictures were identical. |
| Sunken Stars | 0 | 0 | The first target click also starts the clock. The player looked for a separate start control and stopped before aiming. |
| Prism Pact | 0 | 0 | It read “Only horizontal” and rejected the swap. The next two words were “and vertical.” |
| Dock Shift | 0 | 0 | It found the arrow keys. It rejected the board because it expected a solid wall around the edge. Several edge squares were floor. |

The [new player replay](fresh/trial-replay.json) records the code paths that returned each action. The stopping points in the rebuilt modules are `paddle.py:459`, `agent.py:8850`, `group_puzzle.py:182` and `crate_puzzle.py:602`. The board check is at `crate_puzzle.py:148`. A separate check of the star instructions also failed to identify the timed target in `targeting.py`. [Scores](fresh/results.json) · [Earlier player replay](fresh/parent-replay.json) · [Camera archives](fresh/cameras/)

I replayed **2,980 decisions** from 11,920 pictures and checked 2,960 acknowledgements. Every decision matched. The player passed 109 tests and reproduced 447 decisions from three older puzzle runs. Each game had one seed and two local players. My public Kaggle score is **0.164**.

## How I ran it

I used the [six games from #387](../independent-circuit/) during development. I restored the earlier player’s six recordings and their six opening checks. I ran the new player on the same seeds and checked the old scores against the original archive.

After I [froze both players](https://github.com/lucronn/sdcp/issues/388#issuecomment-8173910848), three coding agents wrote [four games](games/) without access to the players or the earlier games. They knew the mechanics, timing, screen size and score display. All four opening checks worked on the first try. I [posted the registration](https://github.com/lucronn/sdcp/issues/388#issuecomment-8173957168) before running either player. Each pair ran in separate browser processes. I alternated which player went first. [Original files and hashes](authors.json) · [Known settings](known/registration.json) · [New settings](fresh/registration.json)

The organizer’s local browser supplied the rules, controls, input feedback and four 640 × 400 JPEGs every 200 ms. Each player got 30 seconds. I compared every picture through the first different decision. I measured points from eight lights on the game screen. Each six-second opening check ran separately with fixed inputs to confirm that scoring was possible. The videos play the two contestants at 4× speed and the opening check at normal speed.

The [development log](pilots.json) includes a paddle test that showed eight points but replaced nine commands. I rejected it, shortened each hold to leave 50 ms for release and verified eight returns with zero replacements. I counted only registered runs in the comparison.

[Build](build.json) · [Source changes](controls.patch) · [Test report](regressions.json) · [Earlier puzzle checks](retention.json) · [Known openings](known/controls.json) · [New openings](fresh/controls.json) · [Known video details](known/film.json) · [New video details](fresh/film.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit are sufficient to verify the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
known=ade73cd42368dc50f780656b9b7bfd7be778fb3d1240b4e86539eb71352961c6
fresh=d9d6547278cbfba2c0e6429f5bedd6c4355be5d30e9a0c4141027501d10e4088

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore known "$known"
restore fresh "$fresh"
python -I -B "$out/known/test_circuit.py" "$out/known" .. "$KIT"
python -I -B select.py . "$known" "$fresh" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) hashes and applies the [evaluation patch](evaluation.patch) outside the checkout. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#385 notebook](../number-instructions/README.md#reproduce) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. The last step uses FFmpeg with libx264.

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B regressions.py .. "$out/trial/modules" "$KIT" "$out/regressions.json"
python -I -B retention.py .. "$KIT" "$book" "$out/retention.json"

replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$PARENT" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
}
replay known "$known"
replay fresh "$fresh"
```

Compare the per-game requests, tools and arguments. Native binary hashes can vary with the compiler. The recordings use Playwright 1.60.0 and Chrome 148.0.7778.96. To run a new browser comparison, use an empty output folder and generate a new registration after the opening checks. Each recording has its own timings.

```sh
play="$out/new"
python -I -B prepare.py fresh .. build.json "$play"
python -I -B "$play/circuit.py" prove "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/controls.json" --controls
python -I -B "$play/circuit.py" freeze "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$play/registration.json")
python -I -B "$play/circuit.py" play "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/results.json" --registration "$pin"
```
