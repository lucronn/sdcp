# The building was already paid for

![The original stone counter before and after the power purchase beside both notebooks' readings and return visits](purchase.png)

On March 11 the game accepted Q and charged six stone for a generator. The selected agent read **10 → 12**, so it waited and later inspected the same paid tile four times. The construction-only trial read **18 → 12**, recorded the payment at 30.8 seconds and made **zero return visits**. The second generator was paid for at 32.0 seconds, **1.2 seconds earlier**. [Original offer](../cave-three-nine/selection/pictures/22c88799d03d4ced38ecd7dc3c1bf44b2eb09f04a2a2f8e2965ca275d40813a8.jpg) · [Controls, payment receipts and site visits](results.json)

## What changed in the games

Each cell gives **verified excavations / paid buildings** after one minute. The first trial used the practice recorder’s alternate eight for every HUD number. The second used it only for stone while inspecting or buying a building. The HUD cache distinguishes the two reading modes even when the JPEG pixels are identical. [Global patch](eight.patch) · [Construction-only patch](scoped/eight.patch) · [Same-picture cache check](scope-check.json)

| Practice game | Selected | All fields | Construction only |
| --- | ---: | ---: | ---: |
| Mac · March 11 | 8 / 3 | 7 / 2 | 7 / 2 |
| Linux VM · March 11 | 7 / 2 | 7 / 2 | 7 / 2 |
| Mac · September 6 | 3 / 0 | 3 / 0 | 3 / 0 |

The global trial first changed a move at 25.6 seconds, while digging. The construction-only trial preserved the original purchase. Both trials fell short of the March Mac control’s eight digs and three paid buildings. I kept the selected notebook on both hosts. The two Mac dates share the organizer-reported seed, but the opening board pictures differ at **13 tile positions** before the first excavation. [Opening pictures and tile readings](opening.json) · [Full comparison](results.json)

## Where the third building went

Both 90-second games reproduced all 299 pictures and moves from their respective one-minute games. The selected agent finished the longer run with **12 digs and 3 buildings**. The construction-only trial finished with **9 digs and 3 buildings**. [Comparison through the original time limit](results.json)

At **35.2 seconds** the third site visibly offered **[Q] Generator — 1 iron / 6 stone**. The trial had one iron and seven stone. It recognized the site heading but could not read the recipe. The generator template differed by **49 bits** and the smelter template by **48**. The reader accepts a difference of at most 36 and a lead of at least eight. On the next two visits the Core obscured the menu. At **61.8 seconds** the generator text was readable from a different point in the tile. The independent recorder confirmed the payment at **62.2 seconds**. [See the missed offer](tooltips/f7690c6d3b56454d82caaa127130ac62ab1f01e86513b3986aaad320337b9fd2.png) · [See the accepted offer](tooltips/22915478901883d13a347fbf5b949f0705ab867ffc27faeb79bc32ffc5dffd5d.png) · [Every inspection and template distance](site-visits.json)

The public optical check re-reads 175 labeled fields and purchase pictures. All 104 iron test results were preserved, including the three known misses. The original 18 stone is the corrected reading in the paired purchase example. [Labeled inputs and outputs](runtime-fields.json)

## Reproduce the comparison

These commands run from the public checkout with Python 3.11 or later, Pillow and Polars. The first two checks read the published records, original labeled fields and bounded tooltip images. [Download the original organizer pictures](https://github.com/lucronn/sdcp/releases/download/cave-building-spend/cave-building-pictures.tar.gz)

```sh
study=benchmarks/cave-building-spend
python "$study/verify.py"
python "$study/site_visits.py"
python "$study/pictures.py" cave-building-pictures.tar.gz
```

To repeat a game, set `PARENT` to the selected notebook with digest starting `5b1da6db`, `PROJECT` to the private contest project containing the practice runner and `OFFICIAL` to the downloaded organizer kit. Use the contest Python environment. The same builder reconstructs either candidate from the published patch and verifies the complete notebook digest.

```sh
work=$(mktemp -d)
export PYTHONPATH="$OFFICIAL" PYTHONDONTWRITEBYTECODE=1 LP_NUM_THREADS=1 POLARS_MAX_THREADS=1
python benchmarks/racing-reserve/build.py "$PARENT" "$work/all-fields.ipynb" --evidence "$study" --patch eight.patch
python benchmarks/racing-reserve/build.py "$PARENT" "$work/construction.ipynb" --evidence "$study/scoped" --patch eight.patch
python "$study/observe.py" "$PROJECT" "$OFFICIAL" "$work/construction.ipynb" "$work/test" 2026-03-11
python "$study/check_scope.py" "$work/test/notebook"
```

The participant receives the organizer’s ordinary game pictures and chooses its own moves. The external observer records the participant’s pending order, actual balance reads, new entries in its list of completed buildings and subsequent site inspections. The independent practice recorder requires a pictured affordable offer, accepted Q, consecutive valid receipts and the exact five- or six-stone debit. A verified excavation requires the rock to change and the higher stone balance to appear in two pictures. The local organizer returned no numeric game score. [Original selection rules](https://github.com/lucronn/sdcp/issues/31) · [Construction-only trial criteria](https://github.com/lucronn/sdcp/issues/31#issuecomment-7848746213)
