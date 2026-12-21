# A full-length 2048 comparison

Both players chose the same **1,114 arrows** and finished with **22,044 points**. The player that could move during an animation won **6.80 seconds earlier**. On 34 turns it could already pick the same arrow for every square where the next tile might appear. All 34 early arrows were acknowledged, and the pictures after each one showed both legal moves. [Watch both games side by side](full-board.mp4) · [Watch the two winning moves](two-winning-moves.mp4) · [Early arrows and subsequent boards](early/outcomes.json)

| On the same starting board | Wait for a settled grid | Move during an animation when every option agrees |
| --- | ---: | ---: |
| Score at six minutes | 11,420 | 11,440 |
| Winning Down arrow | 9:53.40 | 9:46.60 |
| Win message starts fading in | 9:54.95 | 9:48.15 |
| Win lettering confirmed | 9:55.05 | 9:48.25 |
| Final score | 22,044 | 22,044 |
| Scheduled turns answered | 3,599 / 3,599 | 3,599 / 3,599 |

At the six-minute checkpoint the grid player's floating **+64** partly covered SCORE. BEST showed **11,420**. The preceding picture showed **11,356** in both boxes, and the acknowledged Down arrow merged tiles worth 64 points. Both counters showed 11,420 on the next turn. The early player's screen showed **11,440** in both boxes. [Grid player at six minutes](recovery/evidence/7196.jpg) · [Early player at six minutes](early/evidence/7196.jpg) · [Complete comparison](comparison.json)

[Grid player's final screen](recovery/finish.jpg) · [Early player's final screen](early/finish.jpg)

The early player passed the registered conditions and I installed it on my Mac. Both full game replays reproduced all **3,599** original decisions. Median time to answer the organizer was **11.27 ms** for the early player and **10.66 ms** for the grid player. The time saved in the game came from sending the same arrows earlier. [Mac selection](selection.json) · [Source tests](source-tests.json) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/animated-2048-full-board/sdcp-contest.ipynb)

## What counted

I froze both notebooks before either one saw this board. The practice date and explicit seed salt were both `2026-12-24`. The early-arrow trial went first, followed by the installed grid-recovery player on the same Mac. Both had the same 840 × 850 original game, animations and twelve-minute clock. The gateway offered a turn every 200 ms and recorded a picture every 50 ms. [Registered test](https://github.com/lucronn/sdcp/issues/70#issuecomment-7903038288)

I kept the six-minute checkpoint from the previous comparison and let each game run for another six minutes. I read the printed score boxes and looked for “You win!” and “Game over!” in the original pictures. I confirmed the letters on two consecutive pictures. Where the letters faded in over stationary tiles, I also timed the first changed picture in a sequence getting steadily closer to the final lettering. The camera took a picture every 0.05 seconds. [Early-player pictures and timestamps](early/pictured.json) · [Grid-player pictures and timestamps](recovery/pictured.json)

I tested the lettering check on eight earlier terminal screens. It read all eight correctly with each test screen excluded from its reference set. It found no terminal caption in any of the 6,509 distinct pictures from the previous grid-recovery game. [Caption check](banner.py)

The player received anonymous pictures, control descriptions and normal organizer replies. It never received the score or banner readings used to grade the runs. The public game kit supplied no official numeric score for this external practice game.

## Four public games

I also ran both frozen notebooks through the four games supplied with the public organizer. Each game got 30 seconds on the Mac. Both notebooks answered **596 of 596 turns**. On all 596, the original JPEG, chosen control and every control parameter matched. Neither player had a dropped or rejected input. [Registered test](https://github.com/lucronn/sdcp/issues/70#issuecomment-7903078531) · [Per-game results](public-roster.json)

| Public game | Outcome for both players | Matching turns |
| --- | --- | ---: |
| Off Line | 169 points | 149 / 149 |
| Blarglike | 20 points | 149 / 149 |
| Cavebots | At least 29 seconds of survival | 149 / 149 |
| Asteroid Capitalist | $540 | 149 / 149 |

These are readings from local practice. The organizer supplied no official numeric score for these runs. [Kit identity](public-kit.json) · [Grid-player records](recovery-roster.json.gz) · [Early-player records](early-roster.json.gz)

## Reproduce the results

The [release](https://github.com/lucronn/sdcp/releases/tag/animated-2048-full-board) contains the original practice picture streams, input histories and organizer receipts for each player, along with the selected contestant notebook. Each game archive can be extracted on its own.

Use the [original game, organizer and measured recorder](../../README.md) and the [frozen early-player build](../README.md). From `benchmarks/animated-number-merge`, rebuild both frozen players and unpack their recorder.

```sh
python -c 'from pathlib import Path; from benchmark import materialize; materialize("recovery", Path("/tmp/grid-player"))'
python early-turns/frozen.py /tmp/early-player
for dir in /tmp/grid-player /tmp/early-player; do
  tar -xJf practice-recorder.tar.xz -C "$dir"
  (cd "$dir" && shasum -a 256 -c recorder.sha256)
done
python ../unfamiliar-paddle/play.py /tmp/early-player /tmp/merge-kit /tmp/early-player/notebook.ipynb /tmp/new-early grid-a --day 2026-12-24 --seed-salt 2026-12-24 --minutes 12
python ../unfamiliar-paddle/play.py /tmp/grid-player /tmp/merge-kit /tmp/grid-player/notebook.ipynb /tmp/new-grid grid-a --day 2026-12-24 --seed-salt 2026-12-24 --minutes 12
```

To check the published run, extract the early archive into `/tmp/early-game` and the grid archive into `/tmp/grid-game`. From this directory the following commands verify the compact records, reread all original pictures, replay the trial’s decisions and rebuild the film.

```sh
python banner.py
python qualify.py --check
python winning_move.py --check
python roster.py --check
python ../check_archive.py early full-board-early.tar.gz
python ../check_archive.py recovery full-board-recovery.tar.gz
python pictures.py /tmp/early-game /tmp/fresh-pictures --boards early/boards.jsonl.gz > /tmp/early-pictured.json
diff -u early/pictured.json /tmp/early-pictured.json
python ../trace.py /tmp/early-game /tmp/merge-kit /tmp/early-player early > /tmp/early-arrows.json
diff -u early/early-arrows.json /tmp/early-arrows.json
python ../outcomes.py /tmp/early-game early /tmp/grid-player > /tmp/pictured-outcomes.json
diff -u early/outcomes.json /tmp/pictured-outcomes.json
python film.py full-board-recovery.tar.gz full-board-early.tar.gz /tmp/full-board.mp4
```
