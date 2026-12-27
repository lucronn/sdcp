# The missing square

For one frame the game forgot to draw a square. SDCP forgot about it for considerably longer. I taught the player to remember where the square landed, then check that the next picture agrees. On all six new boards, the first time the two players chose differently, the trial saw the whole next piece in **0.25 seconds**. The current player waited **1.60 seconds**.

[Watch the 28-second comparison](https://lucronn.github.io/sdcp/#replay-ce27dceed0e1b19c) · [Check the film timings](film.json) · [See all seven pairs](results.json) · [Issue 343](https://github.com/lucronn/sdcp/issues/343)

## What the final picture missed

| Game clock | Picture |
| ---: | --- |
| 19.00 s | The yellow square is one row off the floor. |
| 19.15 s | All four cells have reached the bottom. |
| 19.20 s | The game draws the old 12-cell pile alone. Both players wait. |
| 19.25 s | The square reappears with three cells of the next piece at the top. |
| 19.40 s | The trial confirms the new pile and presses Down once. The selected player waits. |
| 19.65 s | The trial sees all four cells. |
| 21.00 s | The selected player sees all four. |

After a successful Down press, if the latest picture shows just the old pile, the player checks the preceding picture. The piece must have moved down one row and come to rest on the floor or another piece. The player accounts for any cleared rows and remembers the remaining cells for one decision.

If the next picture confirms the entire pile and only two or three cells of the new piece are visible at the top, the player can tap Down once. The cells must touch, have the same color and have room below. The controls must be idle and the previous wait acknowledged. The player still needs all four cells to steer or rotate. [Player patch](landing.patch) · [Boundary tests](test_landing_frame.py)

On five archived games, the trial changed **15 of 4,495 decisions**. All were waits. Each time the original player saw the full shape 1.6 seconds later. Those waits came to 24 seconds. To measure how much of that time the new player could save, I ran fresh games. The affected landings included 12 ordinary placements, two single clears and one double clear. [Historical checks](history.json) · [Selected replay](controls/old-selected.json) · [Trial replay](controls/old-trial.json)

## Seven live pairs

I repeated board I and played six fresh boards on Ubuntu. The row counts link to the original game recordings. Time runs from the first changed decision to the first full view of that same piece, measured every 50 milliseconds. The final column counts placed pieces over three minutes when the last pile was readable.

| Board | Current rows | Trial rows | Seconds to see the piece, current → trial | Pieces placed, current → trial |
| --- | ---: | ---: | ---: | ---: |
| I (repeat) | [10](i-selected.tar.xz) | [11](i-trial.tar.xz) | 1.60 → 0.25 | 34 → 35 |
| L | [9](l-selected.tar.xz) | [9](l-trial.tar.xz) | 1.60 → 0.25 | 33 → 35 |
| M | [12](m-selected.tar.xz) | [12](m-trial.tar.xz) | 1.60 → 0.25 | 33 → 33 |
| N | [12](n-selected.tar.xz) | [12](n-trial.tar.xz) | 1.60 → 0.25 | 34 → 34 |
| O | [12](o-selected.tar.xz) | [12](o-trial.tar.xz) | 1.60 → 0.25 | 34 → 34 |
| P | [10](p-selected.tar.xz) | [11](p-trial.tar.xz) | 1.60 → 0.25 | 32 → 33 |
| Q | [11](q-selected.tar.xz) | [11](q-trial.tar.xz) | 1.60 → 0.25 | 34 → 35 |

Across the six new boards, each player had 18 minutes. The trial placed **204 pieces** versus **200** and cleared **67 rows** versus **66**. Board P accounted for the extra row. The other five tied. Both players finished every game. On the repeat board, the trial cleared 11 rows to the original’s 10.

All 28 new Down taps produced a full view after 0.25 seconds. I compared time saved only at the first changed decision in each pair, when the two players had received identical pictures and made identical earlier moves. Later decisions could lead to different piles.

The organizer reported a null raw score and wrote 0.0 in every practice output file. I counted rows from the pictures and checked each clear against the exact cells left after the pile shifted. Each player received four pictures per decision. The final decision has no later packet for an individual receipt. [Pre-game conditions](https://github.com/lucronn/sdcp/blob/b834f64181e478ba41a76216c7b9ffd3f91433d5/benchmarks/falling-blocks/landing-frame/protocol.md) · [Ubuntu recordings and test hashes](run.json) · [First runs](https://github.com/lucronn/sdcp/actions/runs/52170506356)

## Replay checks

I added the change to the development player. It passed 1,090 tests and reproduced all 6,293 decisions from the seven trial games. The [current contest notebook](../cleared-entry/selection.json) has a separate qualification process. [Development build](development.json) · [Development replay](installed-replay.json)

Each Ubuntu job rebuilt the trial and passed 1,096 tests. Across the 14 games, the two installed notebooks reproduced 12,586 replies from 50,344 pictures. All 12,572 observable input receipts checked out. The trial also matched 24,700 decisions in other games and 897 on another block layout.

[Trial replies](controls/live-trial.json) · [Selected replies](controls/live-selected.json) · [Control counts](regression.json) · [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/landing-frame)

Use a full checkout, Python 3.12, a C++17 compiler, JPEG headers, FFmpeg for the film and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run these checks from this directory. They verify the cameras, reports and comparison independently of a live game.

```sh
python history.py | cmp - history.json
python results.py --check
python regression.py controls --check
python film.py /tmp/the-missing-square.mp4
```

To rebuild both players, choose an empty folder and run the commands below. The [Ubuntu workflow](../../../.github/workflows/practice-landing-frame.yml) also installs Chromium for fresh games. A new live pair uses `python pair_games.py /tmp/another-pair i`.

```sh
python -B - <<'PY'
from pathlib import Path
from runpy import run_path
from pair_games import prepare, read

root = Path("/tmp/landing-replay")
evidence = root / "evidence"
evidence.mkdir(parents=True)
prepare(root, evidence, read(Path("protocol.json")))
run_path("../../four-in-a-row/build.py")["install_helpers"](root / "selected")
PY
root=/tmp/landing-replay
python -B replay_games.py "$root/selected/source" "$root/selected/kit" selected | cmp - controls/live-selected.json
python -B replay_games.py "$root/trial/installed" "$root/selected/kit" trial | cmp - controls/live-trial.json
```

Add `--archived` to either replay command to check the previous games against its corresponding `old-` file. The separate [control procedure](../cleared-entry/qualification.md#replay-the-checks) uses the same racing, mixed, instructions and maze cameras. The second layout uses [three alternate courts](../early-reveal/nested.py).
