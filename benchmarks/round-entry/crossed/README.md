# One new capture and four games stuck at zero

Revision 13 scored in **two of six unfamiliar games**, up from one for revision 12 and zero for #389. The additional point came from a legal disc capture. The player then spent the rest of the round admiring it. On familiar games it scored in all six.

[Six unfamiliar games](../../../media/practice-demos/crossed-screens/fresh.mp4) · [Six rematches](../../../media/practice-demos/crossed-screens/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8186776836) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8186827361) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows entry and first point in seconds, then score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 12 | Revision 13 |
| --- | --- | --- | --- |
| Quillrush | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Parcel Pool | idle | 0.45 / – / 0 | 0.45 / – / 0 |
| Jelly Census | idle | idle | idle |
| Solstice | – / – / 0 | idle | idle |
| Ink & Pearl | 0.45 / – / 0 | idle | 0.45 / 0.95 / 1 |
| Amber Basin | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

The only lead over revision 12 came in Ink & Pearl. In the other five games both players sent the same 745 decisions and received the same 2,980 pictures. They won one minefield point apiece. Four ties were at zero.

- **Quillrush.** The player started but never jumped. The word Space stayed in nearly the same place after the title vanished. The check meant to prevent a second start blocked all 147 decisions after the first acknowledgment. [Title](fresh/runner-4.jpg) · [Approaching obstacle](fresh/runner-36.jpg)
- **Parcel Pool.** It pressed Space and made zero drags. It found the red ball and blue square in the instructions but rejected the sentence that explained scoring and relocation together. A second problem appeared in the picture. The key reader mistook a word in the footer for Space. [Last frame](fresh/drag-596.jpg)
- **Jelly Census.** It located the Play triangle near (320, 253) but rejected the instruction to dive in. The player skipped every turn. [Last frame](fresh/aim-596.jpg)
- **Solstice.** The player could read Enter. It missed that the moon was the computer’s side, so an instruction to wait after placing a disc stopped the game from starting. [Last frame](fresh/columns-596.jpg)
- **Ink & Pearl.** It made one legal capture and stopped after white replied. Four gold dots still marked legal moves. [Last frame](fresh/discs-596.jpg)
- **Amber Basin.** It revealed one safe corner. That clue alone left the location of the neighboring mine uncertain. [Last frame](fresh/field-596.jpg)

I verified 2,682 decisions, 10,728 pictures and 2,664 receipts on the first attempts. Every camera agreed up to the first different input. The slowest reply from revision 13 was 63.680 ms, within the 200 ms limit. All 18 runs were valid on the first attempt.

My target was to score in at least four new games, beat revision 12 at least once and lose none. I got one win and five ties. Against the submitted build #389, I got two wins and four ties. I missed the four-game target.

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across the thirteen rounds the 78 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 12](fresh/reference-replay.json) · [Replay revision 13](fresh/trial-replay.json)

## Same pictures, different instructions

I kept the opening pictures fixed and tried 48 independently written instructions. Revision 13 kept all 13 starts that revision 12 understood and gained one. The extra start came from a runner where the directions described how to start in the goal and how to jump in the controls. All three players waited on all 24 instructions that required it. I checked 624 pairs of instructions across 13 rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 1 | 1 | 0 |
| [Revision 12](reference-openings.json) | 1 | 2 | 3 | 2 | 3 | 2 |
| [Revision 13](trial-openings.json) | 2 | 2 | 3 | 2 | 3 | 2 |

## Six rematches

I used [the previous games](../launch/) to develop the player. The comparison reuses the registered #389 and revision 12 runs. Revision 13 scored in all six, beat revision 12 in four and tied in two. It beat #389 in all six. Its slowest reply took 54.378 ms.

| Game | #389 | Revision 12 | Revision 13 |
| --- | --- | --- | --- |
| Saltwind | 0.45 / – / 0 | 0.45 / 2.70 / 8 | 0.45 / 2.70 / 8 |
| Parcel Loom | idle | idle | 0.45 / 1.85 / 8 |
| Beacon Drift | idle | idle | 0.55 / 1.15 / 8 |
| Saffron Four | idle | idle | 0.45 / 1.20 / 6 |
| Copper Moon | 0.45 / – / 0 | idle | 0.45 / 0.95 / 8 |
| Sonar Shelf | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

The game counters keep going after the comparison reaches eight. The last pictures show [nine hurdles cleared](rematch/runner-596.jpg), [22 deliveries](rematch/drag-596.jpg) and [65 beacons](rematch/aim-596.jpg). In Saffron Four the player won with its sixth disc, then stopped at the empty board. [Winning move](rematch/columns-184.jpg) · [Last frame](rematch/columns-596.jpg)

In Copper Moon the camera caught a 39–15 lead with white still to play. Sonar Shelf exposed a limit. Once it saw a single corner clue, the player waited the rest of the round. [Copper Moon](rematch/discs-596.jpg) · [Sonar Shelf](rematch/field-596.jpg)

[Scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Replay](rematch/trial-replay.json) · [Rematch film receipt](rematch.json) · [First attempt film receipt](fresh.json)

