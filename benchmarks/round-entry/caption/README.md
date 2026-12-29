# Six crates cleared and six ties on new games

On six familiar games I raised the score from 9 to 31 out of 48. Then I tried six games built after I froze the player. Revision 18 and revision 19 both got 23. They made the same 894 decisions, down to the coordinates and key timings.

[Watch the first attempts](../../../media/practice-demos/caption-play/fresh.mp4) · [Watch the rematches](../../../media/practice-demos/caption-play/rematch.mp4) · [Results](summary.json)

## Six first attempts

I published the player hash before three independent authors built six games. I registered the games, seeds, controls and rotating order before the first attempt. Each player got 30 seconds per game. I counted up to eight visible outcomes from separate actions after starting. I wanted points in four or more games, at least one win over revision 18 and zero losses. **Four scoring games, six ties. The target was missed.** [Freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8191924822) · [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8191986281) · [Control runs](fresh/controls.json)

Each cell gives the start time, first point and second point in seconds, then the final score. A dash marks a missing event. Idle means the player skipped all 149 turns. #389 is the notebook that scored 0.161 on Kaggle. All scores below are from local games.

| Game | #389 | Revision 18 | Revision 19 |
| --- | --- | --- | --- |
| Saffron Sprint | 0.45 / – / – / 0 | 0.45 / 2.55 / 4.65 / 8 | 0.45 / 2.55 / 4.65 / 8 |
| Parcel Pop | idle | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Drift Buoys | idle | 0.55 / – / – / 0 | 0.55 / – / – / 0 |
| Orchard Four | – / – / – / 0 | 0.45 / 1.20 / 2.55 / 6 | 0.45 / 1.20 / 2.55 / 6 |
| Tide Stones | 0.45 / – / – / 0 | 0.45 / 0.95 / 1.95 / 8 | 0.45 / 0.95 / 1.95 / 8 |
| Copper Range | – / – / – / 0 | 0.45 / 1.15 / – / 1 | 0.45 / 1.15 / – / 1 |

Both recent players started all six games. In Parcel Pop they never touched the ball. In Drift Buoys they clicked the play button and watched 30 seconds of buoys. In Copper Range they opened one safe tile and stopped. The eight points in Tide Stones count legal placements. The computer led 25 discs to one. [Parcel Pop](fresh/drag-596.jpg) · [Drift Buoys](fresh/aim-596.jpg) · [Copper Range](fresh/field-596.jpg) · [Tide Stones](fresh/discs-596.jpg)

In a separate test I varied the wording of 24 openings and added 24 prompts where the player should wait. Revisions 18 and 19 made 19 correct starts apiece. #389 made four. All three waited on every adverse prompt. [Prompts](prompts) · [#389](ranked-openings.json) · [Revision 18](reference-openings.json) · [Revision 19](trial-openings.json)

## Six rematches

| Game | #389 | Revision 18 | Revision 19 |
| --- | --- | --- | --- |
| Dune Post | 0.45 / – / – / 0 | idle | 0.45 / 2.70 / 10.35 / 6 |
| Orb Foundry | idle | 0.45 / – / – / 0 | 0.45 / 1.75 / 3.10 / 3 |
| Lantern Bay | idle | 0.50 / – / – / 0 | 0.50 / 1.10 / 1.50 / 8 |
| Orchid Falls | idle | 0.40 / 1.20 / 2.60 / 6 | 0.40 / 1.20 / 2.60 / 6 |
| Laurel Club | 0.45 / – / – / 0 | idle | 0.45 / 0.95 / 1.95 / 5 |
| Violet Ridge | – / – / – / 0 | 0.45 / 1.15 / 1.75 / 3 | 0.45 / 1.15 / 1.75 / 3 |

### What changed on familiar games

The runner in Dune Post spent 30 seconds staring at “Press Space to start.” The label reader had joined two words into something that looked like a second key. I checked the letters and the rest of the line together. That got the fox moving. It then ran straight into the crates.

The fox and the crate stood on the same stripe. If the floor detector can’t find the ground, SDCP now checks for two separate figures on the top edge of a striped track. A first version made the player jump early in two older games, so the original floor reading takes priority. The new player cleared six crates. [Missed jump](first-runner/results.json) · [Finish](rematch/runner-596.jpg)

I held the pictures and instructions fixed and changed JPEG quality. The player started on all 54 originals and 642 of 648 variants. Revision 18 started on 52 and 624. All earlier successes held. Six recodings still suppressed a start. [Earlier readings](before-jpeg.json) · [Current readings](jpeg.json)

