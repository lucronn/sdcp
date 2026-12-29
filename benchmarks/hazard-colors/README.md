# I told it to ignore cyan

I put “Ignore cyan targets” at the end of the controls. My player forgot that part when it clicked Play. Cyan blocked the larger target five times. My player hit it five times.

When I put both colors in the goal instead, it spent 30 seconds looking at the Start button.

[Watch the 38-second comparison](../../media/practice-demos/hazard-colors/hazards.mp4) · [Test registered before play](https://github.com/lucronn/sdcp/issues/381) · [Frozen inputs](freeze.json)

## Two ways to lose the same game

| Where the game names the colors | Previous player | Revision |
| --- | --- | --- |
| Green in the goal, cyan in the controls | 9 hits and 5 penalties | 14 hits, 0 penalties |
| Both in the goal | Waited on the menu for all 149 turns | 14 hits, 0 penalties |

Both players saw the same first 12 pictures in the first game. At 0.6 seconds, the previous player aimed at the large red circle with a cyan center. The revision picked the smaller red circle and aimed 20 pixels ahead of it. Both clicks landed at 0.8 seconds. The left lamp showed a penalty for hitting cyan. The right one showed a hit.

The games share a seeded layout. Green covers the larger target five times and cyan covers it five times. Both move clear on the other four turns. Each opportunity ends after one click or 1.6 seconds. A forbidden hit uses up that chance. I counted a hit only after matching the requested position, the organizer’s receipt, the camera pictures and the lamp change. Across both pairs I checked 596 decisions, 2,384 pictures and 592 receipts. No input timed out. [Browser results](comparison.json) · [Camera archive](cameras.tar.xz) · [Game](arena.html) · [Referee](compare.py)

## What changed

The shortcut for a Play icon used to replace the controls with a generic mouse command. It now passes instructions that name colors through the full reader, which removes only the start command. The player can read separate prohibitions or a list. If the same color appears as both a target and a prohibition, it waits.

The player estimates each object’s motion from three pictures. It keeps each color’s history separate so a cyan object can’t supply an earlier position for a green one. Before clicking, it checks whether any forbidden object could cross the chosen point during the 200 ms before the game applies the input. It can then try another target. [Player changes](hazards.patch) · [Focused tests](test_hazards.py)

I also took 14 shot opportunities from an earlier game and changed only the description. Adding a second prohibition took the previous player from 14 matching clicks to zero. The revision repeated all 14 with either description. [Previous](before.json) · [Revision](after.json) · [Original pictures and turns](earlier.tar.xz) · [Probe](probe.py)

## What if an obstacle moves through the shot?

I drew 1,008 layouts from all ordered choices of three distinct colors out of eight, at three screen sizes. In half the cases a forbidden object crossed the preferred point halfway through the input delay. In the other half it arrived when the click landed. A smaller target remained clear.

| Measurement | Previous player | Revision |
| --- | ---: | ---: |
| Clear hits | 0/1,008 | 1,003/1,008 |
| Shots through either hazard | 0 | 0 |
| Correct waits with both targets blocked | 1,008 | 1,008 |
| Correct waits on other controls | 1,008 | 1,008 |

The other controls covered held keys and buttons, a pending action, missing targets, contradictory instructions and objects switching colors. Each player received 12,096 images. Regenerating them from the seed matched every recorded image hash. On the clear cases the revision returned 95% of its decisions within 10.6 ms. Its slowest decision across all cases took 29.95 ms. [Scores](results.json) · [Previous replies](parent.json) · [Revised replies](trial.json) · [Generator](trials.py) · [Rescoring](score.py)

All five skips happened at 480 × 320. JPEG compression shifted seven to nine pixels into a forbidden color range. Each patch lacked a consistent motion history, so the player waited. I checked the same locations before compression and found zero pixels in that range. [Five skips](misses.json) · [Reproduction](misses.py)

## Practice selection

All [1,112 installed tests](tests.json) and 41 focused and earlier pointer tests passed. The earlier player checks held at [167/168 single exclusions](exclusion.json), [168/168 shots with an alternative](shots.json), [120/120 best immediate tile swaps](swaps.json), [44/48 control descriptions](controls.json) and [36/48 game goals](objectives.json). The revision repeated 794 original actions and 645 actions in each of two start-command rewrites. It recognized 19 of 24 earlier start requests and waited on all 24 negative examples. All 596 starter actions and pictures matched. [Opening tests](starts.json) · [Starter games](stock-comparison.json)

The Kaggle client sent 939,060 bytes. I verified all 36 source cells, eight compiled helpers and both changed modules after a private offline CPU run. The downloaded player repeated all 298 decisions from the two revision games on 1,192 pictures with 296 receipts. I selected it for practice. The ranked score belongs to the earlier submission 60604440. [Upload](serialization.json) · [Private run](hosted.json) · [Downloaded code replay](download.json) · [Decision](selection.json) · [Submission rehearsal](rehearsal.json)

## Reproduce the comparison

I used Python 3.12.11, the GGA 1.3 practice environment, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a native compiler and FFmpeg with libx264. Start in this directory with the surrounding benchmarks checkout. Set `RUNS` to the local organizer practice tree used for [the previous notebook](../start-wording/README.md#reproduce-the-checks). Set `PARENT` to its rebuilt trial directory with the notebook, build manifest and modules.

The first command regenerates the test cases and checks each saved answer and image hash. It only needs Python and Pillow with the pinned benchmark sources.

```sh
python -I -B score.py .. parent.json trial.json | cmp results.json -
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
parent="$PARENT/sdcp-contest.ipynb"
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_hazards.py "$out/trial" "$KIT" ..
tar -xf earlier.tar.xz -C "$out"
python -I -B probe.py "$PARENT" "$KIT" .. "$out/before.json" --archive "$out/earlier"
python -I -B probe.py "$out/trial" "$KIT" .. "$out/after.json" --archive "$out/earlier"
python -I -B misses.py "$out/trial" "$KIT" .. trial.json | cmp misses.json -
```

The following measurements include fresh runtime timings. The browser archive contains the original camera images, action requests and organizer results. The comparison reads those files directly.

```sh
python -I -B trials.py "$PARENT" "$KIT" .. "$out/parent.json" --seed 7089810177980130170
python -I -B trials.py "$out/trial" "$KIT" .. "$out/trial.json" --seed 7089810177980130170
python -I -B score.py .. "$out/parent.json" "$out/trial.json"
python -I -B play.py freeze "$out" "$RUNS" .. "$parent" "$book"
cmp "$out/freeze.json" freeze.json
tar -xf cameras.tar.xz -C "$out"
python -I -B compare.py "$out" .. "$out/kits/icon" "$out/comparison.json"
cmp "$out/comparison.json" comparison.json
python -I -B replay.py "$out" .. "$out/local.json" --local
python -I -B film.py "$out" ../../site/fonts "$out/hazards.mp4"
```

For fresh browser runs, freeze in a new output directory and use `play.py play` with the same arguments before running the comparison. The native helper hashes can vary with compiler paths. I check restored modules, organizer calls, acknowledgments, pictures and actions.
