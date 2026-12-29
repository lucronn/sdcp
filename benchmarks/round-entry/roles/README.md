# Six rematches and one new game with points

SDCP scored in all six games I used to debug it. Then I gave it six new ones. It scored in **one**.

The seventh player placed six discs in Fourfold. My Kaggle entry #389 and the previous reference #397 both scored zero there. They each found a safe tile in Ochre Ridge. SDCP sat looking at the word Enter for 30 seconds. That made it **one win, four ties and one loss** against each earlier player.

[Six new games](../../../media/practice-demos/first-points/fresh.mp4) · [Six rematches](../../../media/practice-demos/first-points/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8182056723) · [Game registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8182145592) · [Results against the targets](summary.json)

## First attempts

Each cell shows the confirmed start and the first point in seconds, then the final score. A dash means the event never happened. Idle means the player skipped all 149 turns. I counted up to eight successful actions per game after the start.

| Game | #389 | #397 | Revision 7 |
| --- | --- | --- | --- |
| Dune Post | idle | idle | 0.45 / – / 0 |
| Harbor Lift | idle | idle | idle |
| Buoy Patrol | idle | idle | 0.55 / – / 0 |
| Fourfold | – / – / 0 | – / – / 0 | 0.45 / 1.25 / 6 |
| Juniper Club | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Ochre Ridge | 0.45 / 1.05 / 1 | 0.45 / 1.05 / 1 | idle |

All three players sat out Harbor Lift. My new player started [Dune Post](fresh/runner-596.jpg), [Buoy Patrol](fresh/aim-596.jpg) and [Juniper Club](fresh/discs-596.jpg) and never played a second move. It scored in [Fourfold](fresh/columns-596.jpg) and missed the start in [Ochre Ridge](fresh/field-596.jpg).

I needed points in at least three games, at least two wins over #397 and no losses. The player missed all three targets. Three independent authors wrote two games each after I froze the player. Two titles recur from earlier rounds. I verified that all 42 game files and instruction pairs differed across seven rounds.

Each player had one 30-second run per game. Different games ran in parallel. I rotated the player order within games and checked matching camera views up to the first different action. I verified all 2,682 decisions, 10,728 camera frames and 2,664 subsequent receipts. The slowest response took 43.941 ms against a 200 ms limit.

[Games](independent/games/) · [Scoring controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json)

## New instructions

I used the original opening pictures and 48 new instructions. The seventh player understood 18 of the 24 supported commands and waited on all 24 adverse cases. That meets the required 18 with zero false starts. Both earlier players understood five and made zero false starts. All 336 instruction pairs across the seven tests were distinct.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 1 | 1 | 2 |
| [#397](reference-openings.json) | 1 | 0 | 0 | 1 | 1 | 2 |
| [Revision 7](trial-openings.json) | 1 | 3 | 3 | 3 | 4 | 4 |

## Rematches

I changed how SDCP reads joined letters and faint grid lines. It now checks whether a repeated row of little marks on opposite edges belongs to a border. It can follow an unfamiliar object name when the click, scoring rule and warning all agree.

The [sixth player](../scope/) scored in two of these games on its first attempt. The seventh scored in all six on familiar games. I kept the original recordings for #389 and #397. Revision 7 beat each in all six rematches and reproduced all 894 decisions on replay.

| Game | #389 | #397 | Revision 7 |
| --- | --- | --- | --- |
| Dusk Dash | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.65 / 8 |
| Parcel Post | idle | idle | 0.45 / 1.80 / 8 |
| Buoy Patrol | idle | idle | 0.55 / 1.15 / 8 |
| Plum Four | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 1.20 / 6 |
| Jade Turn | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 0.95 / 8 |
| Strata | – / – / 0 | – / – / 0 | 0.45 / 1.15 / 1 |

The final pictures show [21 deliveries](rematch/drag-596.jpg) and [68 hits with three misses](rematch/aim-596.jpg). The eight-point cap applies to both rows in the comparison. SDCP also made [legal captures](rematch/discs-596.jpg) and [one safe reveal](rematch/field-596.jpg).

[First-move tests](test_poststart.py) · [Scores](rematch/results.json) · [Replay](rematch/trial-replay.json) · [Camera archives](rematch/cameras/)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The [patch](roles.patch) applies to the sixth player. The installed builder and two separate builds produced the same bytes. The notebook measured 1,045,224 bytes in the offline upload check.

The player passed 1,112 installed tests, 230 regressions and 250 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The six earlier prompt sets are development data. It got 144/144 correct starts on those and held back on all 144 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../scope/prepare.py new ../.. ../scope/build.json "$out/sixth"
python -I -B "$out/sixth/archive.py" unpack ../scope/fresh/cameras "$out/sixth"
python -I -B test_poststart.py "$out/current/modules" "$KIT" "$out/sixth" "$out/poststart-tests.json"
cmp poststart-tests.json "$out/poststart-tests.json"
for role in ranked reference trial
do
    case "$role" in
        ranked) path="$RANKED" ;;
        reference) path="$PARENT" ;;
        trial) path="$book" ;;
    esac
    python -I -B ../openings.py ../.. "$KIT" "$path" prompts "$out/$role-openings.json"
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
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
```

The rematch uses the original controls and both earlier recordings. The independent series uses 18 new recordings. Rebuild the scoring checks, restore each archive, verify every decision and render the videos with the following commands. Native compilation and encoding can give different hashes on other systems.

```sh
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=62e21256e2007d318852fae2bc49deb812120672d5df87f20b6dc2edded3cba1
        folder=rematch
        roles=trial
    else
        pin=beb63cf46cef54e87daf8990d4f36f24a6f2377470e2596521676f1461d59f8d
        folder=fresh
        roles="ranked reference trial"
    fi
    python -I -B prepare.py "$series" ../.. build.json "$lab"
    python -I -B "$lab/archive.py" unpack "$folder/cameras" "$lab"
    cp "$folder/registration.json" "$lab/"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
    python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
    cmp "$folder/results.json" "$lab/results.json"
    for role in $roles
    do
        case "$role" in
            ranked) path="$RANKED" ;;
            reference) path="$PARENT" ;;
            trial) path="$book" ;;
        esac
        python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$path" "$lab/$role-replay.json" --registration "$pin"
    done
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$folder.mp4" --series "$series" --registration "$pin" > "$out/$folder.json"
    cmp "../../../media/practice-demos/first-points/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```
