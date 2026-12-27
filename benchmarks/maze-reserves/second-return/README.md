# One fewer return

The [battery detour](../station-approach/README.md) stopped one move short of a battery. On the way there it had walked up, down, up and down. I tried skipping the second trip. [Watch the comparison](../../../media/practice-demos/maze-second-return/one-fewer-return.mp4) · [Measurements](results.json) · [Issue 325](https://github.com/lucronn/sdcp/issues/325)

## Where the two moves went

At **201.4 seconds** both players had 13 charge. The stairs were eight moves away. Going up again would put the player nine moves from the stairs with 12 charge. That left three. Heading down left five.

I used the last three paid positions to recognize the return. Before repeating it, SDCP checks the latest picture, counters and input receipt. It looks for a nearby pickup, then counts what it could take to the next floor. If repeating an empty step would cost the fourth unit of charge, it takes one step toward the exit and checks again. The estimate counts visible batteries. A moving flower only pays when the player catches it. [Player change](second.patch) · [Tests](test_second_return.py)

| December 6 practice maze on Ubuntu | Selected | Battery detour | Skip the repeat |
| --- | ---: | ---: | ---: |
| Entered floor 24 | 203.8 s | 205.4 s | 204.6 s |
| Charge on arrival | 1 | 3 | **5** |
| Steps to the first battery | 4 | 4 | 4 |
| Highest floor | 24 | 24 | **25** |
| Nutrients at best score | 43 | 43 | 43 |
| Best score | 1,032 | 1,032 | **1,075** |

The new player took two steps up and two left. At 206.2 seconds the game showed it on the battery with seven charge, up from two. It took five more steps to the stairs and reached floor 25 at 208.2 seconds. It had two charge left there. The next battery was four steps away. Apparently this is a recurring expense.

## What I checked

I used this board to design the change. I registered the [test](https://github.com/lucronn/sdcp/blob/14af019ca61f7ab6b7404a60f351d06fb2ccd75b/benchmarks/maze-reserves/second-return/protocol.md) before the [first Ubuntu game](https://github.com/lucronn/sdcp/actions/runs/52110009132). The opening, seed and first 1,006 replies matched the battery detour. All 1,007 pictures through the changed move were identical. The new check changed one decision. After that, the player saw a different game.

I replayed the full four minutes against the original pictures and recovered all **1,199** decisions. I checked **1,198** following receipts and all 59 paid turns from the start of the detour until the player ran out of charge. I independently counted the steps to the stairs for every combination of visible batteries. The estimates agreed with what the player saw at the start of floor 24. [Verification code](measure_return.py) · [Camera and record hashes](archives.json)

All 1,055 installed tests passed on Mac and Ubuntu. I checked the 102 organizer files on both. On the earlier Mac camera I found the same first change at 201.4 seconds. I matched all **3,597** decisions on the other three boards. The new rule never fired there. This qualifies the player for fresh comparisons. I kept the [selected notebook](../harvest-step/selection.json) for now. [Earlier camera checks](original.json) · [Trial notebook and recordings](https://github.com/lucronn/sdcp/releases/tag/maze-second-return)

## Four fresh boards

The two players tied on all four new mazes. I counted 52 repeated steps on their first attempts. Each still left enough for a direct walk to the stairs with at least four charge to spare. [Read the follow-up](fresh-boards.md) · [Measurements](series-results.json) · [Two attempts by the selected player](../../../media/practice-demos/maze-retry/six-on-the-retry.mp4)

## Reproduce

Use the [same setup as the detour](../station-approach/README.md#reproduce). Start here with the [detour source](https://github.com/lucronn/sdcp/releases/tag/maze-station-approach) as `practice-source.tar.gz` and the organizer files in `kit`.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B check_repeat.py assets trial/installed kit > earlier.json
diff -u original.json earlier.json
python -B measure_return.py assets trial/installed kit > measured.json
diff -u results.json measured.json
python -B show_return.py assets one-fewer-return.mp4 > rendered.json
```

The [film](show_return.py) slows down both Ubuntu recordings. It aligns the walk to the stairs, then shows each player at 206.2 seconds. I froze the left camera when its charge reached zero. The last two pictures show the best scores. [Frame hashes](film.json)
