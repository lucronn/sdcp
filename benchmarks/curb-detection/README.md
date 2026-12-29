# How I found the cat

My player was looking for a yellow cat. The sidewalk also qualified.

In the old recording the reader kept 10,687 yellow pixels and joined the cat to a 321-pixel strip. My revised reader kept 623 pixels and found a 32-pixel character. I tried it on **the same 149 camera checks**. The number of times it found a single consistent player went from **0 to 149**.

[Watch the 16-second comparison](https://lucronn.github.io/sdcp/#replay-cc7d614d22730dfe) · [Measurements](spotlight.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

## What changed

When a large part of the search area matches the character color, I estimate the usual pavement color across each strip. I remove pixels close to that color and seams that run the full width of the strip. Pale characters need a closer hue match and enough contrast. I still require one compact shape in the same position in two pictures taken 150 ms apart. The video pauses the original game at four seconds and enlarges the exact masks from both readers. [Camera change](marker.patch) · [Camera tests](test_marker.py) · [Replay code](spotlight.py)

The old reader also confused key lists with destinations. I now check the order of the keys against their stated effects, separate the starting edge from the destination and recognize hazards described by motion or by the effect of a collision. I tested the reader on 13 familiar games and 24 instructions written independently for development. I used those examples while making the changes. [Instruction change](directions.patch) · [Tests](test_directions.py) · [Development examples](phrasing.json)

| Development check | Previous | Revised |
| --- | ---: | ---: |
| Documented forward key on familiar roads | 10/13 | 13/13 |
| Correct key and color on usable instructions | 8/12 | 12/12 |
| Correct refusals on ambiguous or unsupported instructions | 10/12 | 12/12 |
| Cat identified on the saved Apricot Avenue run | 0/149 | 149/149 |

The earlier reader proposed a key when the controls were shuffled and again when the game required a whistle first. The revised reader withheld both. [Before](before.json) · [After](after.json) · [Measurement code](measure.py)

## Four familiar games

Both #389 and my previous player spent the [first attempt](../unseen-roads/repair/fresh/results.json) waiting in all four games. I kept the original instructions, traffic and recorded #389 runs. The new player scored **22 out of 32**. It finished Flurry Ferry in 10.2 seconds. On Apricot Avenue it got three rows across. Finding the cat solved one problem.

| Game | #389 | Revised | Taps |
| --- | ---: | ---: | ---: |
| Rosehip Road | 0 | 5 | 9 |
| Gate Eight | 0 | 6 | 12 |
| Apricot Avenue | 0 | 3 | 7 |
| Flurry Ferry | 0 | 8 | 8 |

I ran the separate known game again with both notebooks. On Parcel Dash, #389 waited for 30 seconds and the revised player finished in 9.45 seconds using eight taps. [Parcel Dash video](https://lucronn.github.io/sdcp/#replay-3bbc81cf4b6b3dd6) · [Paired results](known/results.json) · [Four rematches](https://lucronn.github.io/sdcp/#replay-74af7df8ddcb879b) · [Rematch results](retry/results.json)

## Two tests on new games

For each test, I froze a player before three independent coding agents wrote four games. One agent per group wrote two. I assigned crossing directions and keys, specified the scoring lights, required a safe opening tap and fixed the camera clock. The authors chose the settings, artwork, wording and traffic.

I checked the first move with a separate one-key program. In two games in the first set and all four in the second, the first lane was already blocked by the time the camera started. I kept the failed recordings locally and asked the authors to adjust the initial positions of the first lane’s vehicles. I verified each single-line edit before either player tried the game. Each new opening earned one light. I published the game hashes, seeds and alternating order before play. [First edits and input receipts](blocked.json) · [Second edits and input receipts](followup/blocked.json)

A light marks the furthest row reached. Eight means the player finished. I needed higher scores than #389 in at least two new games, six lights on Parcel Dash, zero losses across those five games and all regression checks passing.

### First four attempts

Both players scored zero in the first three games and three in Volt After Dark. **Four ties.** The new road reader rejected all four sets of instructions. On Volt After Dark both notebooks still tried 32 movement sequences. All 596 pictures matched in each pair. [Player freeze](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179161677) · [Registration](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179268600) · [Games](games/) · [Hashes](authors.json) · [Video](https://lucronn.github.io/sdcp/#replay-37347f2e4a8ee5fb) · [Scores](fresh/results.json) · [Checks](summary.json)

### Reading a name and a direction

I changed how SDCP links a character’s name to its color and recognizes later references to it. If a key makes the character back up, that means going against the route. On a horizontal road, the word “up” was misleading. The revised parser identified all four forward keys. I then repeated these games with the original #389 runs. [Parser change](grammar.patch) · [New tests](test_grammar.py) · [Before](followup/before.json) · [After](followup/after.json)

| Game | #389 | Revised | Revised inputs | Finish (s) |
| --- | ---: | ---: | ---: | ---: |
| Pip's Pier Run | 0 | 8 | 13 | 13.4 |
| Mesa Skitter | 0 | 8 | 21 | 28.8 |
| Pip at the Port | 0 | 8 | 10 | 27.6 |
| Volt After Dark | 3 | 6 | 16 | — |

That took the score from **3 to 30 out of 32** on these now familiar games. SDCP finished three. On the separate Parcel Dash repeat it earned all eight lights in 9.45 seconds. [Four rematches](https://lucronn.github.io/sdcp/#replay-b88552b15d178d82) · [Results](followup/retry/results.json) · [Parcel Dash](https://lucronn.github.io/sdcp/#replay-0c444f3e0481c4ce)

### The next four first attempts

I froze this version before a separate group of three authors built four more games. [Second freeze](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179329516) · [Second registration](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179416711) · [Games](next-games/) · [Hashes](followup/authors.json)

| Game | #389 | Revised | Revised inputs | Finish (s) |
| --- | ---: | ---: | ---: | ---: |
| Rush Hour Crab | 0 | 0 | 0 | — |
| Fennec Run | 2 | 0 | 0 | — |
| Duck to Shore | 0 | 8 | 20 | 24.2 |
| Parcel Patrol | 0 | 8 | 8 | 3.2 |

**Two wins, a tie and a loss.** SDCP earned 16 lights to #389’s two. It crossed Parcel Patrol in 3.2 seconds and Duck to Shore in 24.2 seconds. Both players stayed put on Rush Hour Crab. The reader understood which way to move but failed to recognize the hazard in the instructions.

On Fennec Run, #389 earned two lights. SDCP read the correct key and color, then missed the yellow fox on all 149 turns. In both pictures used for each check, the widest yellow strip measured 47 pixels. The player rejected anything wider than 42.8 pixels. This one loss failed the test. [Watch both players](https://lucronn.github.io/sdcp/#replay-4e19d82989bdf79e) · [Score details](followup/fresh/results.json) · [Verdict](followup/summary.json)

## What I checked

Each game ran for 30 seconds at 20 frames per second. Each notebook received 149 requests with 200 ms per reply. I verified matching pictures through the first different move and checked receipts on the following turns. I replayed **4,172 new decisions** using 16,688 camera samples with 4,144 following receipts across the two tests, including the known games and rematches. These counts exclude reused #389 runs and one-tap checks. The longest reply took 19.368 ms. [First test](summary.json) · [Second test](followup/summary.json)

For each version, I built the notebook from installed sources and twice from patches. All three copies matched. Each version passed 1,112 installed tests and 230 regression tests. The first passed 55 crossing tests and the second passed 64. Each matched 6,109 actions in 41 earlier recordings, 447 puzzle actions and 596 starter turns and pictures. [Build](followup/build.json) · [Tests](followup/tests.json) · [Regressions](followup/regressions.json) · [Histories](followup/history.json) · [Puzzles](followup/retention.json) · [Starter games](followup/stock-comparison.json)

These are local practice results for one family of games with a shared scoreboard. #389 is the ranked Kaggle entry.

## Rebuild and replay

I used Python 3.12.11 with NumPy 2.5.5, Pillow 13, Polars 2.2, PyArrow 26, the GGA 1.3 practice kit, a C compiler and FFmpeg with libx264. Start in this directory and set `RUNS` to the local competition runs directory. Set `RANKED` to the #389 notebook and `PARENT` to the previous traffic notebook. The previous instructions call the second one `$out/latest/sdcp-contest.ipynb`. [Rebuild #389](../first-moves/README.md#rebuild-and-replay) · [Rebuild the previous player](../unseen-roads/README.md#recheck-the-revised-player)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
known=4759ea97d3cf5062f4e56f662c9eb5d61421ed475902ca40d236e905a73fed70
retry=eb0e5e5974278c016f28919db984e2ff2ce40d3f4b4440a46d0bc18dfde5a41d
fresh=4792ac54cfc982dd116c8c5073ce07ce88fd36fd58185516f540f56553417ea6
old=../unseen-roads/repair
archive="$out/archive"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/current"
cmp build.json "$out/current/build.json"
book="$out/current/sdcp-contest.ipynb"
for test in traffic routes roles strips directions marker
do
    case "$test" in
        traffic|routes) dir=../road-crossing ;;
        roles|strips) dir=../unseen-roads ;;
        directions|marker) dir=. ;;
    esac
    python -I -B "$dir/test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
