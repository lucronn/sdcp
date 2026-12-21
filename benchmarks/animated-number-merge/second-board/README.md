# 2048 on a second starting board

For the first 654 turns the two players saw the same pictures and chose the same controls. At **2:11** both saw the same board again. The installed player waited. The repair had confirmed all sixteen tiles twice and pressed Left. The pictures diverged 0.4 seconds later. Six minutes in, the installed player had **4,020 points** and the repair had **11,444**. [Watch the 23-second comparison](second-board.mp4) · [Replays on identical inputs](identical-inputs.json)

| Independent game on Mac | Points | Largest visible tile | Acknowledged arrows | Turns received |
| --- | ---: | ---: | ---: | ---: |
| Installed player | 4,020 | 512 | 252 | 1,798 / 1,799 |
| Grid recovery | 11,444 | 1,024 | 673 | 1,799 / 1,799 |

Neither reached the 2,048 tile. The repair restored the grid six times and reproduced every live control in replay. The installed player’s final arrow went out at 2:10.2. At 5:10.4 the gateway missed one scheduled observation while the board was stationary. Its receipt puts the preceding reply at 160 ms against a 150 ms clock allowance. The registered comparison required complete delivery for both players, so I kept the existing Mac notebook. [Game criteria](comparison.json) · [Six recovered grids](recovery/confirmed-grids.json) · [Timing receipt](installed/practice.json) · [Selection record](selection.json)

The last repair picture caught the “+16” animation over SCORE. Both counters showed **11,428** when the last Up arrow was sent and again when it was acknowledged. That slide earned 16 points. The last picture shows **11,444** on BEST, and the remaining replies were waits. [Picture when Up was sent](recovery/last-merge/7188.jpg) · [Acknowledgement picture](recovery/last-merge/7192.jpg) · [Final counters](recovery/finish.jpg) · [Score checker](../second_board.py)

## Checking that the board changed

I first advanced the practice date by one day. That changed the browser clock and left the original opening in place. I kept both date-only games, then registered the date string as the organizer’s seed salt before either player saw the new board. The old seed was `1216778530`. The independent seed was `499622224`. Its two runs had byte-identical opening JPEGs and different starting tiles from the old board. [Old opening](date-only/installed/opening.jpg) · [Independent opening](installed/opening.jpg) · [Four final pictures](four-finishes.jpg)

| Same original seed | First game | Date-only repeat | Identical decision pictures | Identical controls |
| --- | ---: | ---: | ---: | ---: |
| Installed player | 1,872 | 3,268 | 15 / 1,799 | 1,491 / 1,799 |
| Grid recovery | 11,448 | 11,448 | 1,799 / 1,799 | 1,799 / 1,799 |

## When the new tile cannot change the next move

In one position, pressing Up left six empty squares. A 2 or a 4 could appear in any of them. I ran the existing planner on all twelve possibilities. Every one chose Right. The live player also pressed Right when the animation finished. [Three original pictures](animation/twelve-boards.jpg) · [Source frames](animation/example.json)

I tested that calculation on verified slides where the board still looked unchanged after 200 ms, was unreadable after 400 ms, and was readable after 600 ms. On the first repaired game, all possible new tiles gave the same next move in **52 of 489** cases. On the independent repaired game, they agreed in **69 of 473**. All 121 choices matched the following live arrow. This was an offline test. Sending those arrows earlier still needs a live timing test. [First game](animation/first-board.json) · [Independent game](animation/second-board.json) · [Calculation](../agreed_moves.py)

The frozen repair rebuilt from the current editable source and passed 412 tests on Mac with the six native helpers. My first test command omitted the organizer SDK directory and produced 22 import errors. The rerun used the verified organizer kit. [Build and test record](source-tests.json)

## Reproduce the comparison

Use the [original game, organizer kit, recorder and two frozen notebooks](../#reproduce-the-six-minute-study). Set the practice date to `2026-12-22`. For the independent board, also pass `--seed-salt 2026-12-22` to `play.py`. The date sets the browser clock. The organizer derives the random board from the seed salt and the game key. [Registered test](https://github.com/lucronn/sdcp/issues/70#issuecomment-7901996758) · [Seed correction before independent play](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902037984)

From the parent benchmark directory, `python second_board.py --check` checks the four game receipts and compares the date-only repeats with the earlier recordings. It rereads the final counters, checks the input acknowledgements and identifies turns on which two frozen notebooks chose different controls from the same pictures. [Identical-input results](identical-inputs.json) · [Selection criteria and outcomes](comparison.json)

Each independent game archive contains the original decision pictures, intervening pictures, timestamps, inputs and organizer records. For a date-only repeat, first unpack the original archive for that notebook, then extract its repeat archive in the same directory. The repeat overwrites the turn log and adds pictures unique to that run. Each `gateway.json` records both archive digests and the numbers of included and reused JPEGs. [Independent games and repeat archives](https://github.com/lucronn/sdcp/releases/tag/animated-2048-second-board) · [Original game archives](https://github.com/lucronn/sdcp/releases/tag/animated-2048-practice)

```sh
python -c 'from benchmark import materialize; from pathlib import Path; materialize("installed", Path("/tmp/installed-player")); materialize("recovery", Path("/tmp/recovery-player"))'
mkdir -p /tmp/repeat-installed /tmp/second-recovery
tar -xzf animated-2048-pictures.tar.gz -C /tmp/repeat-installed
tar -xzf date-only-installed.tar.gz -C /tmp/repeat-installed
tar -xzf second-board-recovery.tar.gz -C /tmp/second-recovery
python check.py --run /tmp/repeat-installed --modules /tmp/installed-player --study second-board/date-only/installed --check
python benchmark.py /tmp/second-recovery /tmp/merge-kit --worker /tmp/recovery-player --compare-until-change
python recoveries.py /tmp/second-recovery /tmp/recovery-player
python agreed_moves.py /tmp/recovery-player second-board/recovery --check second-board/animation/second-board.json
python timelapse.py second-board second-board-installed.tar.gz second-board-recovery.tar.gz second-board.mp4
```
