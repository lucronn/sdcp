# Returning when the smelter becomes affordable

At 29 seconds both Cavebots players saw a smelter they could not afford. At 32.6 seconds both had enough. The installed contestant clicked a bonus rock. The trial returned to the site, read the current offer and pressed Q. At 33.8 seconds the game showed a completed smelter and deducted exactly three energy, two iron and five stone. [Original offer](pictures/3468b70d7590fb0c669930490164460742f6716c51a006f53489904adf648e1a.jpg) · [Completed building](pictures/ba713e0fc243d42144ab58cc6c817125f5cd2c1a137ea991d2fadb86b3718d82.jpg)

![Two visits to the same site and the balance after the game accepted the purchase](purchase.png)

| One minute on Mac | Installed contestant | Trial |
| --- | --- | --- |
| September 6 | 3 verified digs, 0 buildings | 3 verified digs, 1 smelter |
| March 11 | 8 verified digs, 3 buildings | 8 verified digs, 3 buildings |

The fresh September control reproduced all 299 archived pictures and actions. The first 163 pictures matched the trial through the decision at 32.6 seconds. On March 11 the fresh trial matched all 299 pictures and moves from the archived installed contestant. Each game delivered all 299 scheduled decisions without an input error. Cavebots scores battle survival. Each one-minute game showed 59 seconds of continuous battle and the local organizer returned no final score. This is an isolated notebook trial on Mac. The installed contestant remains the control. [Both comparisons](results.json)

The player remembers a site where it saw a smelter while short of energy. Once its balance reaches the price it can revisit before its usual six-second wait ends. It reads the heading and offer again at the held pointer before buying. The memory is consumed on the visit and cleared on a new battle. The 350 existing contestant tests and three new checks passed on Mac. [Controller change](revisit.patch) · [Changed offers, incomplete balances and battle resets](test_revisit.py)

Run the public check from the repository root with Pillow and Polars installed.

```sh
study=benchmarks/cave-recipe/energy
python "$study/check.py"
python "$study/figure.py"
```

To rebuild the exact measured notebook from the installed parent, set `SELECTED` to the notebook identified in [identity.json](identity.json). The builder checks the source, patch, resulting contestant and whole notebook.

```sh
python benchmarks/racing-reserve/build.py "$SELECTED" trial.ipynb --evidence "$study" --patch revisit.patch
```

To repeat either Mac game, use `benchmarks/cave-building-spend/observe.py PROJECT OFFICIAL NOTEBOOK OUTPUT YYYY-MM-DD --minutes 1 --site-pictures` in the contestant environment. `PROJECT` contains the ordinary practice runner and `OFFICIAL` is the organizer’s downloaded kit. The independent verifier checks the receipt after the pointer return, the purchase, the resource fields in the original JPEGs and the dig records. [Raw journals](games/) · [Verifier](check.py)
