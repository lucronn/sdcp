# When the controls come in a table

In an earlier test, the released player read movement instructions written as sentences. I gave it the same warehouse puzzle with the keys in a table.

It stood there for 45 seconds. Apparently I’d invented a pause button.

I added a reader that checks the four directions and passes the keys to the existing planner. I also made the player use motion across three recent images when a game asks for a click on a moving target of a particular color. I tested both changes together.

| Paired test | Scored player | Challenger |
| --- | ---: | ---: |
| Correct first moves with table instructions | 0/96 | 96/96 |
| Correct first moves with the earlier wording | 216/216 | 216/216 |
| Correctly withheld moves on incomplete or ambiguous examples | 22/22 | 22/22 |
| Warehouse, 45 seconds available | No moves | Solved in 7.0 s |
| Confirmed slides in 30 seconds | 0 | 46 |
| Moving targets hit on fresh synthetic scenes | 0/144 | 144/144 |

## How I counted

**First moves.** I reused two opening pictures, permuted four keys 24 ways and put the action column first or last. Each move had to agree with the plain-language version for that board. The 96 cases cover two pictures. [First moves and build identities](results.json)

**Live games.** I ran both notebooks through the offline organizer on the same two public practice fixtures with the same date, seed, game files and instructions. I used the original warehouse and slide referees. On the warehouse run, all 34 keys had a matching visible change. On the slide run, 46 of 56 inputs had verified outcomes worth 416 merge points. Nine intervals showed a different transition and the last input had too little footage to judge. Both notebooks returned all 373 decisions with zero timeouts. Each had 371 following receipts. [Paired game results](movement.json)

**Moving targets.** I froze the notebook before drawing 24 fresh seeds across three viewport sizes and eight colors. Each target moved in a straight line among other colors. Every decision used the same JPEG sequence for both players. The scorer checked where a click would land four frames later, after 200 ms of game time. Clicking the exact center shown in the latest picture would hit 48 of 144. The new player hit 144 and withheld every click on the ten exclusion cases. Its 95th percentile decision took 6.48 ms across 288 decisions, including the cleared views. This test uses unobstructed, constant-speed targets and a fixed delay. [Centers, clicks and timings](targets.json)

**Compatibility.** The final notebook matched all 596 actions and decision images across the four 30-second sample runs. The organizer reported zero input timeouts. I matched the control to Kaggle’s returned copy. I also ran 1,112 installed tests. The first test environment was missing the organizer package and produced 32 import errors. I added the pinned kit to the test path and all 1,112 passed. The offline Kaggle serializer preserved 33 cells in 979,199 bytes. [Four-game comparison](stock.json) · [Package checks](results.json)

**Kaggle save.** Private CPU version 1 completed with internet disabled. I checked all 33 returned cells, 31 Python modules and seven compiled helpers against the candidate. The output contains the organizer’s ordinary placeholder row for a notebook save. [Hosted receipt](hosted.json)

## What counts toward rank

At 18:03 UTC on December 28, 2026, my only scored entry was at **0.164**, rank **2,550 of 3,861**. The leader was at 0.588. Four downloadable games contribute at most 0.250 to the public average. Even with full marks on those four, matching that lead takes an average of 0.451 across the other twelve. Kaggle scores a separate set of sixteen games for the final standings. The challenger’s leaderboard score is unknown. [Scored entry](../falling-blocks/bar-redraw/leaderboard.json) · [Kaggle evaluation](https://www.kaggle.com/competitions/generalist-gaming-agent/overview/evaluation) · [Issue 356](https://github.com/lucronn/sdcp/issues/356)

## Reproduce the trials

Use the [released practice source](https://github.com/lucronn/sdcp/releases/download/bar-redraw/practice-source.tar.gz) with SHA-256 `20ea64967f01f65eeb0942005f3fed4a4d0fb9e7d197b459861102c0612cff4b`. Extract it into an empty source directory. The builder verifies the original notebook before applying the changes to a new copy. I built on macOS using Python 3.14.6. The original [source package receipts](../falling-blocks/bar-redraw/package.json) identify the seven native helpers.

From this directory, set `SOURCE` to the extracted source, `KIT` to the extracted organizer kit with API 1.3, and `OUT` to a fresh output directory. The target trial needs Pillow and NumPy. It runs the player in a separate process. The fixture keeps the target paths.

```sh
python3 -B build.py "$SOURCE" "$OUT/control" control
python3 -B build.py "$SOURCE" "$OUT/trial" combined
python3 -B target_trials.py "$OUT/control" "$KIT" "$OUT/control.json" --seed 79425873893519
python3 -B target_trials.py "$OUT/trial" "$KIT" "$OUT/trial.json" --seed 79425873893519
```

For the live games use Python 3.12, the dependencies declared by `practice_notebook.py`, and its Chromium runtime. Set `RUNS` to an empty working directory. Place the extracted source at `$RUNS/bar-redraw-20261227/trial/installed`, the practice kit at `$RUNS/bar-redraw-20261227/rebuilt/selected/kit` and the rebuilt control notebook at `$RUNS/verified-notebooks/current.ipynb`. The two movement games use [pinned fixture files](../worded-game-starts/direction-bindings/play.py). The fetch option retrieves them before offline play. Set `RETURNED` to the [archived Mac starter run](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). Use the [starter workflow’s practice kit](../../.github/workflows/compare-bar-release.yml) for an exact starter comparison. Browser and platform differences can change the pixels.

```sh
python -B play_moves.py "$RUNS" .. "$OUT/before" --fetch-assets
python -B play_moves.py "$RUNS" .. "$OUT/after" --fetch-assets --candidate "$OUT/trial/sdcp-contest.ipynb"
python -B play_moves.py "$RUNS" .. "$OUT/after" --compare "$OUT/before"
python -B openings.py "$OUT/trial" "$KIT" .. "$OUT/before/walk/game" "$OUT/before/numbers/game" "$OUT/openings.json"
python -B "$SOURCE/practice_notebook.py" "$OUT/trial/sdcp-contest.ipynb" "$OUT/starters" --official "$KIT" --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 --reuse-tool-catalog --hash-frames
python -B verify_stock.py .. "$RETURNED" "$OUT/starters" "$OUT/trial" "$OUT/comparison.json"
```
