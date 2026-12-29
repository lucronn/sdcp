# Faster aim, two wins and four games spent watching

I kept #389 as my practice player. Its challenger #390 went from zero to eight points in both games I was trying to fix. Then both players waited out all four games written after the freeze. The rule required improvements in two of those four. One earlier game also failed the picture check. My Kaggle score is **0.164**. [Selection](selection.json) · [Issue #390](https://github.com/lucronn/sdcp/issues/390)

| Practice run | #389 | #390 | Result | Watch |
| --- | ---: | ---: | --- | --- |
| [Neon Squash, Ion Drift and two puzzles](unseen/results.json) | 2/4 | 4/4 | Both losses became 8/8 wins | [Rematches](https://lucronn.github.io/sdcp/#replay-e21768a0521ec41c) |
| [Games written after the freeze](motion/results.json) | 0/4 | 0/4 | 596 skips per player | [New games](https://lucronn.github.io/sdcp/#replay-14f1cb2af699dba6) |
| [Original six](known/results.json) | 4/6 | 4/6 | Six ties | [Original games](https://lucronn.github.io/sdcp/#replay-3393ee50c2484713) |
| [Second set](fresh/results.json) | 3/3 | 3/3 | Three ties and one excluded game | [Second set](https://lucronn.github.io/sdcp/#replay-af9382cbee40fc24) |

Fractions count valid games with at least one point. Each scoring player earned all eight points. Across the 17 valid comparisons, #390 won two and tied 15. That gives it 11 games with points against nine for #389. Each game used one seed.

## What got faster

The old aiming code expanded each hazard by scanning a five-by-five square around every pixel in its mask. I split that into a horizontal pass and a vertical pass that produce the same maximum. I also separated bright targets from large areas of the same color, screened out faint JPEG fringes and kept the checks for hazards during input delay. [Code](controls.patch) · [Filter tests](test_expansion.py)

| Same pictures and instructions | Hits before | Hits after | Median before → after | 95th percentile before → after |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 25.37 → 9.72 ms | 28.18 → 10.47 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 44.94 → 11.21 ms | 57.89 → 12.25 ms |

I ran each packaged player separately. On two-hazard shots the median fell to a quarter of the old time. I required a median under 22.5 ms and below half the earlier median, 168 single-hazard hits and at least 990 two-hazard hits. All 7,056 replies, including blocked and withheld controls, came in under 200 ms. Neither player hit a forbidden target. [Measurements](aim.json) · [Original logs](aim-logs/) · [Regrader](aim_check.py)

## Why the two rematches changed

- In Neon Squash I separated the direction a paddle moves from the side of the court it guards. The player could start the game and return eight balls. [Direction tests](test_direction.py)
- In Ion Drift the player can now read a targeting instruction alongside scoring rules and warnings. My first version hit six orbs. A dim strip of sky and the seventh orb shared a color. Looking for the brighter center in that region got the player to eight hits in eight clicks. [Pilot](pilot.json) · [Instruction tests](test_clauses.py) · [Replay](unseen/trial-replay.json)

## Why it sat still in the new games

I froze both notebooks before three other coding agents wrote these games. An independent opening program had to earn a point in each game. The Sky Snap example initially clicked where the balloon had been before the 15-second warmup. Its author corrected the example click and the next run earned a point. I registered the games, seeds and player order before running either player. [Freeze](https://github.com/lucronn/sdcp/issues/390#issuecomment-8174667859) · [Registration](https://github.com/lucronn/sdcp/issues/390#issuecomment-8174736716) · [Opening checks](motion/controls.json) · [Files](authors.json)

| Game | Where #390 stopped |
| --- | --- |
| Wallball | It found the keys, then mistook a thin border for a second possible paddle. It needed one clear paddle to serve. |
| Breakwater | It missed “Hold Left or Right to move” because the directions came before the verb and the instructions omitted “arrow”. |
| Orbit Relay | It rejected the sentence about lighting all eight lamps before it got to the target. Its color list also lacks mint. |
| Sky Snap | It recognized green, then rejected the part about the balloon changing altitude. |

The replay records the decision paths and instruction readers. Each player returned 149 skips per game. [Old player](motion/parent-replay.json) · [New player](motion/trial-replay.json) · [Game sources](games/)

## The excluded game

The two Dock Shift games have different graphics. In the yellow-crate version in the second set, each player earned eight points and made the same 149 decisions. The camera caught the crate moving down at frame 312 for #390 and 313 for #389. I required matching pictures through the first different decision. With identical controls, that meant all 596 pictures. The same frame differed in all five attempts. The orange-crate version in the rematches passed. [Rejected comparison](fresh/results.json) · [Earlier attempts](retries.json)

The registered judge rejects the yellow-crate pair. The [diagnostic report](rejected.py) requires that rejection, checks each player's recording, lists the differing frames and marks the video. The [selector](select.py) excludes the game and fails that set. In Night Shift Freight two earlier trials also differed by one picture each. The third had a full match. I kept the attempts and repeated the same settings.

## Checks

- All 5,364 recorded decisions replayed exactly against each player's own inputs, including the excluded pair. The records cover 21,456 pictures and 5,328 action receipts. All replies met the deadline. Every archive restored byte for byte, including the exclusion. The comparison uses 640 × 400 pictures at 20 Hz with one decision every four frames. [Original six](known/trial-replay.json) · [Second set](fresh/trial-replay.json) · [Rematches](unseen/trial-replay.json) · [New games](motion/trial-replay.json)
- Both builds of #390 produced the same notebook. It passed 1,112 installed tests and 151 regression checks in 28 suites. The local serialization check produced 973,112 bytes. [Build](build.json) · [Installed tests](tests.json) · [Regressions](regressions.json) · [Serialization](serialization.json)
- I reproduced 447 earlier puzzle decisions. The four official practice starters matched the scored copy on all 596 controls and all 596 pictures. [Puzzle check](retention.json) · [Starters](stock-comparison.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit are sufficient to verify the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
known=cb63274bfca6ec910c102d6e890d371dd33e981ce2a5dea30afc5c2b222b7008
fresh=4b56129e946148a846ea6e175cf08b73a65cc27b0b217db1e3f2cfcb2f29c8bc
unseen=3d2d0e230fd913e2084a2ede3625c610aabaa2a5e428bf79c2549ce7b6a51d01
motion=c7c55e52d20696527857fb6bb98b44e6f71dbe336aae37897cc17d8f6acf6aa8

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    shift 2
    python -I -B prepare.py "$group" .. build.json "$dest" "$@"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    judge="$dest/grade.py"
    if [ "$group" = fresh ]; then
        judge=rejected.py
    fi
    python -I -B "$judge" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore known "$known" --with-parent "$KIT"
restore fresh "$fresh" --with-parent "$KIT"
restore unseen "$unseen" --with-parent "$KIT"
restore motion "$motion"
python -I -B "$out/known/test_circuit.py" "$out/known" .. "$KIT"
python -I -B select.py . ../first-moves "$known" "$fresh" "$unseen" "$motion" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. For the first fourteen games, it restores the parent and opening records from [#389](../first-moves/), runs that judge and verifies the original report. Each new archive adds only the challenger’s run. The four newest archives contain all three runs. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. The last step uses FFmpeg with libx264.

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
mkdir -p "$out/archive"
for setname in known fresh
do
    dest="$out/archive/$setname"
    python -I -B ../visible-controls/prepare.py "$setname" .. ../visible-controls/build.json "$dest"
    python -I -B "$dest/archive.py" unpack "../visible-controls/$setname/cameras" "$dest"
done
python -I -B regressions.py .. "$out/trial/modules" "$KIT" "$out/archive" "$out/regressions.json"
python -I -B ../visible-controls/retention.py .. "$KIT" "$book" "$out/retention.json"

replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$PARENT" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    if [ "$1" = fresh ]; then
        python -I -B rejected.py "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin" --film
    else
        python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
    fi
}
replay known "$known"
replay fresh "$fresh"
replay unseen "$unseen"
replay motion "$motion"
```

Compare the per-game requests, tools and arguments. Native binary hashes can vary with the compiler. The recordings use Playwright 1.60.0 and Chrome 148.0.7778.96. To run a new browser comparison, use an empty output folder and generate a new registration after the opening checks. Each recording has its own timings.

```sh
play="$out/new"
python -I -B prepare.py motion .. build.json "$play"
python -I -B "$play/circuit.py" prove "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/controls.json" --controls
python -I -B "$play/circuit.py" freeze "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$play/registration.json")
python -I -B "$play/circuit.py" play "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/results.json" --registration "$pin"
```

### Recheck the aim measurements

Each compressed report contains the original picture hashes, geometry and responses. Regrade them on the same Python and Pillow versions.

```sh
for log in aim-logs/*.json.xz
do
    xz -dc "$log" > "$out/$(basename "$log" .xz)"
done
python -I -B aim_check.py .. ../first-moves/build.json build.json "$out" "$out/aim.json"
cmp aim.json "$out/aim.json"
```

To collect new timings, run the two commands below sequentially for each build. Use the parent’s build directory in place of `$out/trial` for the other half of the pair and keep the outputs separate. The [starter comparison](stock.py) uses the organizer's four-game practice output and the [scored notebook archive](../falling-blocks/bar-redraw/mac-entry-archive.json). It reads the original release and build mode from the parent manifest, then runs the existing [comparison](../unfamiliar-game-coverage/verify_stock.py).

```sh
python -I -B ../clear-shots/trials.py "$out/trial" "$KIT" .. "$out/shots.json" --seed 8329476325965810877
python -I -B ../hazard-colors/trials.py "$out/trial" "$KIT" .. "$out/targets.json" --seed 7089810177980130170
```
