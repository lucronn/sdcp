# One tap before the piece appears in full

On board D both players saw the same three blue squares. One waited 1.40 seconds for the fourth. I pressed Down once and saw it in **0.25 seconds**. That player cleared two more rows on D and three fewer on C. [Watch both boards in 36.8 seconds](../../../media/practice-demos/early-reveal/one-tap.mp4) · [Check every clear and timing](results.json)

| Three minutes apiece | C | D | Rows cleared | Pieces placed |
| --- | ---: | ---: | ---: | ---: |
| Selected player | 9 | 8 | 17 | 54 |
| Selected + early tap | 3 | 3 | 6 | 59 |
| Paired drops from issue 332 | 10 | 10 | 20 | 65 |
| Paired drops + early tap | 7 | 12 | 19 | 68 |

I kept the [selected notebook](../../maze-reserves/harvest-step/selection.json). The combined player got the required two extra rows in total, but it needed to match or beat the selected player on each board and gain a row over paired drops. On C it placed 35 pieces against the paired player's 34 and finished with **seven covered holes against one**. The video marks each gap under a block in the final picture. [Targets set before play](https://github.com/lucronn/sdcp/issues/333) · [Frozen seeds, order and builds](https://github.com/lucronn/sdcp/tree/305be0ce44af20df673822bc22fcf31d8365cdbf/benchmarks/falling-blocks/early-reveal)

## When to tap

The previous turn must show the same pile, with an acknowledged wait and no input pending. A newly arrived strip must contain two or three adjacent squares of one color along the top edge, with at least seven empty rows below. The player checks the clock, the change since the last settled pile and the instructions for speeding up the fall. It uses the cell colors it already read. One ordinary Down press brings more of the piece into view. Steering and rotation still require a complete shape. [Change](reveal.patch) · [Boundary cases](test_early_reveal.py)

I tried the same change with single drops and with [the faster drops from issue 332](../entry-frame/). On each pair the pictures and commands matched up to the first tap. The camera ran at 20 frames per second. I measured from the shared picture to the first matching four-square piece, including the pictures between decisions. [Timing checks](visibility.py)

| Board and drop style | First changed decision | Wait for gravity | Tap Down | Time saved |
| --- | ---: | ---: | ---: | ---: |
| C, single | 44.40 s | 1.80 s | 0.25 s | 1.55 s |
| D, single | 5.20 s | 1.40 s | 0.25 s | 1.15 s |
| C, paired | 7.80 s | 0.60 s | 0.25 s | 0.35 s |
| D, paired | 30.40 s | 1.40 s | 0.25 s | 1.15 s |

Later moves led to different piles. Across all four games with early taps, **57 of 57** eligible entries showed the full piece within 250 ms. The players that waited saw it that quickly on **9 of 80** eligible entries. Only the first change in each pair had identical prior pictures. [Replayed decisions](controls.json) · [Earlier trial pictures](earlier.json)

## Checking the pictures

The external practice board supplies no numeric score. I counted rows from the organizer's camera. Three clears initially went missing. The falling piece vanished for a frame before the pile shifted and three new squares appeared up top. On C with the single tap the cell count went 52 → 48 → 45. The old counter looked for a loss of more than four cells in one picture.

The counter now checks for a complete row, the intervening pile and the exact shifted cells. The existing referee also had to reconstruct the landing and the next board for every clear. The three redraws were C single tap at frame 2,149, D single tap at 2,005 and D combined at 3,517. The earlier four games still finish 21–21. [Row counter](../measure.py) · [Regression cases](../test_measure.py) · [Independent landing check](../placement/check_games.py)

All eight games lasted 180 seconds. I verified 7,192 replies and 7,184 following receipts. Each final reply has aggregate organizer counts only. No inputs were dropped, refused or replaced. All four readers also repeated the same 897 decisions on three archived boards with a different layout. [Other layouts](nested.json) · [Recording digests and test counts](run.json) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/52129089591)

| First games | Selected | Early tap | Paired | Combined |
| --- | --- | --- | --- | --- |
| C · 1187233508 | [Camera](c-selected.tar.xz) | [Camera](c-reveal.tar.xz) | [Camera](c-descent.tar.xz) | [Camera](c-combined.tar.xz) |
| D · 1001437372 | [Camera](d-selected.tar.xz) | [Camera](d-reveal.tar.xz) | [Camera](d-descent.tar.xz) | [Camera](d-combined.tar.xz) |

## Reproduce

Run these checks here with Python 3.12, the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and FFmpeg.

```sh
python -B ../test_measure.py
python -B results.py --check
python -B show_entry.py one-tap.mp4
```

The [Ubuntu workflow](../../../.github/workflows/practice-partial-reveal.yml) rebuilds each pair from the pinned archive. Both new notebooks built seven native helpers. The early tap passed 1,054 installed tests and the combined version passed 1,062 on the Mac and on each respective Linux host. [Notebook hashes](packages.json) · [Board source](../source.json)

To rerun board C and replay the original public recordings, use two fresh directories. Substitute `d` and fresh paths for the second board.

```sh
python -B host.py plain-run c plain
python -B host.py paired-run c paired
set -- plain-run/selected/source plain-run/reveal/installed paired-run/descent/installed paired-run/combined/installed
python -B decisions.py "$@" --check
python -B decisions.py "$@" --archived --check
python -B nested.py "$@" --check
```