python -I -B ../unseen-roads/again.py fresh .. "$old/build.json" "$archive"
python -I -B "$archive/archive.py" unpack "$old/fresh/cameras" "$archive"
cp "$old/fresh/registration.json" "$old/fresh/controls.json" "$archive/"
python -I -B "$archive/grade.py" "$archive" .. "$KIT" "$archive/results.json" --registration c47fefa937fee613bdbcca649850c842913f860b87786522e9e1be5ef0b6374c
cmp "$old/fresh/results.json" "$archive/results.json"
```

The next commands extract the previous notebook’s Python modules, compare the same 13 descriptions and 24 development cases, then reproduce the 16-second camera explanation. The script records both filters during offline replay. It checks the 596 JPEG hashes from the old run.

```sh
python -I -B - "$PARENT" "$SOURCE" "$out/previous" <<'PY'
from pathlib import Path
import json, sys

book, source, dest = map(Path, sys.argv[1:])
sys.path.insert(0, str(source))
from notebook_imports import python_cells
dest.mkdir()
for name, body in python_cells(json.loads(book.read_bytes())):
    (dest / name).write_bytes(body)
PY
python -I -B measure.py "$out/previous" "$KIT" .. "$archive" "$old/build.json" > "$out/before.json"
python -I -B measure.py "$out/current/modules" "$KIT" .. "$archive" build.json > "$out/after.json"
cmp before.json "$out/before.json"
cmp after.json "$out/after.json"
python -I -B spotlight.py .. "$KIT" "$archive" "$out/previous" "$out/current/modules" build.json "$out/spotlight.mp4" > "$out/spotlight.json"
```

I reconstructed all the paired runs from their camera archives. The rematch reuses the preceding #389 recordings and independent opening checks. Each judge verifies every reply and tests damaged inputs. Compare the replay actions and image counts on other machines. Native helper hashes, timings and encoded video can vary.

```sh
data=.
staging="$out"
review() {
    group="$1"
    pin="$2"
    shift 2
    dest="$staging/$group"
    python -I -B prepare.py "$group" .. "$data/build.json" "$dest" "$@"
    python -I -B "$dest/archive.py" unpack "$data/$group/cameras" "$dest"
    cp "$data/$group/registration.json" "$dest/"
    if [ "$group" = retry ]
    then
        cmp "$data/$group/controls.json" "$dest/controls.json"
    else
        cp "$data/$group/controls.json" "$dest/"
    fi
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$data/$group/results.json" "$dest/results.json"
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
```

### Follow-up with the revised instruction parser

The same builder accepts a third patch. Keep the previous shell variables and the restored runs. The new rematch uses the previous test’s controls and #389 runs. The last command inspects the two games where the player stayed put. It records color spans from the frozen Python reader while replaying the saved pictures.

```sh
data=followup
staging="$out/followup"
book="$out/latest/sdcp-contest.ipynb"
known=0b73e3f442d61c8241d0a5fb856e3fd32f6dbfb1b82ce1901d02e86803081b95
retry=76869d8cc6fea4ae711ad71a07d50a43264a542c35cd3826b9844d27c26ae014
fresh=ae9d92f014725a45d45298d6151d40d4ee11f7eb68fdf280092f2f0a8f42745e
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/latest" --grammar
cmp followup/build.json "$out/latest/build.json"
for test in traffic routes roles strips directions marker grammar
do
    case "$test" in
        traffic|routes) dir=../road-crossing ;;
        roles|strips) dir=../unseen-roads ;;
        directions|marker|grammar) dir=. ;;
    esac
    python -I -B "$dir/test_$test.py" "$out/latest/modules" "$KIT" "$out/next-$test-tests.json"
    cmp "followup/$test-tests.json" "$out/next-$test-tests.json"
