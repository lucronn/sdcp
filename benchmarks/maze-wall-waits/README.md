# One move bought another floor

The maze player used to press Right into a wall to let a flower move closer. The wall cost one unit of charge. The next stairs were three steps away and it had two left.

I changed the player to take the exit route when waiting for a distant flower would leave it one move short. This time it pressed Down, reached floor 13 with three units, and spent all three on Up, Right, Right. It reached **floor 14 with zero charge**. The score went from **221 to 238**. [Peak picture](records/trial/peak.jpg) · [Picture measurements](picture.json)

![The player faces a wall, then revision 63 stays put while revision 64 moves down. Both spend one charge. The new player reaches floor 14.](comparison.png)

## When waiting pays

Earlier in this same game the player pressed Up into a wall. The flower was two steps away. After the wait it was next door. The player caught it, and the battery went from 16 to 15 to 25. I kept that wait. [Recorded turns 312, 320 and 328](records/trial/turns.jsonl.gz) · [Controlled checks](test_wait.py)

The later flower was four steps away. On a confirmed retry, the player could see a way to reach the stairs with three charge left. Waiting would leave two. Its old rule allowed the wait because it remembered that one would get it out of the current room. The new rule checks the visible wall, the distance to the flower, nearby batteries and the previous input receipt before redirecting the move. [Player patch](opening-timing.patch)

## The ten-minute game

All three players saw the same board. Revision 64 first differed from the selected revision 50 when it took the shorter battery route. It agreed with revision 63 for another 26 decisions, then turned at the wall. All three games replayed all 2,999 requests with 2,998 confirmed follow-ups apiece and zero missed turns. [First shortcut](fork-parent.json) · [First different wait](fork-previous.json) · [Measured routes](discovery.json)

| Release | Floor 13 arrival | Charge left | Highest visible score |
| --- | ---: | ---: | ---: |
| [50](parent.json) | 493.4 s | 1 | 221 |
| [63](previous.json) | 490.6 s | 2 | 221 |
| [64](trial.json) | 490.2 s | 3 | 238 |

The score is 17 nutrients times 14 floors. The practice reference for this game rose from **0.2442 to 0.2630**. I used this board while developing the change, so the next test was on four fresh dates. [Practice references](../practice-score-references/organizer.json) · [Rules](freeze.json)

## Four fresh boards

I played each layout twice for four minutes, alternating which player went first. The dates set the practice layouts. Every pair produced the same 1,199 decisions and the same 1,199 pictures. All 9,592 replies across eight games replayed exactly. The players received 9,584 confirmations with zero missed turns or input errors. [Selection](selection.json)

| Layout date | Revision 50 | Revision 64 |
| --- | ---: | ---: |
| July 16, 2032 | [1,073](pair0-parent.json) | [1,073](pair0-trial.json) |
| October 13, 2032 | [1,560](pair1-parent.json) | [1,560](pair1-trial.json) |
| January 10, 2032 | [1,968](pair2-parent.json) | [1,968](pair2-trial.json) |
| April 8, 2032 | [66](pair3-parent.json) | [66](pair3-trial.json) |

**I kept revision 50.** The test required a win and zero losses. The four-minute comparisons ended well before the point where the ten-minute runs split. They tell me how often the change helped during those first four minutes.

On the lowest-scoring board, the player ran out of charge three times on floor six. Each time the stairs started 45 moves away. On the third attempt it caught a flower and had 17 charge left. The shortest path still took 20 steps. Without another pickup it was three moves short. [After the catch](shortfall.json) · [Distance check](shortfall.py) · [Recorded attempts](records/pair3-trial/practice.json)

## Kaggle samples and release checks

Across the four 30-second Kaggle samples, all 596 controls and pictures matched the recorded comparison. All 592 follow-up receipts passed. The slowest reply took 25.239 ms. The calibrated public estimate was **0.1625**, with low confidence. It uses two public results and the 30-second openings. The changed decision here happened 487.8 seconds into the game. [Sample results](sample.json) · [Estimate](estimate.json) · [Calibration method](../public-calibration/README.md)

Revisions 63 and 64 each passed 69 retained checks and 56 controls for walls, pickups, incomplete views, delivery and navigation. Only three controlled decisions changed. Two patched builds and a normal rebuild produced the same notebook. All 27 release commands passed. [Earlier tests](prior-wait.json) · [New tests](trial-wait.json) · [Retained cases](trial-reserve.json) · [Release checks](checks/qualification.json)

## Check the published result

