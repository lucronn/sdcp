# I saved seven moves and hit a wall

I gave SDCP a shorter route to the stairs in Blarglike. It arrived **2.8 seconds earlier** and scored exactly the same **221**. The difference between getting to the next floor and running out of charge was one move.

![The two choices on the same board with arrival times, remaining charge and the two final peak counters](comparison.png)

Both players saw the same first 2,413 pictures and gave the same first 2,412 answers. At 482.6 seconds, revision 50 went left for a battery. Revision 63 went up. Each started with 16 charge. Every arrow press cost one and each battery paid back six. [Picture measurements](picture.json) · [Route accounting](discovery.json)

| On the way to floor 13 | Revision 50 | Revision 63 |
| --- | ---: | ---: |
| Arrow presses | 27 | 20 |
| Charge from batteries | 12 | 6 |
| Time of arrival | 493.4 s | 490.6 s |
| Charge on arrival | 1 | 2 |
| Nutrients | 17 | 17 |
| Best score | 221 | 221 |

At frame 9,756 the new player pressed Right into the wall beside it. At frame 9,764 it was still on the same square. The battery counter had gone from nine to eight. The key press worked. So did the wall. [Decision log](records/trial/turns.jsonl.gz) · [Floor 13 picture](records/trial/peak.jpg)

## Why I kept revision 50

The stairs on floor 13 were three moves away. I had set the targets at three charge on arrival, at least 17 nutrients and a peak of **238**. Only the nutrient count passed. The four extra boards and four sample games were conditional on clearing all three targets. I stopped at the first comparison. [Registered rules](freeze.json) · [Result](discovery.json)

I replayed both ten-minute games from the recorded JPEGs. Each player reproduced 2,999 requests, with 2,998 confirmed follow-ups, zero missed decisions and zero input errors. The visible score of 221 comes from 17 nutrients times 13 floors. The local practice reference converts that to **0.2442** for this one game. Kaggle scores the public leaderboard across 16 games. [Revision 50](parent.json) · [Revision 63](trial.json) · [Practice references](../practice-score-references/organizer.json)

## What the player checked

The player had run out of charge here before. On a retry it remembered that a single unit was enough to reach the next floor. The extra battery was four squares to the left. Going there and back would take eight steps and earn six charge.

Revision 63 checks whether an empty step will leave just one unit at the exit when another route could leave at least three. It checks again after each confirmed turn. In the next room it can spend the last one to three units reaching visible stairs if every pickup is out of reach. The practice date, seed and measurements stay with the test runner. [Player change](opening-timing.patch) · [Controlled cases](test_reserve.py)

Both builds passed 69 checks each. Six answers changed as planned, including the second step of the detour and the three distances to the stairs. The tests also cover a missing receipt, late delivery, nearby pickups and incomplete pictures. I rebuilt the notebook three times and all three files matched. All 27 release checks passed. [Earlier replies](parent-unit.json) · [New replies](trial-unit.json) · [Build checks](checks/qualification.json)

## Recording without missing a move

An earlier test missed four decisions on its first run and 34 on its repeat. I moved compression to a single background worker. It keeps at most four pictures in flight and waits for the oldest if the queue fills. I tested it with the same 115 JPEGs, pausing 10 ms between writes. The longest call on the decision thread fell from **73.5 ms to 15.9 ms**. Both files contained exactly the same 11,274,196 bytes. This test measures recording time. The game allows a new decision every 200 ms. [Earlier runs](../maze-return-stairs/README.md) · [Recorder](record.py) · [Capture test](capture.json)

## Check the published result

From the public checkout, run these commands with Python 3.12. They check the registered files and both players’ decisions, pictures by digest, action receipts, arrival counters and scores. The revision 50 log lives with the previous maze test. [Earlier record](../maze-return-stairs/records/parent/turns.jsonl.gz) · [Rules registered before the run](https://github.com/lucronn/sdcp/issues/400#issuecomment-8237058669)

```bash
set -euo pipefail
cd benchmarks/maze-retry-charge
python3 -I -B compare.py .. . | cmp - discovery.json
```

The public files include the compressed logs, peak pictures, timing records and hashes. I kept the complete camera archives locally. To replay the player on the original JPEGs you need those files or a new recording.

## Repeat the game

Use Bash with the [revision 50 environment](../round-entry/monochrome/README.md#reproduce-the-comparison). Keep the pinned Python, competition kit, support files, installed practice helpers, and revision 50 notebook and release. Run the commands below from that shell with a fresh output directory. A new recording will have its own timings and file hashes.

```bash
set -euo pipefail
cd "$BENCH/maze-retry-charge"
RUN="$OUT/maze-retry-charge"
R63="$RUN/build/release"
BOOK63="$R63/sdcp-contest.ipynb"
PIN63=85385290b44daa264f3bbf5c042b526a604c251b8ad91b711e3c7b39648789d9
mkdir -p "$RUN"
"$PY" -I -B ../round-entry/opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$RUN/build" "$RUN/checks"
cmp build.json "$R63/build.json"
cmp imports.json "$R63/imports.json"
cmp "$BOOK63" "$RUN/build/copy/sdcp-contest.ipynb"
cmp "$BOOK63" "$RUN/checks/normal.ipynb"
"$PY" -I -B test_reserve.py "$BENCH" "$KIT" "$R50" "$PIN50" | cmp - parent-unit.json
"$PY" -I -B test_reserve.py "$BENCH" "$KIT" "$R63" "$PIN63" | cmp - trial-unit.json

launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
maze() {
    local name=$1 release=$2 pin=$3 day=$4 seconds=$5 salt=$6
    "${launch[@]}" "$PY" -I -B record.py "$BENCH" "$KIT" "$SOURCE" \
        "$release/sdcp-contest.ipynb" "$RUN/$name" "$pin" --day "$day" --seconds "$seconds" --salt "$salt"
    "$PY" -I -B ../maze-return-stairs/replay.py "$BENCH" "$KIT" "$release" \
        "$RUN/$name" "$pin" --seconds "$seconds" --source "$SOURCE" > "$RUN/$name.json"
}
maze parent "$R50" "$PIN50" 2026-12-23 600 selected-entry-dec23
maze trial "$R63" "$PIN63" 2026-12-23 600 selected-entry-dec23
"$PY" -I -B capture_check.py "$BENCH" "$RUN/parent" > "$RUN/capture.json"
"$PY" -I -B picture.py "$BENCH" "$RUN/parent" "$RUN/trial" "$RUN/comparison.png" \
    --pin "$PIN63" > "$RUN/picture.json"
```
