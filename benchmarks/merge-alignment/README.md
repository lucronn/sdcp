# Did the tile move, or did the board move?

The [earlier check](../merge-timing/README.md) caught a board shifting down 20 pixels. I hid one rank during the shift and got a different result. The player pressed Left after Down, before it could tell which tile had moved. It had checked the edges when deciding where to look. If that check failed and the new board was unreadable, the previous grid could still authorize an early move.

The [new player](alignment.patch) records the outside edges when it learns the grid. Before voting on a second direction, it checks that the current picture still fits. If an older picture supplies the crossing, that picture has to fit too. Losing the grid cancels the early decision and gives the ordinary board reader another chance.

## Results

| Same input | Previous | Revised |
| --- | ---: | ---: |
| Premature moves across 40 displaced grids | 15 | 0 |
| Correct recovery on the next readable picture | 25 | 40 |
| Genuine crossings and missing or damaged picture controls | 4/4 | 4/4 |
| Average CPU per recorded decision | 4.805 ms | 5.035 ms |

I tested four translations and six centered scales. Each appeared with and without a readable first rank, in the current view or in a preceding camera frame. Ten of the 15 failures came from the preceding frame. Both players used the same JPEGs and the same native solver. [Previous decisions](control.json) · [Revised decisions](trial.json) · [Fixture generator](displacement.py)

I sampled four places on each outer edge. Each side needs three visible transitions with at least 9 levels of contrast in one RGB channel, within two thumbnail pixels of the original transition. The reference recording supplied 288 pictures following 72 moves. The check accepted all 288, including 129 showing crossings. It rejected all 576 versions enlarged or reduced by 2%. Across the entire 596-picture recording it also rejected five later settling frames, all between decision frames. I used this recording to choose the thresholds. [Measurements and failures](edges.json)

I replayed eight recordings twice per build in A–B–B–A order. Both versions matched all 1,189 original replies per pass, including the requests around three gaps. The additional check used **4.796% more decision CPU**. [Timing](cpu.json) · [A1](run-a1.json) · [B1](run-b1.json) · [B2](run-b2.json) · [A2](run-a2.json)

In a fresh 30-second browser run the camera and controls matched the previous 788-point run. All 149 requests arrived. The recorder confirmed 72 moves. Time ran out before the picture that would confirm the last move, so I left it out of the total. [Live result](live.json) · [Event evidence](browser.json)

I added the 15 empty squares to a test picture that had shown a single tile on a flat background. Three existing motion tests needed a visible grid. Their expected moves stayed the same. A first draft also dropped the motion record entirely when it couldn't find the edges. Nine installed cases raised errors. The revision keeps the record for measuring tile motion and checks eligibility before acting. The single-tile picture is now a [negative control](test_alignment.py). [Updated fixture](../merge-motion/test_motion.py)

The revision passed 1,112 installed and 39 focused tests, plus 334 movement, 144 targeting, 232 placement and 104 [pointer opening cases](handoff.json). On the four public starter games all 596 decision pictures and controls matched. Kaggle returned 34 matching source cells and seven compiled helpers in a private CPU save. [Qualification](results.json) · [Starters](stock.json) · [Private receipt](hosted.json) · [Issue 362](https://github.com/lucronn/sdcp/issues/362)

## Reproduction

Start from the [previous notebook](../pointer-openings/README.md) in `$PARENT`. Supply the organizer kit as `$KIT`, the bar-redraw practice source as `$SOURCE`, its run tree as `$RUNS` and an empty work directory as `$OUT`. Install each notebook's extracted modules with its native libraries in `$OLD` and `$NEW`. Run from this folder. I used Python 3.14.6 and Pillow 12.3 for the displacement test and Python 3.12.11 and Pillow 13 for the SDK games and timing replays.

```sh
python3 -B build_alignment.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
tests="$SOURCE/tests:$KIT:../merge-motion:../merge-timing:../pointer-openings:../directed-drags:../unfamiliar-game-coverage"
PYTHONPATH="$OLD:$tests" python3 -B displacement.py "$OUT/control.json"
PYTHONPATH="$NEW:$tests" python3 -B displacement.py "$OUT/trial.json"
PYTHONPATH="$NEW:$tests" python3 -B -m unittest test_alignment test_timing test_motion test_opening test_drag test_targeting
python3 -B recheck.py "$PARENT" "$OUT/trial" "$KIT" .. "$OUT/handoff.json"
python -B ../merge-motion/run_board.py "$RUNS" .. "$OUT/b1" --salt visible-movement-c3e69ffc6804589b --play "$OUT/trial/sdcp-contest.ipynb"
python3 -B compare.py browser .. "$OUT/b1" "$OUT/live.json"
```

The previous build should exit 1 after saving the 15 failed cases. Full camera checks require the original local [motion recordings](../merge-motion/README.md) in `$CAMERAS`. The public reports contain their hashes and extracted measurements.

```sh
PYTHONPATH="$OLD:$tests" python3 -B edges.py "$CAMERAS/reverse-trial" "$OUT/edges.json"
for run in a1 b1 b2 a2
do
  case "$run" in
    a*) player="$PARENT" ;;
    b*) player="$OUT/trial" ;;
  esac
  python -B replay.py .. "$CAMERAS" "$player" "$KIT" "$OUT/run-$run.json"
done
python3 -B compare.py cpu .. "$OUT" "$OUT/cpu.json"
```
