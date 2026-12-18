# When the counter says 57

The game drew 5 and 7 with one shared stroke. The previous reader returned an empty value, and the robot stood still with 57 stone. The revised reader tries cutting a wide shape in two. Both halves must look like known digits, and every plausible cut must give the same number.

| Original game image | Previous reader | Revised reader |
| --- | --- | --- |
| ![Stone counter showing 57](labels/002-original.png) | Unknown | 57 |
| ![Energy counter showing 85](labels/001-original.png) | 6 | Unknown |

Across 971 archived screens, the change affected 11 of 2,913 resource readings. Four showed the same 57 and seven showed the same 85. On 53 hand-labeled examples the number of correct reads rose from 46 to 47, wrong reads fell from three to two, and each reader left four unresolved. Both remaining errors read 26 iron as 25. A separate 16-label Linux set stayed at 14 correct. Among 24 constructed wide pairs, the reader got 13 right and declined 11. A narrow, artificially joined 11 still looks like 0 to the original single-digit path.

Run `python3 benchmarks/cavebots/touching-digits/verify_labels.py` with Pillow installed to check the source pictures, labels, masks and constructed pairs. The four notebooks and the rule for choosing one were frozen before the new runs. A candidate needs more verified digs, at least as many buildings, and a pictured success after its own previous notebook stopped acting. [Frozen notebook hashes](notebooks.json) · [Experiment issue](https://github.com/lucronn/sdcp/issues/8)

## Ten minutes per notebook

| Ten minutes on the same cave | Verified digs | Buildings | Digs after its previous last input |
| --- | ---: | ---: | ---: |
| Previous notebook | 41 | 9 | 0 |
| Previous + touching digits | 46 | 10 | 5 |
| Two-picture digs + touching digits | 92 | 7 | 18 |
| Two-picture digs + corrected 8 + touching digits | 107 | 8 | 16 |

I installed the counter fix. It made five more verified digs after the old notebook stopped. At 562.0 seconds it bought another smelter, taking the stone balance from 64 to 59. The 107-dig version built eight structures, one short of the nine required to replace the previous notebook. The unchanged notebook reproduced all 2,999 pictures and moves from its earlier run. Reading its final 57 correctly recovered one old dig, which brought the baseline from 40 to 41. All four runs use that same scoring method.

The old version of this driver last acted at **502.2 seconds**. The revised version clicked a tile at **517.8**. Stone rose from **57 to 58**, and the tile stayed changed on the next picture, at 520.0 seconds.

![Three original game pictures showing a dig, a changed tile, and the higher stone balance](resumed-dig.png)

All **11,996 scheduled pictures** arrived, with zero game or input errors. Every run recorded at least 599 seconds of continuous battle. The practice gateway supplied no competition score. Two earlier attempts missed observations. The first baseline missed 3 pictures and the first corrected-8 run missed 1. I repeated both ten-minute runs with the same frozen notebooks and seed. The public ledger keeps both incomplete attempts. [Full results](results.json) · [Both incomplete attempts](coverage.json) · [Four-game integration check](four-game)

The public download contains the decision ledger, the crops used to count outcomes and full-size JPEGs for the examples. [Recording sizes and hashes](streams.json)

A dig requires an accepted click, a changed tile, and a higher stone balance in two consecutive pictures before another control. A building requires a pictured offer and its exact cost deducted. The last column starts after each trial’s own previous last input. Two-picture trials also contain the earlier smelter-refill rule.

Run `python3 benchmarks/cavebots/touching-digits/verify.py` to replay the clicks, purchases, comparisons, original pictures and selection. Run `python3 benchmarks/cavebots/touching-digits/verify_fields.py` to check the counter reads across every new battle frame. [Live field totals](field-summary.json) · [Next racing experiment](https://github.com/lucronn/sdcp/issues/9)

Across all 35,952 new battle readings, the old and revised readers differed 591 times. Every difference was the printed 57. The waiting baseline supplied 487 of those pictures.

The installed notebook rebuilt byte for byte, passed 318 local tests and completed 119 observations in each of four public games. [Installed notebook fingerprint](installation.json)
