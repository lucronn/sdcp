# Reading the slash in zero and the lower loop in six

Both Cavebots players dug the same rock. The counter went from **27 stone to 28**. The installed player read 20 and waited. The trial read 28 and moved to the next building site **0.8 game seconds sooner**. Their previous 878 pictures and moves matched. Both recorders saved the same three original crops. [The rock and counter before and after the dig](first-dig.png)

![Three original game counters beside the installed and revised participant readings](counter-readings.png)

The installed player compares each printed digit with a small template. When the templates for five and six are close, the trial looks for ink running down the lower left of the original six. For zero and eight it checks whether the gaps above and below the middle stroke are aligned. The slash in zero pushes them to opposite sides. The decision uses the visible shape at the current turn.

On **191 distinct labeled counter images**, the installed reader got 177 right and the trial got 187. It fixed ten readings while preserving all 177 previously correct ones. Seven corrected digit shapes were outside the four used during development. Both readers abstained on the four remaining fields. The covered-counter and defeat-screen controls also stayed unreadable. [Every changed reading and original mask](archived-readings.json) · [Notebook patch](strokes.patch)

## What the game did

At 175.8 seconds in the September battle, both players had been waiting for the pictured iron tile to clear. The trial recognized the stone increase on the same frame that the independent recorder confirmed the excavation. It moved to inspect the next site. The installed player issued that same move at 176.6 seconds. The new player then saw a generator it could afford, but its short recipe reader missed the offer and it moved away. The previously tested full-word reader recognizes the printed offer in that exact picture. [Next building offer](next-site.jpg)

The ten-minute Mac trial bought seven generators and two smelters. The installed player bought four buildings. Both stayed in the same battle for at least 9:59 and answered all 2,999 turns. Of 177 readable numbers on 60 fresh pictures, the trial got 174 right and the installed reader got 159. Three partly covered fields were left ungraded.

| Practice | Turns received, installed / trial | Confirmed digs, installed / trial | Paid buildings, installed / trial |
| --- | ---: | ---: | ---: |
| September, Mac, ten minutes | 2,999 / 2,999 | 38 / 37 | 4 / 9 |
| March, Mac, one minute | 299 / 299 | 8 / 7 | 3 / 2 |
| March, Linux, archived control and new trial | 299 / 294 | 7 / 5 | 2 / 3 |
| March, Linux, back-to-back repeat | 296 / 294 | 3 / 2 | 1 / 2 |

I kept the installed contestant. On the Mac the smaller March trial avoided four return visits to paid sites, but it also lost a dig and a building. The Linux games missed scheduled turns and showed different pictures before or at the first changed move. The organizer returned no numerical score for these practices. [All four comparisons and verified payments](results.json)

## The practice recorder now reads 26

The separate recorder also read a pictured 26 iron as 25. Its revised reader got **187 of 191** archived fields right, up from 179, and **281 of 285** readable fields in 96 scheduled fresh pictures, up from 273. It preserved every previously correct reading in both sets. The two sets include repeated digit shapes and the March games revisit the same board. [Every changed reading](observer-results.json)

I installed the revised practice recorder on Mac and Linux. Both ordinary digging and spending tools now read 26 on the original picture. Both hosts retained the same contestant notebook. Before installation I played with the new recorder and that notebook on both hosts. Every one of the 299 Mac pictures and moves matched the original game. Linux delivered 297 turns, compared with 296 in its control. The pictures already differed at 0.6 seconds while the players clicked the same spot. [Installation receipts](selection.json) · [Original picture](../cave-recipe/energy/uncover/pictures/2701da125c2fa5bba05acd3ca01593cc7ade37248e55cc4846def2597a009d38.jpg)

This accuracy has a small cost. Median CPU time per field rose from 20.94 to 23.54 microseconds on Mac and from 59.13 to 68.13 on Linux over ten alternating passes. All 350 tests passed on each host with the trial contestant and again with the trial recorder. [Mac timings](mac-timing.json) · [Linux timings](linux-timing.json) · [Selection check](selection.py)

## One more generator

At 44.2 seconds on the March Mac board, the trial had one iron and eight stone. It skipped a generator it could afford. I added the previously tested full-word reader to the stroke trial and played the same minute again. This time the player pressed Q on the same picture. At 44.6 seconds the counters showed zero iron and two stone. That was the price. It bought three buildings and made seven digs. The ordinary reporter counted two buildings because it also missed the written offer. All three payments are visible in the original game pictures. [Offer and debit](generator/results.json) · [Original pictures](generator/pictures/)

## Reproduce

From this directory download the seven game-picture archives and run the checks with Pillow, NumPy and Polars. The sample labels were transcribed from game pictures without displaying either contestant's numbers. A null marks a field that could not be read confidently. [Original pictures and checksums](https://github.com/lucronn/sdcp/releases/tag/cave-counter-strokes) · [Sample labels](labels.json)

```sh
gh release download cave-counter-strokes -R lucronn/sdcp --pattern '*-pictures.tar.xz' --dir games
(cd games && shasum -a 256 -c ../picture-archives.sha256)
python optical.py
python games.py
python observer.py
python generator_check.py
python selection.py
```

The optical check can also run against either extracted notebook. The fresh games used the original practice reader unless the run name includes `recorder`. The original reader can be rebuilt by applying `../cave-three-nine/selection/practice.patch` to `../cave-practice-readback/cave_practice_digits.py`. Apply this study's `practice.patch` to reproduce the revised recorder. [Both source identities](identity.json)

```sh
python ../racing-reserve/build.py installed.ipynb trial.ipynb --evidence . --patch strokes.patch
python optical.py --runtime /path/to/extracted/trial
python observe.py PROJECT OFFICIAL trial.ipynb mac-september 2026-09-06 --minutes 10 --site-pictures
python collect.py mac-september PROJECT
```

`PROJECT` is the ordinary contest practice project. `OFFICIAL` is the downloaded organizer kit. The first command checks the parent, changed cell and complete output against their recorded digests. [Notebook identities](identity.json) · [Tracking issue](https://github.com/lucronn/sdcp/issues/40)
