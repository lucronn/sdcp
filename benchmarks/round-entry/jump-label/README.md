# The second Space

The earlier player pressed Space, started the game and watched a hare hit crates for 30 seconds. The updated one cleared **13**. My practice judge stops at eight. The score went from **0/8 to 8/8**.

[Watch the narrated replay](../../../media/practice-demos/second-space/the-second-space.mp4) · [Results](summary.json) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8199417334) · [The 114-game comparison](../tour/)

## What changed

Frostbound gives two jobs to one key. “Press Space to run, then tap Space to jump” becomes “Space to jump.” The same word is still near the bottom, and the number of cleared crates sits on the same line. Revision 24 needed stronger evidence that the opening had ended. It sent a single press and waited 148 times.

I added a check for the second use of the key. SDCP compares the ink with the first copy on the same line, even if a blurry edge hid one copy from the first pass. It looks for a short jump instruction beside the key. It then checks for a successful first press, a released key, motion and the same compact instruction in the first and last pictures of the next playable turn. A moving menu or a conflicting instruction still keeps it waiting.

The contest SDK supplies four images per turn, a description of the controls and the last action receipt. The player gets the game through those observations. The score reader runs separately. [Player change](jump.patch) · [Measured boxes and decisions](sight.json) · [Tests with missing and conflicting evidence](transition.json)

## The first jump

| Game time | What the pictures and commands show |
|---|---|
| 0.20 s | Both players press Space. The opening line contains two copies of the key. |
| 0.40 s | The game acknowledges the press. |
| 0.45 s | The title disappears. The reminder and a moving crate appear. |
| 0.60 s | The key is up. The new player can start tracking the crate. |
| 0.80 s | The gap has shrunk from 114 pixels to 92 in the 384-pixel view. |
| 1.00 s | 70 pixels remain. |
| 1.20 s | 49 pixels remain. At 109 pixels a second, that leaves about 0.45 seconds. Revision 25 queues a jump. Revision 24 waits. |
| 1.40 s | The next observation confirms the game accepted the command. |
| 1.50 s | The two-frame delay ends and the two-frame Space press begins. |
| 2.15 s | The first white scoring square lights up and the game shows one crate cleared. |

The jump planner was already there. Once it can see the moving game, it estimates when the crate will reach the hare. It allows one fifth of a second for the next four-frame turn and leaves time to get off the ground. Here that gives it two frames to wait before pressing Space. [Recompute the measurements](sight.py) · [Commands, timings and confirmations](runners/meaning/result.json)

The live reply at 1.20 seconds took **4.793 ms**. The first point came at 2.15 seconds. The eighth came at 18.25 seconds. The final observation shows [13 cleared](../meaning/rematch/runner-596.jpg). That picture was byte-for-byte identical to one in an earlier run.

## How often did it work?

I froze the new notebook and the pass criteria on [issue #399](https://github.com/lucronn/sdcp/issues/399#issuecomment-8199417334). Its comment number, 8199417334, supplied the random seed. The 24 cases move the two lines independently and use JPEG quality 55, 67, 79 or 91. A success needs the opening press at frame 4, the handoff at frame 12 and a jump request at frame 24.

| Test | [Revision 24](prior.json) | [Revision 25](new.json) |
|---|---:|---:|
| Started the 24 altered games | 24 | 24 |
| Asked to jump at the right time | 0 | 24 |
| Advanced on a stale or conflicting instruction, out of 96 | 0 | 0 |

For each layout I also kept the menu, replaced the jump word, added an instruction or showed the new label on only part of the turn. Both players started all 96 times. Both withheld further action. I also checked 13 cases including refused, pending, held, missing and stale inputs and verified the next episode could start cleanly. During development the final candidate had passed 46 of 48 altered layouts with zero advances on 192 controls. [Case generator](check_jump.py) · [Registration](registration.json)

### All 19 runners

The two players scored **125/152 and 133/152**. Their decisions were identical in 18 games. In Frostbound they saw the same first 24 pictures. At frame 24 revision 24 waited and revision 25 asked to jump. An older version, revision 4, had already cleared the game. It held the jump key for eight frames on the first crate. The current player taps it for two. This fixes a regression.

I ran Frostbound again from frame zero in the practice SDK and checked each player on every runner. That's 2,831 matched decisions apiece, 149 per game. The slowest live reply on the credited recordings was 85.08 ms. The slowest replay reply was 99.679 ms. Both met the 200 ms deadline. All 19 are familiar practice games. Revision 25 is a local candidate. [Runner results](runners/) · [How the comparison works](runners.py)

The new run needed six new records. All 589 distinct images matched existing archive images. I packed the complete recording once in memory to check the difference. It took 7,142,040 bytes. The [new archive](runners/meaning/r25.tar.xz) takes **44,728 bytes** and restores the same files.

### Release checks

Two independent builds produced the [same notebook](build.json). Only `agent.py` changed. All 34 modules installed cleanly and replaced stale copies. The serialized upload takes 711,192 bytes. The packaged player passed 1,112 installed tests, 230 regression tests and 707 focused tests. It matched 6,109 actions from 41 earlier recordings, 447 puzzle moves and 596 live starter turns across four games. [Restore](restore.json) · [Upload](serialization.json) · [Earlier games](history.json) · [Puzzle moves](retention.json) · [Starter games](stock-comparison.json)

## Rebuild and verify

From this folder use Python 3.12, Pillow 13, Git and the [practice environment](../README.md#rebuild-and-replay). This first command recounts the published results, including the release checks and every jump control.

```sh
python -I -B verify.py | cmp summary.json -
```

Follow the [114-game instructions](../tour/README.md#reproduce-the-results) first. Use the same `OUT`, `RUNS` and `PARENT`. The commands below build revision 25, test both clean and stale notebook installs, recover the earlier camera and compare each altered caption again. They also start the SDK players, regrade the stored games and match all 149 moves per runner. Current replay times can vary.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
R19="$OUT/r19/sdcp-contest.ipynb"
R24="$OUT/r24/sdcp-contest.ipynb"
R25="$OUT/r25/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r25"
cmp build.json "$OUT/r25/build.json"
python -I -B restore.py ../.. "$SOURCE" "$OUT/r25" "$R24" > "$OUT/restore25.json"
cmp restore.json "$OUT/restore25.json"
python -I -B sight.py "$OUT/r25/modules" "$KIT" ../.. > "$OUT/sight.json"
cmp sight.json "$OUT/sight.json"
python -I -B - "$OUT" <<'PY'
from pathlib import Path
from runpy import run_path
import sys
scratch = Path(sys.argv[1]).resolve() / "camera"
scratch.mkdir()
run_path("sight.py")["original"](Path("../..").resolve(), scratch)
PY
CAMERA="$OUT/camera/pairs/runner-trial"
seed=8199417334
python -I -B check_jump.py "$OUT/r25/modules" "$KIT" ../.. "$CAMERA" > "$OUT/transition.json"
cmp transition.json "$OUT/transition.json"
python -I -B check_jump.py "$OUT/r24/modules" "$KIT" ../.. "$CAMERA" --seed "$seed" > "$OUT/prior.json"
python -I -B check_jump.py "$OUT/r25/modules" "$KIT" ../.. "$CAMERA" --seed "$seed" > "$OUT/new.json"
cmp prior.json "$OUT/prior.json"
cmp new.json "$OUT/new.json"
python -I -B runners.py verify . "$R25" ../.. "$KIT" "$SOURCE" "$R19" "$R24" ../tour/registration.json .
)
```

For the single affected game append `--sets meaning` to the last command.
