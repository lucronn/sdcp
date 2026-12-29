# The fox, the crab and the missed crossing

In the [previous test](../curb-detection/followup/summary.json), both characters stayed on the curb for 30 seconds. My ranked player, #389, earned two lights on Fennec Run. The new player earned zero. [Previous video](https://lucronn.github.io/sdcp/#replay-4e19d82989bdf79e) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

## What I changed

**The fox.** The camera joined a yellow fox to a yellow dash on the road. Together they measured 47 pixels across. My size limit was 42.8. I now look for paint spanning more than a quarter of the road near either edge of the search strip. I remove those rows before measuring the character. I use the full width for this check, since a small character can easily fill a narrow crop.

The first version of this filter also hid the duck. When the target color covers over a fifth of the area, the player now uses the existing pavement filter alone. The revised reader found the fox in 149 of 149 checks on the saved video. Across 19 other games it matched the original reader on 1,718 positions and 1,113 decisions where neither found a character at the curb. [Camera patch](edge.patch) · [Six regression tests](test_edge.py)

**The crab.** The instructions repeated the destination between the description of a new row and its reward. The reader only accepts this wording when it can match the place to the stated direction of travel. It went from 20 to 21 correct forward keys on the familiar games. It found the crab on all 149 saved turns. The old reader never chose a direction for that game, so I counted those turns separately. Both versions answered the 12 usable instructions and declined the 12 unsupported ones in the development set. [Instruction patch](route.patch) · [Seven regression tests](test_route.py) · [Camera and language measurements](comparison.json) · [Measurement code](compare.py)

## Four rematches

The revised player earned **28/32**, up from 16/32. I used the original games, opening checks and #389 recordings. Each light records a new furthest row. Eight lights mean a completed crossing.

| Game | #389 | Previous reader | Revised reader | Revised taps | Finish time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rush Hour Crab | 0 | 0 | 6 | 9 | — |
| Fennec Run | 2 | 0 | 6 | 20 | — |
| Duck to Shore | 0 | 8 | 8 | 20 | 24.2 s |
| Parcel Patrol | 0 | 8 | 8 | 8 | 3.2 s |

On the separate familiar game, Parcel Dash, I ran both notebooks again. #389 waited on every turn. The revised reader crossed in eight taps and 9.45 seconds. [Rematch video](https://lucronn.github.io/sdcp/#replay-7f3aa053062e7a6c) · [Rematch scores](retry/results.json) · [Parcel Dash video](https://lucronn.github.io/sdcp/#replay-67dea2040c9beea1) · [Parcel Dash scores](known/results.json)

## Four first attempts

I froze the notebook before three independent coding agents wrote four more games. One author wrote the last two. I assigned the crossing directions and keyboard layouts, specified the shared clock, score lights and a safe first step, and left the artwork, wording and traffic to the authors. These are local practice results for one kind of game. [Player freeze](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179728941) · [Game files](games/) · [Author hashes](authors.json)

The browser advanced traffic before the first camera sample. The separate opening tap hit traffic on Birch Run, Kite Boulevard and Rail Mail Rush. I kept those failed recordings locally. Each author changed only the starting positions in lane one. I verified the three edits and repeated the three opening checks. I kept the original Dune Dash check. All four earned one light from one keypress before I registered the hashes, seeds and alternating order of play. [Edits and input receipts](blocked.json) · [Opening checks](fresh/controls.json) · [Registration](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179782182)

I needed higher scores than #389 on at least two of these four games, six lights on Parcel Dash, zero losses across those five games and passing regression checks.

| Game | #389 | Revised | Revised taps | Finish time |
| --- | ---: | ---: | ---: | ---: |
| Birch Run | 0 | 8 | 13 | 25 s |
| Dune Dash | 0 | 3 | 5 | — |
| Kite Boulevard | 0 | 0 | 0 | — |
| Rail Mail Rush | 0 | 0 | 0 | — |

**Two wins, two ties and zero losses.** SDCP earned 11 of 32 lights to #389’s zero. One win was a complete crossing. In the other, SDCP reached the third row. Both players waited for all 30 seconds in each tie. I checked the new reader on the recorded instructions. It returned a key and color for the first two games and declined both of the others. [Side by side](https://lucronn.github.io/sdcp/#replay-5a95f5c9dc22c3ea) · [Results](fresh/results.json) · [Replayed decisions](fresh/trial-replay.json)

This was the first time I met the target in six rounds. Each round used a different player version. Across those 24 first attempts I recorded five wins, one loss and 18 ties against #389. [First round](../road-crossing/transfer/results.json) · [Second](../unseen-roads/transfer/results.json) · [Third](../unseen-roads/repair/fresh/results.json) · [Fourth](../curb-detection/fresh/results.json) · [Fifth](../curb-detection/followup/fresh/results.json)

## Verification

