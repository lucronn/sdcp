# One picture late

The earlier player could see that the game had accepted a key. It gave up on seeing the result one picture too soon. Remembering the last press through one wait gave the trial **ten more pieces and three more rows** over six new games. On one board it still waited 28.6 seconds for a bar to fall.

[Watch the 28-second comparison](https://lucronn.github.io/sdcp/#replay-47abd9fb14c04484) · [Film frames](film.json) · [First attempts](https://github.com/lucronn/sdcp/actions/runs/52174478625) · [Issue 344](https://github.com/lucronn/sdcp/issues/344)

## What happens on the red piece

The game supplies four pictures every 200 milliseconds. At frame 48 the red piece is on the left wall. The player presses Down. The game accepts the press and sends four pictures identical to the last one. Both players wait at 52. The first visible movement arrives at 53, just 50 milliseconds later.

The trial remembers the shape, column and pile for one wait. At 56 it checks the next four pictures. All show that exact shape one row lower. The controls are idle, the current plan calls for Down and the piece has six rows of clear space. The trial can send two taps with a release between them. Another duplicate, a changed pile, a missed receipt or an interrupted clock expires the opportunity. [Patch](delayed.patch) · [Tests](test_delayed_drop.py)

Both games show the piece on row 10 at frame 60. Gravity has already moved it. In the next four pictures, the earlier player drops one row at frame 61. The trial drops one at 62 and another at 64. The next piece appears at **4.65 seconds** in the trial and **4.80 seconds** in the earlier game.

## Results on the game clock

I used the [previous practice release](https://github.com/lucronn/sdcp/releases/tag/landing-frame) as the comparison. Its files carry the label `selected`. L repeats the earlier game. R through W are six new seeds. Each row count links to the camera, commands and organizer output for one three-minute game.

| Board | Earlier rows | Trial rows | Pieces placed, earlier → trial | First different decision | Two visible steps against one |
| --- | ---: | ---: | ---: | ---: | --- |
| L (repeat) | [9](l-selected.tar.xz) | [10](l-trial.tar.xz) | 35 → 38 | 56 | Yes |
| R | [10](r-selected.tar.xz) | [11](r-trial.tar.xz) | 33 → 36 | 56 | Yes |
| S | [10](s-selected.tar.xz) | [12](s-trial.tar.xz) | 34 → 37 | 188 | Yes |
| T | [9](t-selected.tar.xz) | [12](t-trial.tar.xz) | 34 → 37 | 112 | Yes |
| U | [12](u-selected.tar.xz) | [6](u-trial.tar.xz) | 34 → 31 | 116 | Yes |
| V | [8](v-selected.tar.xz) | [11](v-trial.tar.xz) | 32 → 35 | 116 | Yes |
| W | [13](w-selected.tar.xz) | [13](w-trial.tar.xz) | 35 → 36 | 212 | Yes |

On the six fresh boards the player placed **212 pieces versus 202** and cleared **65 rows versus 62**. It cleared more rows on four boards, tied on W and lost six rows on U. Every game ran for 180 seconds.

I also compared the occupied cells after each placement. On R, S, T, V and W the players built identical piles through the earlier player's final placement, 168 matches in all. The trial reached that last matching pile **11.0, 15.6, 13.2, 15.4 and 4.0 seconds earlier**, respectively. [Placement times](placements.json)

### Where U went wrong

The first 15 placements matched. At frame 1536 the new bar appeared and four cells that had just landed disappeared for one frame. The trial pressed Left. All four cells came back at 1537. The next eight pictures match the earlier game exactly, and both Left presses succeeded. At the next decision the earlier player pressed Left again. The trial waited **143 turns**, or **28.6 seconds**. Its bar landed one column farther right and two rows higher. [Check the pictures and inputs](placements.py)

The organizer returns a null score for this game and writes 0.0 to its output file. I counted rows by matching the landing to the pile after each clear. The piece count uses the cells in the final pile plus ten per removed row, divided by four. [Conditions registered before play](https://github.com/lucronn/sdcp/blob/fa47a427407e0d108a296f417336f52a0163f74e/benchmarks/falling-blocks/delayed-drop/protocol.md) · [Measurements](results.json) · [First-attempt archives and hashes](run.json)

## What the recordings establish

I checked the first different decision on each board against the pictures from both games. The players must have identical pictures through the frame immediately before the new key program runs. The reader checks the scheduled keys and the visible position every 50 milliseconds. It requires a single step on the earlier player and two distinct single-row advances on the trial. Extra motion from gravity can make a result ambiguous. [Measurement code](measure_drop.py)

Across all seven trial games the new rule fired 422 times. The camera showed the expected two steps 387 times. In 32 cases the movement differed from the requested timing, and the clock ended before the last pictures in three cases.

Both rebuilt notebooks reproduced a combined 12,586 replies from 50,344 pictures. All 12,572 observable receipts checked out. The final command in each game has no later packet.

The earlier notebook reproduced 6,293 decisions across seven previous games. The trial asked for 462 new pairs on those pictures. The reader verified the prior press, repeated picture, wait, visible movement and clearance for every one. Across the replay, 719 replies differed in total. After a changed command the camera still shows the earlier player's game, so I measured the effect in fresh runs. [Historical checks](history.json) · [Earlier notebook](controls/old-selected.json) · [Trial notebook](controls/old-trial.json)

The installed trial passed 1,106 tests, matched all 24,700 control decisions from other games and matched 897 decisions on another block layout. I added the change to the development player. Its 1,100 tests passed and it repeated all 6,293 trial decisions. Kaggle selection is a separate step. [Build](development.json) · [Development replay](installed-replay.json) · [Other games](regression.json) · [Earlier replies](controls/live-selected.json) · [Trial replies](controls/live-trial.json) · [Practice download](https://github.com/lucronn/sdcp/releases/tag/delayed-drop)

## Replay the checks

Use a full checkout, Python 3.12, a C++17 compiler, JPEG headers, FFmpeg for the film and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run these checks from this directory. They verify the cameras, reports and comparison independently of a live game.

```sh
python history.py --check
python results.py --check
python placements.py --check
python regression.py controls --check
python film.py /tmp/one-picture-late.mp4
```

To rebuild both players, choose an empty folder and run the commands below. The [Ubuntu workflow](../../../.github/workflows/practice-delayed-drop.yml) also installs Chromium for fresh games. A new live pair uses `python pair_games.py /tmp/another-pair l`.

```sh
python -B - <<'PY'
from pathlib import Path
from runpy import run_path
from pair_games import prepare, read

root = Path("/tmp/delayed-replay")
evidence = root / "evidence"
evidence.mkdir(parents=True)
prepare(root, evidence, read(Path("protocol.json")))
run_path("../../four-in-a-row/build.py")["install_helpers"](root / "selected")
PY
root=/tmp/delayed-replay
python -B replay_games.py "$root/selected/source" "$root/selected/kit" selected | cmp - controls/live-selected.json
python -B replay_games.py "$root/trial/installed" "$root/selected/kit" trial | cmp - controls/live-trial.json
```

Add `--archived` to either replay command to check the previous games against its corresponding `old-` file. The separate [control procedure](../cleared-entry/qualification.md#replay-the-checks) uses the same racing, mixed, instructions and maze cameras. The second layout uses [three alternate courts](../early-reveal/nested.py).