done
python -I -B measure.py "$out/current/modules" "$KIT" .. "$archive" build.json --fourth fresh/registration.json > "$out/fourth-before.json"
python -I -B measure.py "$out/latest/modules" "$KIT" .. "$archive" followup/build.json --fourth fresh/registration.json > "$out/fourth-after.json"
cmp followup/before.json "$out/fourth-before.json"
cmp followup/after.json "$out/fourth-after.json"
review known "$known"
review retry "$retry" --source "$out/fresh"
review fresh "$fresh"
python -I -B summary.py followup .. "$known" "$retry" "$fresh" > "$out/followup/summary.json"
cmp followup/summary.json "$out/followup/summary.json"
python -I -B - "$out/latest/modules" "$KIT" "$out/followup/fresh" <<'PY'
from pathlib import Path
from runpy import run_path
import sys

modules, kit, run = map(Path, sys.argv[1:])
sys.path[:0] = [str(modules), str(kit)]
import moving_lanes as reader

audit = run_path("measure.py")
assert audit["digest"](run / "registration.json") == "ae9d92f014725a45d45298d6151d40d4ee11f7eb68fdf280092f2f0a8f42745e"
plan = audit["read"](run / "registration.json")
results = audit["read"](run / "results.json")
build = audit["read"](Path("followup/build.json"))
assert results["registration"] == audit["digest"](run / "registration.json")
assert plan["books"]["trial"] == build["notebook"]
assert audit["digest"](modules / "moving_lanes.py") == build["files"]["moving_lanes.py"]
for name, case in plan["cases"].items():
    brief = case["registry"]
    controls, goal = brief["controls"], brief["description"]
    binding = reader.road_instructions(controls, goal)
    print(brief["title"], binding)
    card = results["games"][name]["players"]["trial"]
    if card["active"]:
        continue
    if binding:
        folder = run / "pairs" / (name + "-trial")
        from collections import Counter

        widths = Counter()

        def observe(frame, event, value):
            if frame.f_code is reader.road_pieces.__code__:
                if event == "return":
                    state = frame.f_locals
                    spans = state["spans"]
                    width = max((b - a for a, b in spans), default=0)
                    widths[width, round(1.07 * float(state["pitch"]), 2)] += 1
                return observe

        previous = sys.gettrace()
        try:
            sys.settrace(observe)
            print(audit["positions"](reader, folder, card, case, binding))
        finally:
            sys.settrace(previous)
        print("Widest color span, width limit and counts", widths)
    else:
        text = " ".join((controls + ". " + goal).lower().split())
        print("Hazards recognized", reader._road_hazards(text))
PY
```

### Run new pairs in the browser

Use the installed practice runtime. Fresh runs get a new registration because the opening checks include measurements of reply times. Both players use the same games and settings.

```sh
for group in known fresh
do
    dest="$out/live/$group"
    python -I -B prepare.py "$group" .. "$data/build.json" "$dest"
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
