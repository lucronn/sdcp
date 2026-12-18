# The generator was affordable on the first visit

![The actual Q offer and the time of the third confirmed generator purchase with each reader](generator-purchase.png)

The previous construction trial recognized its third generator at 61.8 seconds. A reader that checks the printed Q, the whole word and its price recognized it at **35.2 seconds** on the same game picture. The player had one iron and seven stone. At **35.6 seconds** the balance fell to zero iron and one stone. The previous trial paid at **62.2 seconds**. [Original purchase picture](proof/f7690c6d3b56454d82caaa127130ac62ab1f01e86513b3986aaad320337b9fd2-offer.png) · [Moves and confirmed payments](results.json)

| March 11 Mac practice | Digs / buildings at 60 s | Digs / buildings at 90 s | Third payment |
| --- | ---: | ---: | ---: |
| Selected notebook | 8 / 3 | 12 / 3 | 59.4 s |
| Selected notebook with recipe reader | 8 / 3 | 10 / 4 | 36.8 s |
| Previous construction trial | 7 / 2 | 9 / 3 | 62.2 s |
| Construction trial with recipe reader | 8 / 4 | 10 / 5 | 35.6 s |

I kept the selected notebook. Both new builds spent sooner. Both finished with two fewer excavations than the selected notebook. Cavebots scores the best battle's survival time. All four runs showed **89.0 seconds of continuous battle** when the 90-second practice ended. The organizer returned no numeric score. Each run delivered all 449 decisions with zero action errors. Three runs were new. The archived selected notebook supplied the fourth. The new construction control reproduced all 449 pictures and actions from its earlier run. [Selection rules recorded before play](https://github.com/lucronn/sdcp/issues/32#issuecomment-7849199513) · [Direct notebook comparison](https://github.com/lucronn/sdcp/issues/32#issuecomment-7849248838) · [Organizer competition](https://www.kaggle.com/competitions/generalist-gaming-agent/overview/getting-started)

## Reading the offer

The short stencil measures the first three letters. It scored the pictured “Smelter” template one bit closer than “Generator.” The fallback removes the local background and checks a 15-pixel-high strip. It compares Q against W and gives the word, units, and both digits separate error limits. The same pointer, site heading, and affordability checks still apply. [Reader](generator.py) · [Rebuild its stencils from one separate practice picture](calibrate.py)

On 45 held-out pictures the combined reader got all **16 generator offers, two smelter offers and 27 unrelated views** correct. Four recovered pictures show two visits to this same site in the two notebook trajectories. Seven additional controls cover a wrong key, altered quantities, a missing unit or row, a clipped price and a displaced pointer. [Independent visual labels](labels.json) · [Per-picture results](optical.json)

The ordinary recorder shares the short recipe reader. For the comparison, I separately transcribed each distinct Q row, checked the held pointer, read the three balances from the original HUD and required an accepted Q followed by the exact pictured debit on consecutive receipts. The independent check also rejects refused, dropped or wrong-tool receipts. Both new notebooks passed all 60 focused Cavebots tests on the Mac. [Offer labels](offers.json) · [Receipt verifier](games.py) · [Focused test results](tests.json)

## Reproduce

From the public repository with Python, Pillow and Polars installed, run the following. The original-picture check takes the compressed download and matches the archived JPEGs back to the public crops. [Download the 89 original pictures](https://github.com/lucronn/sdcp/releases/download/cave-recipe/cave-recipe-originals.tar.gz)

```sh
study=benchmarks/cave-recipe
python "$study/calibrate.py"
python "$study/check.py"
python "$study/games.py"
python "$study/originals.py" cave-recipe-originals.tar.gz
```

To rebuild from the selected contest notebook, set `SELECTED` to the file whose digest starts with `5b1da6db`. The construction control is the published notebook from the previous experiment. The two JSON identity files record whole-notebook and served-agent digests. [Construction trial identity](identity.json) · [Direct trial identity](direct.json)

```sh
python benchmarks/racing-reserve/build.py "$SELECTED" control.ipynb --evidence benchmarks/cave-building-spend/scoped --patch eight.patch
python "$study/build.py" control.ipynb candidate.ipynb
python "$study/build.py" "$SELECTED" direct.ipynb
```

To repeat a 90-second game with the organizer kit and the contest practice runner, set `PROJECT` and `OFFICIAL` to their directories. Use a fresh output directory and the contest Python environment.

```sh
export PYTHONDONTWRITEBYTECODE=1 LP_NUM_THREADS=1 POLARS_MAX_THREADS=1
python benchmarks/cave-building-spend/observe.py "$PROJECT" "$OFFICIAL" candidate.ipynb practice-output 2026-03-11 --minutes 1.5 --site-pictures
```
