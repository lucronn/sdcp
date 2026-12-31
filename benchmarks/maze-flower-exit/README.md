# The battery was the wrong turn

The stairs were 38 moves away. SDCP had 29 moves left.

On the left was a battery. On the right was a flower worth ten moves. The flower had the advantage of being on the way.

![Both players start 15 tiles from a flower. Revision 64 moves left. Revision 65 moves right and gets to floor seven with one charge.](comparison.png)

| First attempt | Revision 64 | Revision 65 |
| --- | ---: | ---: |
| First turn at 41.0 seconds | Left | Right |
| Caught a flower | 49.6 s | 45.0 s |
| Charge after the catch | 14 | 26 |
| Steps left to the stairs | 19 | 25 |
| Reached floor seven | No | 52.4 s |
| **Best score in four minutes, all attempts** | **66** | **70** |

Both players caught a flower. The old one still came up five steps short. The new one had one move to spare. It spent that move immediately and ran out of charge at 52.8 seconds. [Peak picture](records/trial/peak.jpg) · [Camera measurements](picture.json) · [Verified decisions](discovery.json)

## How it chose

I changed the fallback for a maze where even the available batteries can’t get the player to the exit. SDCP checks whether a moving flower is on a shortest route to the stairs, down a straight passage with no side turns. One catch must cover the shortfall. An odd separation gives the player a chance to meet the flower when they move toward one another. SDCP checks the board again as movement is confirmed. [Player change](opening-timing.patch) · [Test cases](test_exit.py)

The two runs matched for 204 decisions. The first different request came on frame 820, on identical pictures. The first different pictures arrived 0.4 seconds later. The new game replayed all 1,199 decisions and 1,198 receipts. Its slowest reply took 25.06 ms. [Recorded requests](records/trial/turns.jsonl.gz) · [Before](previous.json) · [After](trial.json)

## Two tiles changed the replay

I first ran the camera replays without compiling the notebook’s native image readers. Two recordings disagreed with the original player, even when I replayed them with the original code. The readers put a tile on opposite sides of the wall threshold. That changed whether the player sent a second arrow. [First disagreement](plain-prior-1.json) · [Second disagreement](plain-prior-2.json)

I fixed the replay to build the same readers as the live notebook. Both recordings matched on the old player, and the new player matched **all 6,596 decisions** across the four control games, including the 238-point run. The Python-only differences remain reproducible with both players. [Replay code](policy.py) · [Earlier player](native-prior-1.json) · [New player](probe-pair1-trial.json) · [Ten-minute recording](probe-trial.json)

The new release passed 37 navigation cases and 24 direct checks. It kept the results of 69 reserve tests and 56 wall tests. All 27 release commands passed. [Case results](trial-exit.json) · [Build checks](checks/qualification.json) · [Pre-game criteria](freeze.json)

## Four new boards

I ran revision 65 against revision 50, the submitted player, on four new dates. They saw the same pictures and made the same 4,796 decisions each. I needed at least one win and zero losses to switch. **Revision 50 stays selected.** [Comparison](selection.json) · [Scoring code](transfer.py)

| Board date | Revision 50 | Revision 65 |
| --- | ---: | ---: |
| 2033-04-17 | [234](pair0-parent.json) | [234](pair0-trial.json) |
| 2033-07-15 | [187](pair1-parent.json) | [187](pair1-trial.json) |
| 2033-10-12 | [1584](pair2-parent.json) | [1584](pair2-trial.json) |
| 2033-01-09 | [735](pair3-parent.json) | [735](pair3-trial.json) |

All eight games ran for four minutes with zero missing decisions, errors, refusals or dropped actions in the completed attempts. The slowest reply took 98.737 ms within the 200 ms decision window. The four official sample openings also matched on all 596 pictures and actions. The local estimate stayed at 0.1625 with low confidence. The maze points above are practice scores. [Sample controls](sample.json) · [Estimate](estimate.json)

## What interrupted the test

The Mac ran out of space during the first game on each of the four dates. The organizer automatically retried each one once. The interrupted games stopped after 1,090, 1,088, 879 and 877 decisions. I excluded their scores. [One organizer receipt](records/pair0-parent/gga_run_details.json) · [One interrupted log](records/pair0-parent/interrupted.jsonl.gz)

The recorder had put both attempts into one camera file. Its original check rejected the extra pictures. I checked every JPEG against the two logs and verified that the first attempt’s pictures and requests were an exact prefix of the retry on each date. All four retries replayed from the beginning, with 1,199 decisions and 1,198 receipts each. Rebuilding the combined streams from the retries and the saved prefixes reproduced all four original SHA-256 hashes. [Recovery code](recover.py) · [Rebuild code](rebuild.py) · [One camera receipt](records/pair0-parent/interrupted.json)

On January 9 the game was still drawing the first room when SDCP pressed Left. The original opening check returned `null`. I kept that receipt and used the existing first-floor check. Frames 64, 68 and 72 have the same walls and printed date. The pictures show a single step left and a charge drop from 50 to 49. [Original receipt](records/pair3-trial/practice.json) · [Layout verification](settled.py) · [Earlier first-floor test](../maze-bank-stairs/qualification/collect.py)

## Check the published result

