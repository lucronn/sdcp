# One battery before the stairs

At 105.2 seconds both players had seven charge left and 384 points. The previous player went up. It ran out of charge 2.8 seconds later, then reached 416 on a retry. The new player went down, collected a battery, waited for confirmation and took the stairs. Its charge went from seven to twelve to eleven. It reached **450** on the first attempt and **375** on the second.

![Full four-minute comparison showing the two attempts and the turn that led to the pickup](comparison.png)

The first 525 actions and 527 decision pictures matched. The stair step only got the player to 408. It still needed another flower and an ascent to beat that retry.

## Where else did it help?

I fixed the player and the scoring rule before drawing four new layout dates. For selection I required at least one win on those four and no losses across all seven follow-ups. [Criteria](https://github.com/lucronn/sdcp/issues/363) · [Frozen build](freeze.json) · [Draw](draw.json) · [All paired measurements](layouts.json)

| Practice layout | Purpose | Previous peak | Trial peak |
| --- | --- | ---: | ---: |
| 2035-12-12 | Original failure | 416 | 450 |
| 2035-12-11 | Neighbor | 1288 | 1288 |
| 2035-12-13 | Neighbor | 1568 | 1568 |
| 2035-12-14 | Neighbor | 900 | 900 |
| 2094-11-14 | New | 726 | 726 |
| 2094-08-12 | New | 510 | 510 |
| 2096-04-18 | New | 1938 | 1938 |
| 2091-01-06 | New | 1872 | 1872 |

All seven follow-ups tied. The players made the same 8,393 decisions on the same 8,393 decision pictures. I kept the earlier player. The original gain was real and the board that needed it proved unusual.

## A date that took three pictures to draw

On April 18, the first four counters were visible at frame 60 while the date was still appearing. The frozen audit rejected that picture. I kept the rejection and checked the same recordings with a [supplemental reader](opening.patch). It requires the last five digits to agree, a skip at the incomplete opening, two complete dates on the next two scheduled pictures and all four counters to match across the three. It verifies each picture against the recorded hash. The peak was fully visible in both runs. [Pictures](opening-check.png) · [Original failure and checks](opening-check.json)

The supplemental reader also reproduced the original game and the five preceding comparisons. The player, dates and win condition were already fixed. The table includes the recovered tie.

## Why that turn

I looked for a two-step route through a visible battery to the stairs when charge was low. It came up **once in 4,796 decisions** on four earlier layouts. Those same recordings showed 75 pickups worth five charge each and 105 ascents costing one each. The player only sees the current maze, its status display and feedback from the last action. The test date and positions live in the referee. [Search results](opportunities.json) · [Earlier four games](../maze-reserves/common-step/README.md)

One early draft could pass up a flower within reach. The next could forget the move while the key was still down. I added checks for both before playing this pair. The player can wait one decision for the key to come up. It needs a matching receipt, position, floor, food, score, charge increase and a clear route before it takes the planned stair step. [Player change](exit.patch) · [Tests](test_exit.py)

## Measurement

Both players ran for 240 seconds on the public Blarglike layout dated December 12, 2035. Each game rendered 4,800 frames at 20 Hz and returned 1,199 decisions with 1,198 clean receipts. The final reply has no subsequent observation. The local metric is the highest visible floor multiplied by food across all attempts. The organizer returned an empty raw score for this game and wrote zero in the gateway row. Kaggle scores ranked entries separately.

The referee compares the picture hashes through the first different action. It checks the landing and ascent against the recorded tile maps, status readings and input receipts. It also reads the digits again from saved images at each opening, peak and depletion. Missing displays stay blank in the [full series](scores.csv). [Paired evidence](diagnostic.json) · [Player and kit digests](environment.json) · [Build](build.json) · [Selection](selection.json)

## Reproduce

Use the [previous build](../merge-alignment/README.md) as `PARENT`, the installed bar-redraw source as `SOURCE`, the organizer's public API 1.3 kit as `KIT` and an empty directory as `OUT`. Use Python 3.12.11 with the versions in the environment file. Run from this directory. For the archive survey, put the [four trial archives](https://github.com/lucronn/sdcp/releases/tag/maze-common-step) in `ASSETS`.

```sh
python -B opportunities.py "$ASSETS" .. "$OUT/opportunities.json"
python -B build_exit.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
for side in parent trial
do
  case "$side" in
    parent) book="$PARENT/sdcp-contest.ipynb" ;;
    trial) book="$OUT/trial/sdcp-contest.ipynb" ;;
  esac
  GGA_PER_GAME_CAP_S=900 python -B "$SOURCE/practice_notebook.py" "$book" "$OUT/dec12/$side" --official "$KIT" --game blarglike --minutes 4 --practice-date 2035-12-12 --reuse-tool-catalog --hash-frames --maze-motion --link-opening-frames
done
python3 -B plot.py "$OUT/dec12/parent" "$OUT/dec12/trial" "$OUT/comparison.png"
python -B audit.py compare "$OUT/dec12/parent" "$OUT/dec12/trial" "$PARENT/sdcp-contest.ipynb" "$OUT/trial/sdcp-contest.ipynb" "$OUT/diagnostic.json" --diagnostic
```

Use Matplotlib and Pillow for the chart. The audit returns 0 for a win, 1 for a measured miss and 2 for invalid evidence. Both runs need the same renderer to compare picture hashes.

For the other layouts, repeat the paired run with the date in the table, use separate output folders and omit `--diagnostic`. For the partially drawn first date, put copies of `audit.py` and `opportunities.py` in a separate folder. Apply `opening.patch` there with `git apply --no-index` and run that copy on the original pair. The frozen reader and the supplemental reader have separate digests in the published measurements.