## Changing the picture and the instructions separately

I took 24 earlier start instructions and 24 reasons to wait, then tried each on four sets of recorded screens. Both players received the same 216 requests, including the 24 original instruction and screen pairs. Each request went to a fresh player. These were development examples.

| On earlier screens | Revision 12 | Revision 13 |
| --- | ---: | ---: |
| Original starts | 20/24 | 24/24 |
| Reworded starts | 65/96 | 96/96 |
| False launches | 0/96 | 0/96 |

[Screen test](cross.py) · [Revision 12](reference-cross.json) · [Revision 13](trial-cross.json)

Starting Saltwind and clearing its first hurdle both use Space. I replayed the opening with 48 earlier descriptions of that one control. The player had to match all 13 actions up to the first visible point. I stopped each replay at the first different action.

Revision 12 missed four starts and skipped 17 jumps. Revision 13 started and jumped every time. Exact matches rose from **5 to 26 of 48**. The remaining 22 jumps started on time but held Space for eight frames instead of two. The recording only shows what happened with the two-frame tap.

[Replay method](follow.py) · [Revision 12](reference-follow.json) · [Revision 13](trial-follow.json)

## What failed during development

One early build took two unsupported shots and waited on an active board. The next fixed those cases but lost five runner and six disc replays. I kept the normal jump duration when the player only knows the key. I also let it accept a verified legal flip without waiting for another identical frame. That restored all 11 replays.

I corrected the screen reader’s check for camera timestamps in seconds. On the first attempt to render the rematch, the renderer caught a notebook hash from an earlier build. I checked the hash against the registration and rendered the same games using the registered build.

[Runner tests](test_runner.py) · [Delivery tests](test_drag.py) · [Aiming tests](test_aim.py) · [Board tests](test_board.py)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the twelfth revision, rebuilt below. Run from this folder. The [patch](crossed.patch) applies to the twelfth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,137,504 bytes. The offline upload measured 1,029,791 bytes, leaving 18,785 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 439 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The twelve earlier prompt sets are development data. It got 282/288 correct starts on those and held back on all 288 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 12. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../launch/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../launch/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../launch/prepare.py new ../.. ../launch/build.json "$out/twelfth"
python -I -B "$out/twelfth/archive.py" unpack ../launch/fresh/cameras "$out/twelfth"
cp ../launch/fresh/registration.json "$out/twelfth/"
for test_name in board runner aim drag
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/twelfth" "$out/crossed-$test_name-tests.json"
    cmp "crossed-$test_name-tests.json" "$out/crossed-$test_name-tests.json"
done
for role in ranked reference trial
do
    case "$role" in
        ranked) player_book="$RANKED" ;;
        reference) player_book="$reference" ;;
        trial) player_book="$book" ;;
    esac
    python -I -B ../openings.py ../.. "$KIT" "$player_book" prompts "$out/$role-openings.json"
    python -I -B - "$role-openings.json" "$out/$role-openings.json" <<'PY'
import json, sys
from pathlib import Path

def untimed(row):
    row.pop("ms", None)
    return row

before, after = [json.loads(Path(p).read_bytes(), object_hook=untimed) for p in sys.argv[1:]]
assert before == after
PY
done
for role in reference trial
do
    if [ "$role" = reference ]
    then
        player_book="$reference"
    else
        player_book="$book"
    fi
    python -I -B cross.py ../.. "$KIT" "$player_book" ../launch/prompts "$out/$role-cross.json"
    cmp "$role-cross.json" "$out/$role-cross.json"
    python -I -B follow.py ../.. "$KIT" "$player_book" "$out/twelfth" "$out/$role-follow.json"
    cmp "$role-follow.json" "$out/$role-follow.json"
done
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=29592b8365266ebcd6be90358835aa0d92f5b8619ad03dbfa747b498097777a3
        folder=rematch
    else
        pin=bcfe438d92c66ad17291c467b42059f74a0ae6349ee6bac320c2382497b9e4af
        folder=fresh
    fi
    python -I -B prepare.py "$series" ../.. build.json "$lab"
    python -I -B "$lab/archive.py" unpack "$folder/cameras" "$lab"
    cp "$folder/registration.json" "$lab/"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
    python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
    cmp "$folder/controls.json" "$lab/controls.json"
    cmp "$folder/results.json" "$lab/results.json"
    for role in ranked reference trial
    do
        case "$role" in
            ranked) player_book="$RANKED" ;;
            reference) player_book="$reference" ;;
            trial) player_book="$book" ;;
        esac
        python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$player_book" "$lab/$role-replay.json" --registration "$pin"
        python -I -B - "$folder/$role-replay.json" "$lab/$role-replay.json" <<'PY'
import json, sys
from pathlib import Path
before, after = [json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
for report in (before, after):
    report.pop("native")
assert before == after
PY
    done
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$folder.mp4" --series "$series" --registration "$pin" > "$out/$folder.json"
    cmp "../../../media/practice-demos/crossed-screens/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
