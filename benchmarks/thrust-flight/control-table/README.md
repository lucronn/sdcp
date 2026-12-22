# Flying from the manual

With instructions written as sentences, the released pilot cleared eight gates. When I gave it the game author’s control table, it spent all 45 seconds on the start screen. The trial read the table and cleared **eight gates** on the same course. On a fresh course I reversed the columns and listed the up arrow first. The released pilot stayed on the menu. The trial used the up arrow and cleared **eight gates**. [Watch both courses](flying-from-the-manual.mp4) · [Jump to the reversed table](flying-from-the-manual.mp4#t=10)

| Course | Previous first-flight gates | Trial first-flight gates | Previous → trial screen score | Clean replies, previous / trial |
| --- | ---: | ---: | ---: | --- |
| Author’s table, October | 0 | 8 | 0 → 110 | 224/224 clean · 224/224 clean |
| Reversed columns, December | 0 | 8 | 0 → 110 | 224/224 clean · 224/224 clean |

Both players received the table in the public organizer’s text instructions. The game, camera, button behavior and 45-second budget stayed the same within each pair. Each gate required the independent referee to see the plane approach, pass between the pillars and clear them. The score column gives the highest number readable on two consecutive original pictures. [Author’s controls](https://github.com/Abolfazl-Arzandi/flying-game/blob/8647c8d1567e2b1c863d1526d1c7769865765e32/README.md#controls) · [Course settings and input text](protocol.json) · [Original scores and receipts](results.json)

## Which key reached the game?

On October the trial’s first accepted inputs were press Space at 0.25 s, hold Space at 1.85 s, release Space at 3.85 s. On December they were press Space at 0.25 s, hold ArrowUp at 1.85 s, release ArrowUp at 3.85 s. The measurement checks the next camera packet’s held-key state after each key press or release for which the organizer delivered a follow-up packet. [Check the receipts](score_tables.py)

With Space in place of W for upward thrust, 224 of 224 decisions had the same flight purpose and 896 of 896 original camera frames matched the previous prose flight byte for byte. This comparison uses the same seed and counts a documented press or release of the lift key as the same maneuver. It was measured after the first table pair.

The reader uses the input and action headers to tell the two columns apart. It accepts a documented hold for upward thrust in a flight objective and uses the first supported keyboard alternative listed. It treats a pointer-only row, a chord and an ambiguous binding separately. The existing pilot steers from the plane and openings in the camera picture. Only the instruction reader and its tests changed. [Exact source change](flight-key-table.patch) · [Regression tests](package-tests.txt)

## Selection

The packaged notebook repeated 224 of 224 controls and 896 of 896 pictures from October’s prose run. In the four stock games, 543 of 596 control decisions, 543 of 596 decision pictures and 3 of four on-screen scores matched the release. I kept the previous release. The trial missed one scheduled turn in Asteroid Capitalist. [Four stock scorecards](stock/) · [Selection](selection.json) · [Registered conditions](https://github.com/lucronn/sdcp/issues/124)

## The missing stock turn

The stock runs matched for the first 96 decisions and camera pictures. At 19.2 seconds the trial sent the same control on the same picture, but the reply took 186.415 ms. The organizer accepted it at frame 388 and sent the next request at frame 392. The trial answered 148 of 149 turns in that game.

I replayed the fourth game on its own with clocks around the notebook. Both versions answered all 149 turns, made the same 149 decisions, received the same 149 decision pictures and finished with $540 in pictured earnings. The same reply took 11.044 ms for the release and 10.927 ms for the trial. The notebook itself used 3.780 ms and 3.447 ms respectively. The original circuit recorded only the total reply time, so the source of its delay is unresolved. [Original and standalone timings](clock/results.json) · [Two clocked game records](clock/) · [Diagnostic registered before the replays](https://github.com/lucronn/sdcp/issues/124#issuecomment-7944046046)

## Reproduce the measurements

With Python 3.12, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and the patch utility, run the command below from the public checkout. It downloads the original games, rebuilds both notebooks, checks the full set of source files in the trial package and rescores the five flights and four stock games. [Download the evidence](https://github.com/lucronn/sdcp/releases/tag/flight-control-tables)

```sh
python benchmarks/thrust-flight/control-table/verify_tables.py /tmp/sdcp-flight-table-check
python benchmarks/thrust-flight/control-table/diagnose_clock.py
```

To play fresh games, stage the original unmodified SDK and October game using the existing flight instructions and give the recorder both frozen notebooks and a fresh destination. [Flight setup](../#reproduce-the-flights) · [Registered recorder](play_tables.py)
