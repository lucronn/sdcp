# Animated 2048 on the contest clock

On a second starting board the grid repair scored **11,444** and the installed player scored **4,020**. Their first different action came after 654 matching turns on identical pictures. The control missed one scheduled turn later in the game, so I kept the existing Mac notebook. [Second-board comparison and selection record](second-board/) · [Watch the 23-second replay](second-board/second-board.mp4)

The grid recovery trial reached **11,448 points** and a **1,024 tile**. The installed notebook reached **1,872 points** and a **256 tile**. Each played the same starting board for six minutes and answered every turn. Neither reached 2,048. [Watch the 16-second comparison](grid-recovery.mp4) · [Both scorecards](comparison.json) · [Repaired player's final screen](recovery/finish.jpg)

| Mac practice game | Points on screen | Largest final tile | Acknowledged arrows | Decisions delivered |
| --- | ---: | ---: | ---: | ---: |
| Installed | 1,872 | 256 | 141 | 1,799 / 1,799 |
| Grid recovery | 11,448 | 1,024 | 666 | 1,799 / 1,799 |

The starting JPEGs matched. The two live runs first showed different animation frames at 3.0 seconds. Replaying the repair's own pictures reproduced all 1,799 controls and confirmed it restored the grid at 2:17.6 and 2:19.0. The trial crossed the registered threshold to play an independent board. [Live control comparison](comparison.json) · [Two restored grids](recovery/confirmed-grids.json) · [Replay checker](recoveries.py)

The installed notebook stopped with five empty squares. The original game kept running and the contest gateway kept sending pictures. From 1:11.4 to the end of the six-minute game, 1,443 consecutive decisions showed the exact same JPEG. [Final game picture](finish.jpg) · [Game receipt](gateway.json) · [Conditions registered before play](https://github.com/lucronn/sdcp/issues/70)

## What the reader lost

After pressing Left at 1:10.4, the installed reader tried to locate the 4 × 4 grid during a tile animation. Its new search failed, and it discarded the previous grid. On the final screen you can still read every number by applying the last confirmed grid to the current pixels.

The repair checks the normal reader first. If it fails, the player tries the last confirmed grid on the new picture. It checks the visible borders and every tile and waits for the same complete board on two consecutive observations. I rebuilt this trial directly from the installed notebook. Replaying the six original pictures around the stall made it press Left at 1:11.2. The installed player waited. [Six original pictures](stall-pictures/) · [Behavior change](recovery.patch) · [Recorded-input check](stall.py) · [Registered live comparison](https://github.com/lucronn/sdcp/issues/70#issuecomment-7901715179)

The arrow receipts confirm delivery. A separate check compares the pictured board at each arrow with the board at the next arrow and looks for one legal slide followed by one new tile. It verified 97 of 141 moves for the installed player and 538 of 666 for the repair. Some endpoints caught a tile in motion or were unreadable. The printed counters provide the final scores. [Installed move checks](moves.json) · [Repaired move checks](recovery/moves.json) · [Repaired score readings](recovery/score-readings.json)

## Reading unchanged tiles

A separate trial remembered the printed number for an exact RGB crop. It checked the full bytes and dimensions each time. Of 5,048 eligible reads, it reused 3,893. It returned all **1,799** of the installed player's controls on the recorded game, including the waits. The cache holds at most 64 small crops.

On the first 300 turns, the complete decision used **5.17% less calling-thread CPU** on the Mac across eight alternating pairs. The trial was slower in one pair. A single pass over all six minutes used 15.10 seconds of CPU for the installed player and 14.80 seconds for the trial. This test includes opening the JPEG, reading the board and deciding what to do. The timing improvement qualifies for a live comparison. The grid recovery experiment used its own notebook. [All eight pairs](mac-cpu.json) · [Cache change](reader.patch) · [Registered timing test](https://github.com/lucronn/sdcp/issues/70#issuecomment-7901630303)

## Earlier games with transitions disabled

In four earlier paired games of the original 2048, a deeper slide search produced four pictured wins. Its predecessor won one. Those full games disabled CSS transitions and ran in a private browser harness. The short test with animations on checked 60 moves. I checked all 164 checksums in the development archive before publishing the original game records here. [Eight final screens](earlier-finishes.jpg) · [Original scores, pictures and turn logs](earlier-games.tar.xz)

| Host and seed | Previous planner | Deeper planner |
| --- | ---: | ---: |
| Mac · 1904815529 | 16,760 · loss | 24,476 · win |
| Mac · 128318849 | 12,552 · loss | 20,912 · win |
| Linux · 1534061337 | 16,588 · loss | 20,324 · win |
| Linux · 398270449 | 20,744 · win | 20,968 · win |

## Reproduce the six-minute study

Use Python 3.12 with NumPy, Pillow and Polars. To reproduce the native build, use the competition's practice Python environment, a C compiler and the libjpeg-turbo development headers and library. On Ubuntu, install `build-essential` and `libjpeg-dev`. The fixture checker reads the original 2048 checkout and verifies the bytes of all mounted game files and 36 organizer SDK files. [Original 2048 revision](https://github.com/gabrielecirulli/2048/tree/478b6ec346e3787f589e4af751378d06ded4cbbc) · [Organizer's public kit](https://www.kaggle.com/competitions/generalist-gaming-agent/data) · [Fixture identity and written rules](fixture.json)

```sh
python check.py --check
python check.py --study recovery --check
python verify_study.py
python compare.py --check
python prepare.py /path/to/2048 /path/to/generalist-gaming-agent.zip /tmp/merge-kit
```

Both live games used public practice date 2026-12-21, the same 840 × 850 viewport and the original CSS. The organizer supplied an observation every four frames at 20 Hz and kept its regular input and acknowledgement rules. The score comes from the game's two printed counters. The script accepts a reading only when SCORE and BEST can be read independently and agree. It read all nine reserved examples correctly. The local gateway supplied no official numeric score. [Counter reader](score.py) · [Reserved score strips](score-strips/held-out.json) · [Original gateway return](gga_run_details.json)

To rerun the installed player, materialize its original notebook, unpack the measured practice recorder beside it and start a new output directory. Use `recovery` in place of `installed` for the grid repair, or `trial` for the separate tile cache. Rebuilds verify the complete notebook hash. The recorder includes its file checksums.

Both trials passed 410 contestant tests with the six native libraries built, plus two focused tests each. The initial source-only cache test had one failure and one skip because the libraries had not been built. I also rebuilt the recorder from the published files and it received all 29 turns in a fresh six-second game. [Build and smoke-test results](build-checks.json)

```sh
python -c 'from benchmark import materialize; from pathlib import Path; materialize("installed", Path("/tmp/merge-player"))'
tar -xJf practice-recorder.tar.xz -C /tmp/merge-player
python ../unfamiliar-paddle/play.py /tmp/merge-player /tmp/merge-kit /tmp/merge-player/notebook.ipynb /tmp/merge-game grid-a --day 2026-12-21 --minutes 6
```

The original input archives include the decision JPEGs, intervening frames, timestamps, held controls, replies, acknowledgements and organizer output. Download them to this directory and extract them into separate empty folders. The CPU replay runs the two frozen notebooks on the recorded inputs and checks each returned action against the game log. [Download the original game records](https://github.com/lucronn/sdcp/releases/tag/animated-2048-practice)

```sh
mkdir /tmp/merge-control /tmp/merge-repaired
tar -xzf animated-2048-pictures.tar.gz -C /tmp/merge-control
tar -xzf recovered-2048-pictures.tar.gz -C /tmp/merge-repaired
python check.py --run /tmp/merge-control --modules /tmp/merge-player --check
python benchmark.py /tmp/merge-control /tmp/merge-kit
python movie.py animated-2048-pictures.tar.gz recovered-2048-pictures.tar.gz /tmp/grid-recovery.mp4
```