I also tested what happens when only the instructions change. A piece of the blue square looked like a second destination. I checked for independent groups of pixels before ruling out a drop. SDCP made 117 accurate deliveries in 126 tries, up from 96. Both ends had to be within two pixels of the control. All 504 cases with conflicting instructions or input state held back. [Delivery test](transfer.json)

In Lantern Bay the player had to avoid green lanterns. Two warnings about the same color had confused it. On one fixed recording, the number of paraphrases that produced a verified hit rose from 10 to 34 of 72. The player withheld input on all 72 adverse prompts. I stopped each replay at the first changed decision and checked the target when the click would land. In the full rematch the game displayed 72 catches. The comparison caps each game at eight. [Shot test](aim-transfer.json) · [Finish](rematch/aim-596.jpg)

## Replay checks

Across both sets I checked 5,364 decisions, 21,456 pictures and 5,328 action receipts. All replays matched. The longest live decision took 62.433 ms against a 200 ms ceiling. The offline player receives game images, the brief, control state and the previous action receipt. The judge reads the score separately. [Rematch data](rematch/results.json) · [First attempts](fresh/results.json) · [Verifier](verify.py)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the eighteenth revision, rebuilt below. Run from this folder. The [patch](caption.patch) applies to the eighteenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 726,149 bytes. The offline upload measured 705,796 bytes, leaving 342,780 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 654 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The eighteen earlier prompt sets are development data. It got 398/432 correct starts on those and held back on all 432 adverse cases.

The first build fired despite an explicit ban. I fixed that before freezing the notebook. The [aim tests](test_aim.py) include explicit prohibitions. During qualification of the first rematch player, the thirteenth opening set reached the 200 ms cutoff under parallel load. I reran it twice with the same inputs in isolation. That player scored in five rematches. Its runner took no action after launch. The [first recording](first-runner/cameras/runner.tar.xz) preserves the missed jump. My first track change made the player jump early on two older games. I made the new track reading a fallback. Under concurrent load an aim probe took 223.7 ms and a board test took 220.6 ms, both above the 200 ms limit. I repeated all four focused suites and the aim probe in sequence. They passed.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 18. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../resolve/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../resolve/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../resolve/prepare.py new ../.. ../resolve/build.json "$out/eighteenth"
python -I -B "$out/eighteenth/archive.py" unpack ../resolve/fresh/cameras "$out/eighteenth"
cp ../resolve/fresh/registration.json "$out/eighteenth/"
python -I -B prepare.py rematch ../.. build.json "$out/missed"
python -I -B "$out/missed/archive.py" unpack first-runner/cameras "$out/missed"
cp first-runner/registration.json "$out/missed/"
python -I -B test_runner.py "$out/current/modules" "$KIT" "$out/missed" "$out/caption-runner-tests.json"
cmp caption-runner-tests.json "$out/caption-runner-tests.json"
for test_name in drag aim key
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/eighteenth" "$out/caption-$test_name-tests.json"
    cmp "caption-$test_name-tests.json" "$out/caption-$test_name-tests.json"
done
python -I -B transfer.py "$out/reference/modules" "$KIT" .. "$out/reference.json"
cmp reference.json "$out/reference.json"
python -I -B transfer.py "$out/current/modules" "$KIT" .. "$out/transfer.json" --previous "$out/reference.json"
cmp transfer.json "$out/transfer.json"
python -I -B probe_openings.py "$out/reference/modules" "$KIT" .. > "$out/starts-before.json"
cmp starts-before.json "$out/starts-before.json"
python -I -B probe_openings.py "$out/current/modules" "$KIT" .. > "$out/starts19.json"
cmp starts19.json "$out/starts19.json"
python -I -B ../resolve/caption_stability.py "$out/reference/modules" "$KIT" .. > "$out/before-jpeg.json"
cmp before-jpeg.json "$out/before-jpeg.json"
python -I -B caption_stability.py "$out/current/modules" "$KIT" .. > "$out/jpeg.json"
cmp jpeg.json "$out/jpeg.json"
python -I -B aim_transfer.py "$out/reference/modules" "$KIT" "$out/eighteenth" .. "$out/aim-before.json"
cmp aim-before.json "$out/aim-before.json"
python -I -B aim_transfer.py "$out/current/modules" "$KIT" "$out/eighteenth" .. "$out/aim-transfer.json" --previous "$out/aim-before.json"
cmp aim-transfer.json "$out/aim-transfer.json"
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
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=5d234b1eca44f3ffd3893b01f63052a9f7b39e9552d1227b2bf568a169b4b62f
        folder=rematch
    else
        pin=746a0c385d8c62117372b10501fb67c4e5ced72c3e7a0c1d2183b138f4e87736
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
    cmp "../../../media/practice-demos/caption-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