From the public checkout, run these commands with Python 3.12. They check the registered files, camera digests, action receipts, visible gains and scores. The prior log is in [revision 64](../maze-wall-waits/records/pair3-trial/turns.jsonl.gz). [Rules registered before the run](https://github.com/lucronn/sdcp/issues/400#issuecomment-8238330426)

```bash
set -euo pipefail
cd benchmarks/maze-flower-exit
python3 -I -B register.py .. . | cmp - freeze.json
python3 -I -B compare.py .. . | cmp - discovery.json
python3 -I -B transfer.py .. . | cmp - selection.json
python3 -I -B ../public-calibration/score.py estimate sample.json | cmp - estimate.json
```

The public files include the compressed logs, peak pictures, timing records and hashes. I kept the complete camera archives locally. To replay the player on the original JPEGs you need those files or a new recording.

## Repeat the game

Use Bash with the [revision 50 environment](../round-entry/monochrome/README.md#reproduce-the-comparison). Keep the pinned Python, competition kit, support files, installed practice helpers, and revision 50 notebook and release. Build revision 64 using the [prior instructions](../maze-wall-waits/README.md#repeat-the-game) and set `R64` to its release directory. Run the commands below from that shell with a fresh output directory. A new recording will have its own timings and file hashes.

```bash
set -euo pipefail
cd "$BENCH/maze-flower-exit"
RUN="$OUT/maze-flower-exit"
R65="$RUN/build/release"
BOOK65="$R65/sdcp-contest.ipynb"
PIN65=f2140cb977ccbdf1c912e63a36854cebfb65bc40201212d0a58a30e7e5fff551
PIN64=f7baaee94344418621f76defae159876c75f03234fb5fad3b981a8e9e7b7a2a2
mkdir -p "$RUN"
"$PY" -I -B ../round-entry/opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$RUN/build" "$RUN/checks"
cmp build.json "$R65/build.json"
cmp imports.json "$R65/imports.json"
cmp "$BOOK65" "$RUN/build/copy/sdcp-contest.ipynb"
cmp "$BOOK65" "$RUN/checks/normal.ipynb"
"$PY" -I -B ../maze-retry-charge/test_reserve.py "$BENCH" "$KIT" "$R65" "$PIN65" | cmp - trial-reserve.json
"$PY" -I -B ../maze-wall-waits/test_wait.py "$BENCH" "$KIT" "$R65" "$PIN65" | cmp - trial-wait.json
"$PY" -I -B test_exit.py "$BENCH" "$KIT" "$R64" "$PIN64" | cmp - prior-exit.json
"$PY" -I -B test_exit.py "$BENCH" "$KIT" "$R65" "$PIN65" | cmp - trial-exit.json

launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
maze() {
    local name=$1 release=$2 pin=$3 day=$4 seconds=$5 salt=$6
    "${launch[@]}" "$PY" -I -B ../maze-retry-charge/record.py "$BENCH" "$KIT" "$SOURCE" \
        "$release/sdcp-contest.ipynb" "$RUN/$name" "$pin" --day "$day" --seconds "$seconds" --salt "$salt"
    local reader=../maze-return-stairs/replay.py
    if "$PY" -I -B -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))["opening_layout"] is not None)' "$RUN/$name/practice.json"
    then
        reader=settled.py
    fi
    "$PY" -I -B "$reader" "$BENCH" "$KIT" "$release" \
        "$RUN/$name" "$pin" --seconds "$seconds" --source "$SOURCE" > "$RUN/$name.json"
}
maze previous "$R64" "$PIN64" 2032-04-08 240 maze-wall-waits-8237553413
"$PY" -I -B policy.py "$BENCH" "$KIT" "$R65" "$RUN/previous" "$RUN/previous.json" "$PIN65"
maze trial "$R65" "$PIN65" 2032-04-08 240 maze-wall-waits-8237553413
"$PY" -I -B picture.py "$BENCH" "$RUN/previous" "$RUN/trial" "$RUN/comparison.png" \
    --pin "$PIN65" > "$RUN/picture.json"
```

The replay compiles the notebook’s image readers in a temporary directory. Use `--plain` with `policy.py` for the Python-only control. The [earlier test](../maze-wall-waits/README.md#repeat-the-game) includes the four other dates and their durations. Use each revision 64 recording and its own replay report as the inputs to `policy.py`.

The four paired dates come from the registration comment. The sample control archive is the same `RETURNED` input as the revision 50 rebuild.

```bash
dates=(2033-04-17 2033-07-15 2033-10-12 2033-01-09)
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
            release=$R65
            pin=$PIN65
        fi
        maze "pair$i-$role" "$release" "$pin" "${dates[i]}" 240 maze-flower-exit-8238330426
    done
done
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK65" "$RUN/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B ../unfamiliar-game-coverage/verify_stock.py "$BENCH" "$RETURNED" \
    "$RUN/sample" "$R65" "$RUN/sample.json"
"$PY" -I -B ../public-calibration/score.py estimate "$RUN/sample.json" > "$RUN/estimate.json"
```

For a normal camera, the replay command above checks the full-charge opening. If that field is null, run `settled.py` with the same arguments as `../maze-return-stairs/replay.py`. It requires the first step and matching dated wall pictures on both sides of the charge change. On a two-attempt camera, keep the complete `.zst.part` beside the original folder. These commands require a crash and a successful automatic retry with an identical prefix.

```bash
"$PY" -I -B recover.py "$BENCH" "$RUN/pair0-parent" "$RUN/recovered"
"$PY" -I -B rebuild.py "$BENCH" "$RUN/pair0-parent/turns.jsonl" "$RUN/recovered" \
    --output "$RUN/restored.zst"
cmp "$RUN/pair0-parent.zst.part" "$RUN/restored.zst"
```