From the public checkout, run these commands with Python 3.12. They check the registered files and all three players’ decisions, pictures by digest, action receipts, arrival counters and scores. The earlier tests contain the logs for [revision 50](../maze-return-stairs/records/parent/turns.jsonl.gz) and [revision 63](../maze-retry-charge/records/trial/turns.jsonl.gz). [Rules registered before the run](https://github.com/lucronn/sdcp/issues/400#issuecomment-8237553413)

```bash
set -euo pipefail
cd benchmarks/maze-wall-waits
python3 -I -B register.py .. . | cmp - freeze.json
python3 -I -B compare.py .. . | cmp - discovery.json
python3 -I -B transfer.py .. . | cmp - selection.json
python3 -I -B shortfall.py . | cmp - shortfall.json
python3 -I -B ../public-calibration/score.py estimate sample.json | cmp - estimate.json
```

The public files include the compressed logs, peak pictures, timing records and hashes. I kept the complete camera archives locally. To replay the player on the original JPEGs you need those files or a new recording.

## Repeat the game

Use Bash with the [revision 50 environment](../round-entry/monochrome/README.md#reproduce-the-comparison). Keep the pinned Python, competition kit, support files, installed practice helpers, and revision 50 notebook and release. Build revision 63 using the [previous instructions](../maze-retry-charge/README.md#repeat-the-game) and set `R63` to its release directory. Run the commands below from that shell with a fresh output directory. A new recording will have its own timings and file hashes.

```bash
set -euo pipefail
cd "$BENCH/maze-wall-waits"
RUN="$OUT/maze-wall-waits"
R64="$RUN/build/release"
BOOK64="$R64/sdcp-contest.ipynb"
PIN64=f7baaee94344418621f76defae159876c75f03234fb5fad3b981a8e9e7b7a2a2
PIN63=85385290b44daa264f3bbf5c042b526a604c251b8ad91b711e3c7b39648789d9
mkdir -p "$RUN"
"$PY" -I -B ../round-entry/opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$RUN/build" "$RUN/checks"
cmp build.json "$R64/build.json"
cmp imports.json "$R64/imports.json"
cmp "$BOOK64" "$RUN/build/copy/sdcp-contest.ipynb"
cmp "$BOOK64" "$RUN/checks/normal.ipynb"
"$PY" -I -B ../maze-retry-charge/test_reserve.py "$BENCH" "$KIT" "$R63" "$PIN63" | cmp - prior-reserve.json
"$PY" -I -B ../maze-retry-charge/test_reserve.py "$BENCH" "$KIT" "$R64" "$PIN64" | cmp - trial-reserve.json
"$PY" -I -B test_wait.py "$BENCH" "$KIT" "$R63" "$PIN63" | cmp - prior-wait.json
"$PY" -I -B test_wait.py "$BENCH" "$KIT" "$R64" "$PIN64" | cmp - trial-wait.json

launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
maze() {
    local name=$1 release=$2 pin=$3 day=$4 seconds=$5 salt=$6
    "${launch[@]}" "$PY" -I -B ../maze-retry-charge/record.py "$BENCH" "$KIT" "$SOURCE" \
        "$release/sdcp-contest.ipynb" "$RUN/$name" "$pin" --day "$day" --seconds "$seconds" --salt "$salt"
    "$PY" -I -B ../maze-return-stairs/replay.py "$BENCH" "$KIT" "$release" \
        "$RUN/$name" "$pin" --seconds "$seconds" --source "$SOURCE" > "$RUN/$name.json"
}
maze parent "$R50" "$PIN50" 2026-12-23 600 selected-entry-dec23
maze previous "$R63" "$PIN63" 2026-12-23 600 selected-entry-dec23
for name in parent previous
do
    "$PY" -I -B fork.py "$BENCH" "$KIT" "$R64" "$RUN/$name" "$RUN/$name.json" "$PIN64" > "$RUN/fork-$name.json"
done
maze trial "$R64" "$PIN64" 2026-12-23 600 selected-entry-dec23
"$PY" -I -B picture.py "$BENCH" "$RUN/previous" "$RUN/trial" "$RUN/comparison.png" \
    --pin "$PIN64" > "$RUN/picture.json"
```

The four paired dates come from the registration comment. The sample control archive is the same `RETURNED` input as the revision 50 rebuild.

```bash
dates=(2032-07-16 2032-10-13 2032-01-10 2032-04-08)
for i in 0 1 2 3
do
    order=(parent trial)
    if ((i % 2))
    then
        order=(trial parent)
    fi
    for role in "${order[@]}"
    do
        release=$R50
        pin=$PIN50
        if [[ "$role" == trial ]]
        then
            release=$R64
            pin=$PIN64
        fi
        maze "pair$i-$role" "$release" "$pin" "${dates[i]}" 240 maze-wall-waits-8237553413
    done
done
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK64" "$RUN/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B ../unfamiliar-game-coverage/verify_stock.py "$BENCH" "$RETURNED" \
    "$RUN/sample" "$R64" "$RUN/sample.json"
"$PY" -I -B ../public-calibration/score.py estimate "$RUN/sample.json" > "$RUN/estimate.json"
```
