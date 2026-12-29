# When a truck disappears behind a painted arrow

I got SDCP across Quay Shift in **28 seconds**. Last time it made it two lanes. A painted arrow had made a moving truck hard to track. The arrow won that round.

On eight familiar games I raised the total from **28 to 55 out of 64**. On four new games, both players stood still. **Four ties. I needed two wins.** [Watch Quay Shift](https://lucronn.github.io/sdcp/#replay-f3e0e78dc5328afd) · [Four new games](https://lucronn.github.io/sdcp/#replay-270ea33d90d8510d) · [Results](outcomes.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

## Why I ran another test

My first traffic reader tied #389 on all four of its first attempts. I changed how it reads directions, then scored 20/32 when I tried those same games again. I wanted to see which part held up on games written after I froze the player. [First experiment](../road-crossing/README.md) · [Second freeze](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178593999) · [Second registration](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178677987)

On the second set, SDCP finished Ferry Fox in 23.6 seconds. It spent the other three games on the curb. I replayed all five of its recordings, including Parcel Dash, with the earlier traffic reader. It made the **same 745 decisions**, down to all 16 taps on Ferry Fox. The instruction change earned no credit for that crossing. One win fell short of the two I needed. [First-attempt scores](summary.json) · [Parcel Dash replay check](rematch/contrast.json) · [Four new games replay check](transfer/contrast.json) · [Recorded verdict](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178724321)

## What I changed

I separated the list of keys from the direction of the destination. I also taught the reader to recognize descriptions that award a point the first time the player reaches a lane. [Instruction change](roles.patch) · [Ten tests](test_roles.py)

On Quay Shift, a fixed marking can merge with a moving vehicle in the middle of a lane. When the center gives too few edges, I check two narrow strips on opposite sides of it. Both have to agree on motion. I reserve the whole visible outline, paint included, when looking for a gap. [Camera change](strips.patch) · [Seven tests](test_strips.py)

I ran both readers on the same 596 saved pictures. Across seven lanes and 149 decisions, the new reader kept all 875 existing estimates, found **53 more** and left 115 unknown. This measures how often it could estimate motion. I measured progress separately from the white lights on the screen. [Comparison code](scan_report.py) · [Counts and examples](scan-report.json)

## Eight familiar games

| Game | Ranked #389 | Previous repair | Latest player | Latest finish |
| --- | ---: | ---: | ---: | ---: |
| Pinebell Pass | 0 | 6 | 6 | — |
| Quay Shift | 2 | 2 | 8 | 28 s |
| Cabana Crab | 0 | 8 | 8 | 10 s |
| Lunar Commute | 0 | 4 | 4 | — |
| Quay Crab | 0 | 0 | 8 | 13.4 s |
| Gecko Gap | 0 | 0 | 8 | 16.6 s |
| Ferry Fox | 0 | 8 | 8 | 23.6 s |
| Orbit Diner | 0 | 0 | 5 | — |

Each score is the furthest safe row out of eight. I replayed the original #389 recordings and the single-key checks for each familiar game. I ran the latest player once per game. On the separate known game, Parcel Dash, both candidate versions crossed in 9.45 seconds on eight taps. #389 scored zero. [First four](repair/prior/results.json) · [Second four](repair/repeat/results.json) · [Parcel Dash](repair/known/results.json)

## Four new games

I froze the latest build before three independent coding agents wrote these games. One author wrote the last two. I specified the directions, keyboard families, common rendering and scoring rules, and two of the settings. The authors chose the wording, traffic, drawings and timing. I verified a single tap earned one light in each game, then registered the files, seeds and alternating play order. [Player freeze](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178744468) · [Game registration](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178832062) · [Game files](fresh-games/) · [Author hashes](repair/authors.json)

| Game | Ranked #389 | Latest player | Latest inputs | Latest finish |
| --- | ---: | ---: | ---: | ---: |
| Rosehip Road | 0 | 0 | 0 | — |
| Gate Eight | 0 | 0 | 0 | — |
| Apricot Avenue | 0 | 0 | 0 | — |
| Flurry Ferry | 0 | 0 | 0 | — |

I checked the unchanged player against each game’s written rules. It recognized a route in all nine familiar games. Here it did so only on Apricot Avenue. On Rosehip Road it read the color and the up key, but missed the collision rule. On Gate Eight and Flurry Ferry it read the character color and the hazard, but could not choose a key. [Controls](repair/fresh/controls.json) · [Scores](repair/fresh/results.json)

On Apricot Avenue, SDCP chose the right arrow and looked for a yellow cat. On the first turn **10,687 of 21,600 pixels** in its search area passed the yellow filter. That included a lot of pavement. It found the road layout on all 149 turns and identified the cat on zero. [Instruction and camera checks](bindings.json) · [Reproduce the diagnosis](read_rules.py)

## Recordings and evidence

I required six lights on Parcel Dash, two wins on new games, zero losses across those five pairs and passing retention checks. Each player got 30 game seconds, 149 requests and a 200 ms deadline per reply. The cameras had to agree up to the first differing action. I checked the following receipts and replayed all **4,023 newly recorded decisions** from 16,092 camera samples and 3,996 following receipts. The counts exclude the opening checks and duplicate recordings. The longest new response took 27.019 ms. These are local practice games with a shared scoring layout. #389 is the Kaggle entry.

| Comparison with #389 | Recording | Evidence |
| --- | --- | --- |
| Previous repair on Parcel Dash | [Watch at 1×](https://lucronn.github.io/sdcp/#replay-ba1c154cf1ff0940) | [Camera and replays](rematch/) |
| Previous repair on its four new games | [Watch at 2×](https://lucronn.github.io/sdcp/#replay-9f0eb6758ccf9fed) | [Camera and replays](transfer/) |
| Latest player on Parcel Dash | [Watch at 1×](https://lucronn.github.io/sdcp/#replay-96bedfc18633279d) | [New recording](repair/known/) |
| Latest player on the first four repeats | [Watch at 2×](https://lucronn.github.io/sdcp/#replay-f3e0e78dc5328afd) | [New recordings](repair/prior/) · [Earlier recordings](../road-crossing/transfer/) |
| Latest player on the second four repeats | [Watch at 2×](https://lucronn.github.io/sdcp/#replay-d2ef8e66d538be36) | [New recordings](repair/repeat/) |
| Latest player on four fresh games | [Watch at 2×](https://lucronn.github.io/sdcp/#replay-270ea33d90d8510d) | [Camera and replays](repair/fresh/) |

The installed build and two rebuilds matched byte for byte. The latest build passed 1,112 installed tests, 230 regressions and 39 crossing tests. I matched all 6,109 actions from 41 earlier runs and 447 puzzle actions. Across four starter games, the same 596 inputs produced matching pictures. [Build](repair/build.json) · [Installed tests](repair/tests.json) · [Regressions](repair/regressions.json) · [History](repair/history.json) · [Puzzles](repair/retention.json) · [Starters](repair/stock-comparison.json)

## Rebuild and replay

I used Python 3.12.11, NumPy 2.5.5, Pillow 13.0.0, Polars 2.2.0, PyArrow 26.0.1, the GGA 1.3 practice kit, a native compiler and FFmpeg with libx264. From this directory set `RUNS` to the local practice run directory, `RANKED` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) and `PREVIOUS` to the [#396 notebook](../wall-rules/README.md#rebuild-and-replay). Rebuild the earlier traffic reader and the corrected version using the [published patch builder](../road-crossing/build.py).

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
rematch=51896234ddaa73ab1599dfa297c4e92e6dcf790db61c48dae2d53f3e4d1080a7
transfer=8b54e58385c34db2cbbf91ed8467875ce24cf3120c867cc2e1d4fe9a4c9a4b3d
python -I -B ../road-crossing/build.py "$PREVIOUS" "$SOURCE" "$KIT" .. "$out/first"
cmp ../road-crossing/build.json "$out/first/build.json"
python -I -B ../road-crossing/build.py "$PREVIOUS" "$SOURCE" "$KIT" .. "$out/repair" --routes
cmp build.json "$out/repair/build.json"
book="$out/repair/sdcp-contest.ipynb"
```

Each comparison restores the evidence, verifies the opening control and each player, reproduces the score, exercises the grader on damaged records, recreates the film and replays both notebooks. The last step tries the earlier reader on the saved requests until it proposes a different action. Native helper hashes and local timings can vary across builds.

```sh
check() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
    python -I -B "$dest/test_circuit.py" "$dest" .. "$KIT"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/$group.mp4" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$RANKED" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    python -I -B contrast.py "$dest" .. "$KIT" "$out/first/sdcp-contest.ipynb" "$pin" > "$dest/contrast.json"
    cmp "$group/contrast.json" "$dest/contrast.json"
}
check rematch "$rematch"
check transfer "$transfer"
python -I -B summary.py . .. "$rematch" "$transfer" > "$out/summary.json"
cmp summary.json "$out/summary.json"
```

### Collect new runs

The browser practice runtime can repeat the experiment with new timing measurements. This writes a separate registration because the opening tests record fresh timings. The same runner and judge serve both sets.

```sh
for group in rematch transfer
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

### Recheck the revised player

Keep the same shell and the restored first two groups. Rebuild the latest player and rerun all four crossing suites. I used the camera file from the earlier Quay Shift rematch to compare the lane estimates. Its archived requests are identical for both readers.

```sh
known=88615f6d6ca5612f7ecd2b9eebb26f03d41f9a8885adb451630aaeb68d0b9442
prior=ce0acd5f7aa00094bf3dc1f942f9e3b91b64227b5be0413ba3eed40146842ce9
repeat=6f721fd0d3c00996cd22c40a926b1223bdc504b00066906c7c6e61c68b322d5a
fresh=c47fefa937fee613bdbcca649850c842913f860b87786522e9e1be5ef0b6374c
python -I -B build.py "$book" "$SOURCE" "$KIT" .. "$out/latest"
cmp repair/build.json "$out/latest/build.json"
for test in traffic routes roles strips
do
    case "$test" in
        traffic|routes) script="../road-crossing/test_$test.py" ;;
        roles|strips) script="test_$test.py" ;;
    esac
    python -I -B "$script" "$out/latest/modules" "$KIT" "$out/$test-tests.json"
    cmp "repair/$test-tests.json" "$out/$test-tests.json"
done
python -I -B scan_report.py .. "$out/repair/modules" "$out/latest/modules" "$KIT" > "$out/scan-report.json"
cmp scan-report.json "$out/scan-report.json"

previous="$out/previous-set"
python -I -B ../road-crossing/prepare.py transfer .. ../road-crossing/build.json "$previous"
python -I -B "$previous/archive.py" unpack ../road-crossing/transfer/cameras "$previous"
cp ../road-crossing/transfer/registration.json ../road-crossing/transfer/controls.json "$previous/"

revisit() {
    group="$1"
    pin="$2"
    shift 2
    dest="$out/$group"
    saved="repair/$group"
    python -I -B again.py "$group" .. repair/build.json "$dest" "$@"
    python -I -B "$dest/archive.py" unpack "$saved/cameras" "$dest"
    cp "$saved/registration.json" "$dest/"
    if [ "$group" = fresh ]
    then
        cp "$saved/controls.json" "$dest/"
    else
        cmp "$saved/controls.json" "$dest/controls.json"
    fi
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$saved/results.json" "$dest/results.json"
    python -I -B "$dest/test_circuit.py" "$dest" .. "$KIT"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/$group.mp4" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$RANKED" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$out/latest/sdcp-contest.ipynb" "$dest/trial-replay.json" --registration "$pin"
}
revisit known "$known" --source "$out/rematch"
revisit prior "$prior" --source "$previous"
revisit repeat "$repeat" --source "$out/transfer"
revisit fresh "$fresh"
python -I -B outcomes.py repair .. "$known" "$prior" "$repeat" "$fresh" > "$out/outcomes.json"
cmp outcomes.json "$out/outcomes.json"
python -I -B read_rules.py "$out/latest/modules" "$KIT" repair "$out/fresh" > "$out/bindings.json"
cmp bindings.json "$out/bindings.json"
```
