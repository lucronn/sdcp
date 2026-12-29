# Six unseen games, 894 identical decisions

I tested the ranked notebook against the newer #385 build. Both cleared three of eight warehouses and stayed still in the other five games. That gives #385 **0 wins, 6 ties and 0 losses**. Each scored in **1 of 6** games. Kaggle's public score for submission 60604440 is **0.164**. This comparison ran locally. [Watch the minute-long replay](../../media/practice-demos/independent-circuit/circuit.mp4) · [Scores](results.json) · [Issue #387](https://github.com/lucronn/sdcp/issues/387)

| Game | Ranked points | Practice points | Ranked inputs | Practice inputs | Matching samples | First different reply, frame | Check scored, frame |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aurora Range | 0 | 0 | 0 | 0 | 596 | None | 8 |
| Parcel Dash | 0 | 0 | 0 | 0 | 596 | None | 9 |
| Jewel Trays | 0 | 0 | 0 | 0 | 596 | None | 18 |
| Orchard Ferry | 0 | 0 | 0 | 0 | 596 | None | 30 |
| Breakwater Rally | 0 | 0 | 0 | 0 | 596 | None | 16 |
| Night Shift Freight | 3 | 3 | 75 | 75 | 596 | None | 16 |

I checked 1,788 decisions against 7,152 camera samples and 1,776 acknowledgements. Each player had 149 decisions in each game. The last decision has no later observation to acknowledge it. The slowest reply took 32.2 ms against a 200 ms limit. All six opening checks earned a point. Each was a short script written for that game and ran separately. [Control results](controls.json) · [Camera archives](cameras/) · [Scoring code](grade.py)

## Where the player got stuck

I replayed the original notebooks against the recorded camera requests. Each reproduced **894 of 894** replies, including every key and argument. I recorded the functions that returned each decision and which instruction readers found a match on the first turn. The timings above come from the browser runs, before I added that tracing to the replay. [Ranked replay](ranked-replay.json) · [Practice replay](practice-replay.json)

All **745 turns** across the five idle games ended the same way for #385. Its drag reader returned without a gesture. The targeting function then returned `skip` before looking for a target in the picture. That happened even on the two games controlled by arrow keys.

| Game | What stopped #385 on the opening |
| --- | --- |
| Aurora Range | Its color list missed gold. It recognized red, the color of the thing to avoid. |
| Parcel Dash | Its crossing rules required water and floating platforms on a road. |
| Jewel Trays | Its swap reader expected an explicit color rule. The objective described identical jewels. The game offered both drag and click, where the reader expects one. |
| Orchard Ferry | Its drag reader rejected “after” in the sentence about where the basket moves after delivery. |
| Breakwater Rally | Its single-paddle reader looked for separate direction words. The controls used the key names `ArrowUp` and `ArrowDown`. |
| Night Shift Freight | Its crate reader missed the destination described as a pad. Both players fell back to the same general grid explorer. |

My next test will check whether the player can match the controls to the objects and movement on screen when the wording changes. I want it to make a legal first move, score and still wait when the instructions conflict.

## What I measured

I froze the notebook from [Kaggle submission 60604440](../falling-blocks/bar-redraw/leaderboard.json) and the [#385 practice notebook](../number-instructions/selection.json). Three independent coding agents each wrote two browser games. Each had the camera size, input clock, mechanics and a shared eight-light display. They worked without seeing the notebooks or earlier games. I posted the settings before either notebook ran. [Original digests](authorship.json) · [Games](games/) · [Registration on GitHub](https://github.com/lucronn/sdcp/issues/387#issuecomment-8173419605) · [Protocol](protocol.md)

I tested the controls before freezing the games. My first test shot missed because the target had already moved during browser startup. I changed the test click from x = 150 to x = 290. [First shot](calibration.json) · [Final control](games/aim.json)

The organizer's local browser ran the players one at a time for 30 seconds each. I alternated who went first. Each had the same seed and instructions. Players saw the game description, controls, recent pictures and input feedback. I read the lights from the 640 × 400 JPEGs at 20 frames per second. The scoring code checks that the pictures match through the first different decision. An input means a reply other than `skip`. The control frame is when the first light became visible.

The [video](../../media/practice-demos/independent-circuit/circuit.mp4) shows each player's view at every decision at 4× speed. The smaller example runs at normal speed and holds its last picture. [Video details](film.json)

I checked one seed per game. These six original games are now public and can serve as regression tests. Transfer to other games needs a fresh set.

## Reproduce the grade

Run from this folder in a checkout that includes the other benchmarks. I used Python 3.12.11 with the organizer's GGA 1.3 practice kit, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the local practice runs directory. Alternatively set `KIT` directly to the directory containing the matching `gga` and `kaggle_evaluation` packages. The registration lists the Python source digests. The grade needs the camera archives and the kit. The notebook files are only needed to rerun the players.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
pin=e13ce35fc023d220c83972db21b587e16d2270af797659d76fda17adb4252a70
python -I -B archive.py unpack cameras "$out"
cp registration.json controls.json "$out/"
python -I -B grade.py "$out" .. "$KIT" "$out/results.json" --registration "$pin"
cmp results.json "$out/results.json"
python -I -B test_circuit.py "$out" .. "$KIT"
```

The tests exercise each lamp count and reject an unreadable lamp, a gap, a changed JPEG, a different frame number, a replaced receipt and a late reply. To rebuild the video with FFmpeg and libx264, use the same restored folder.

```sh
python -I -B film.py "$out" .. "$KIT" "$out/circuit.mp4" --registration "$pin"
```

### Replay the players

Use a native compiler and the two exact notebooks in the [registration](registration.json). Set `PRACTICE` to the notebook file built in [#385](../number-instructions/README.md#reproduce). Each command restores that player's source in its own temporary directory. The replays check the action name and every argument against the saved reply. Compare decisions and request hashes. Native builds can have different binary hashes.

```sh
RANKED="$RUNS/bar-redraw-20261227/trial/sdcp-contest.ipynb"
python -I -B replay.py "$out" .. "$KIT" "$RANKED" "$out/ranked-replay.json" --registration "$pin"
python -I -B replay.py "$out" .. "$KIT" "$PRACTICE" "$out/practice-replay.json" --registration "$pin"
```

For a new browser run, point `SOURCE` at the installed organizer practice recorder and use a fresh directory. I ran Chrome 148.0.7778.96 with Playwright 1.60.0. The control and registration hashes include the new recording times.

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
fresh=$(mktemp -d)
python -I -B circuit.py prove "$fresh" .. "$KIT" "$SOURCE" "$RANKED" "$PRACTICE"
python -I -B grade.py "$fresh" .. "$KIT" "$fresh/controls.json" --controls
python -I -B circuit.py freeze "$fresh" .. "$KIT" "$SOURCE" "$RANKED" "$PRACTICE"
freshpin=$(python -c 'from hashlib import sha256; import sys; print(sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$fresh/registration.json")
python -I -B circuit.py play "$fresh" .. "$KIT" "$SOURCE" "$RANKED" "$PRACTICE"
python -I -B grade.py "$fresh" .. "$KIT" "$fresh/results.json" --registration "$freshpin"
```
