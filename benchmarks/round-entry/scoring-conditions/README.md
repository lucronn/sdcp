# The game starts with Space

Revision 50 sat on the title screen for a minute in four of six practice games. It had 299 opportunities per game to press Space. Revision 60 started all six and earned points in five. [Watch two openings at half speed](../../../media/practice-demos/scoring-conditions/first-move.mp4) · [Video measurements](film.json)

I kept **revision 50**. Changing the wording of one goal changed how long revision 60 held the key. I had required the same decisions on the same pictures. [Selection](outcome.json) · [Decision rules](decision.py)

## One minute on each board

Each pair saw the same goal, controls and starting board. Both players came from installed notebooks. The table counts requests to press Space over the full minute and shows confirmed points at each checkpoint. A game can take many presses and still earn zero.

| Game | R50 presses | R60 presses | R50 at 30 s | R60 at 30 s | R50 at 60 s | R60 at 60 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JUMPON | 84 | 84 | 54 | 54 | 54 | 54 |
| ZARTAN | 0 | 80 | 0 | 96 | 0 | 96 |
| FORFOUR | 0 | 135 | 0 | 1 | 0 | 1 |
| DESCENTS | 47 | 47 | 0 | 0 | 0 | 0 |
| TEETER | 0 | 60 | 0 | 6 | 0 | 9 |
| FROOOOG | 0 | 76 | 0 | 5 | 0 | 5 |

The score reader requires the same number in two consecutive pictures. It discarded a single reading of 2,821 on ZARTAN. It couldn’t read the current score in 620 of 1,196 pictures on each DESCENTS run, so zero is the highest confirmed value there. [Scoring code](../one-key/counter.py) · [ZARTAN](episodes/zartan/candidate.json) · [DESCENTS](episodes/descents/candidate.json) · [All 12 recordings](summary.json)

## Where the timing changed

I replayed the same candidate pictures and receipts with each original objective. Five games matched all 299 decisions. DESCENTS matched 253. The first difference came at frame 12, six tenths of a second into play. The controls said to hold Space to thrust up.

| Objective opening | 0.2 s | 0.4 s | 0.6 s |
| --- | --- | --- | --- |
| Get the highest score you can. | 100 ms | Skip | 100 ms |
| How high a score can you reach in a minute? | 100 ms | Skip | 1,300 ms |

The second phrasing left the controller’s score tracking off. A later reply can replace a hold, so these durations describe the requests. After the first mismatch, the replay still feeds in the recorded pictures. It measures consistency and cannot tell us what a different flight would have scored. [Replayed decisions](canonical.json) · [Replay code](canonical.py) · [New goals](challenges.json) · [Original goals](../one-key/registration.json)

## The opening test

Revision 50 used the same checks for timing words in an instruction and in a scoring rule. In “Score as many points as possible before time runs out,” it treated “before” as a reason to wait. In one layout it also read “runs” next to a jump control as a description of a runner.

Revision 60 first checks that a single button has its own start instruction and play gesture. It keeps commands, competing bindings and launch restrictions separate from scoring conditions. The controls still determine whether a retry is allowed. An earlier attempt also changed jump timing for an untimed goal. I narrowed that change to timed objectives and rebuilt the player. [Patch](opening-timing.patch) · [Development results for 50](dev-parent.json) · [Development results for 60](dev-candidate.json)

I recorded the notebook, both test file hashes, the pairing rule and the selection thresholds before opening the independent descriptions. The six play objectives were assigned in file order. Each game's seed is the unsigned CRC32 of `scoring-conditions-8235885925:{game}` with the lowercase name. The first player alternates between games. [Public registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8235885925) · [Frozen hashes](freeze.json) · [Assignments](registration.json)

I changed only the description on one real opening observation. Each description had to pass six times, across tap, hold and hold/release with either a first attempt or an explicit retry. A successful start meant the right controller and a 100 ms Space press. A conflicting instruction required a skip with no active controller. All 24 incomplete observations stayed idle. [Camera test](briefs.py) · [Independent descriptions](objectives.json)

| Across all six layouts | 50 | 60 |
| --- | ---: | ---: |
| Valid starts | 6/24 | 22/24 |
| Restrictions respected | 23/24 | 24/24 |
| Unauthorized retry policies, counted per layout | 3 | 0 |

All six earlier successes carried over. Revision 60 missed three layouts for the description about barriers turning dangerous and all six for the one about blue tokens being worth twice as much. [Revision 50](held-parent.json) · [Revision 60](held-candidate.json)

## Verification

The release passed 1,112 installed checks, 230 regressions, 13 restart tests, 77 road checks and the 144-case instruction comparison. All 9,568 previous decisions matched across 32 recorded games and 31 resets. [Release](build.json) · [Qualification](checks/qualification.json) · [Reset results](retained.json)

All 12 recordings passed on the first attempt. Regrading reproduced 3,588 decisions from 14,352 pictures and verified 3,576 receipts. The last decision in each game has no next observation. [Comparison code](study.py) · [Paired results](summary.json)

The four Kaggle samples ran for 30 seconds each. The player returned 596 decisions, with 592 receipts and zero timeouts. The same four opening measurements left the estimated public score at **0.1625**, with low confidence. The estimate uses two scored submissions. These six practice games add no leaderboard observations. [Sample checks](sample.json) · [Estimate](estimate.json) · [Calibration](../../public-calibration/README.md) · [December 30 entry](../visible-turns/submission-r50.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the installed Python, the competition kit, the licensed practice cache, the extracted source and revision 50. Use the patch in this folder to rebuild revision 60.

```bash
set -euo pipefail
cd "$BENCH/round-entry/scoring-conditions"
OUTPUT="$OUT/scoring-conditions"
R60="$OUTPUT/build/release"
BOOK60="$R60/sdcp-contest.ipynb"
PIN60=294a5ca497ea21a047f0783c5a15c8c035d516dd7aafeca93dcb0828b57dab29
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R60/build.json"
cmp imports.json "$R60/imports.json"
cmp "$BOOK60" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK60" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R60" "$PIN60")
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
cmp retained.json "$OUTPUT/retained.json"
for role in parent candidate
do
    args=("${parent[@]}")
    if [[ "$role" == candidate ]]
    then
        args=("${player[@]}")
    fi
    "$PY" -I -B briefs.py "${args[@]}" > "$OUTPUT/dev-$role.json"
    cmp "dev-$role.json" "$OUTPUT/dev-$role.json"
    "$PY" -I -B briefs.py "${args[@]}" --evidence . > "$OUTPUT/held-$role.json"
    cmp "held-$role.json" "$OUTPUT/held-$role.json"
done
```

Regrade all 12 recordings, restore the original objective on the six candidate cameras, then reproduce the selection and the estimate. The movie uses FFmpeg, Pillow and the published fonts.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK60" "$PIN60" 8235885925)
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment 8235885925 > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/first-move.mp4" > "$OUTPUT/film.json"
```

For a fresh capture, copy [freeze.json](freeze.json) and [challenges.json](challenges.json) into a new folder. Use it in place of the dot after the pair arguments. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each arm in the registered order. Finish with `summary` and `check`. Timing and capture hashes depend on the host.

To measure the four samples again, use the same kit and the returned reference run from the rebuild instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK60" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R60" "$OUTPUT/sample.json"
```