Each game ran for 30 seconds with 20 camera samples per second and 149 replies per player. I checked matching pictures through the first different move, timestamps, score changes and receipts. I replayed **2,086 newly recorded decisions** using 8,344 camera samples with 2,072 following receipts. The count excludes reused #389 runs and single-tap checks. The slowest reply took 29.379 ms against a limit of 200 ms. [Scores and checks](summary.json) · [Verification code](summary.py)

Two patch builds and the installed build produced the same notebook. I verified 1,112 installed tests, 230 earlier regression checks and 77 crossing tests. The player reproduced all 6,109 decisions from 41 earlier recordings, 447 puzzle actions and 596 starter turns and pictures. [Build](build.json) · [Tests](tests.json) · [Regressions](regressions.json) · [Recorded games](history.json) · [Puzzles](retention.json) · [Starter games](stock-comparison.json)

## Rebuild and replay

I used Python 3.12.11 with NumPy 2.5.5, Pillow 13, Polars 2.2, PyArrow 26, the GGA 1.3 practice kit, a C compiler and FFmpeg with libx264. Start in this directory. Set `RUNS` to the competition runs directory, `RANKED` to the #389 notebook and `PARENT` to the previous traffic notebook. The previous rebuild creates `$out/latest/sdcp-contest.ipynb` and the adjacent `modules` directory. [Rebuild #389](../first-moves/README.md#rebuild-and-replay) · [Rebuild the previous player](../curb-detection/README.md#follow-up-with-the-revised-instruction-parser)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
known=1ab428a77f914ba18e33a1b4bf51579923f2fdb7d39a94a389b00a48f001db5e
retry=883e20ac447317025677ad1b1d1e72cd48bf7f348d9e6e960beb0c85b5b9fbd2
fresh=22a2c2f07c13af084bd8b83c51bb7501cd15f804ea807a3cce979c8d8b9ded24
old=../curb-detection/followup
archive="$out/archive"
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/current"
cmp build.json "$out/current/build.json"
for test in traffic routes roles strips directions marker grammar edge route
do
    case "$test" in
        traffic|routes) dir=../road-crossing ;;
        roles|strips) dir=../unseen-roads ;;
        directions|marker|grammar) dir=../curb-detection ;;
        edge|route) dir=. ;;
    esac
    python -I -B "$dir/test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
python -I -B ../curb-detection/prepare.py fresh .. "$old/build.json" "$archive"
python -I -B "$archive/archive.py" unpack "$old/fresh/cameras" "$archive"
cp "$old/fresh/registration.json" "$old/fresh/controls.json" "$archive/"
python -I -B "$archive/grade.py" "$archive" .. "$KIT" "$archive/results.json" --registration ae9d92f014725a45d45298d6151d40d4ee11f7eb68fdf280092f2f0a8f42745e
cmp "$old/fresh/results.json" "$archive/results.json"
```

I checked the starting position in two pictures per request on 21 archived roads. Each reader uses its own interpretation of the instructions. A missing interpretation gets a separate count, since the camera cannot test a color or direction in that case.

```sh
previous="$(dirname "$PARENT")/modules"
python -I -B compare.py .. "$KIT" "$previous" "$out/current/modules" "$out/current/build.json" > "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
```

The rematches use the original #389 and opening recordings. The commands below verify the scores and input receipts, test the grader on damaged evidence, render the recordings and replay each notebook. Compare the decisions and frame counts across systems. Timings, native helper hashes and video encodings can vary.

```sh
review() {
    group="$1"
    pin="$2"
    shift 2
    dest="$out/$group"
    python -I -B prepare.py "$group" .. "build.json" "$dest" "$@"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$dest/"
    if [ "$group" = retry ]
    then
        cmp "$group/controls.json" "$dest/controls.json"
    else
        cp "$group/controls.json" "$dest/"
    fi
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
    python -I -B "$dest/test_circuit.py" "$dest" .. "$KIT"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/$group.mp4" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$RANKED" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
}
review known "$known"
review retry "$retry" --source "$archive"
review fresh "$fresh"
python -I -B summary.py . .. "$known" "$retry" "$fresh" > "$out/summary.json"
cmp summary.json "$out/summary.json"
python -I -B - "$out/current/modules" "$KIT" "$out/fresh" <<'PY'
from pathlib import Path
import sys,json
modules,kit,lab=map(Path,sys.argv[1:])
sys.path[:0]=[str(modules),str(kit)]
import moving_lanes as m
for case in json.loads((lab/"registration.json").read_bytes())["cases"].values():
    title=case["registry"]["title"]
    controls, goal=case["registry"]["controls"],case["registry"]["description"]
    print(title, m.road_instructions(controls,goal))
PY
```

### Run new pairs in the browser

Use the installed practice runtime. Fresh runs get a new registration because the opening checks include measurements of reply times. Both players use the same games and settings.

```sh
for group in known fresh
do
    dest="$out/live/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    play() {
        python -I -B "$dest/circuit.py" "$1" "$dest" .. "$KIT" "$SOURCE" "$RANKED" "$book"
    }
    play prove
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/controls.json" --controls
    play freeze
    pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$dest/registration.json")
    play play
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
done
```
