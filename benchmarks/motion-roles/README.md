# Eight points in every rematch. Four ties on new games.

I’m keeping [#389](../first-moves/README.md) as my practice player. The challenger needed to beat it in at least three rematches and two new games, with zero losses. It won all four rematches. On the new games, both players took the same action on **all 596 decisions**.

My official Kaggle score is **0.164** from the December 28 entry. I checked the [leaderboard](https://www.kaggle.com/competitions/generalist-gaming-agent/leaderboard) on December 29. Neither player in this comparison has a ranked score.

[Watch the rematches](https://lucronn.github.io/sdcp/#replay-4e84e9432b1d2521) · [Watch the four new games](https://lucronn.github.io/sdcp/#replay-5551fa05e189ad1c) · [Decision rule](intro.md) · [Issue #392](https://github.com/lucronn/sdcp/issues/392)

## The four new games

| Game | #389 | #392 | What both players did |
| --- | ---: | ---: | --- |
| Last Light | 5 | 5 | Tried 32 movement sequences. The first return took 10.85 seconds. |
| Flare Bay | 0 | 0 | Passed on all 149 turns. |
| Mesa Rally | 0 | 0 | Held a key 23 times. Missed every return. |
| Abyssal Ping | 0 | 0 | Skipped all 149 decisions. |

In **Last Light**, the instructions called the ball a sun. The paddle controller expected the word “ball,” so the general movement routine took over. In a separate check I replaced “sun” with “ball” in the goal. The same code then identified the left paddle and both arrow keys.

In **Mesa Rally**, the first serve went left. Both players tapped right for 50 ms and then held left for 150 ms. By frame 28, the right edge of the yellow ball was at x=175. The paddle began at x=232. Holding left for half a second in the opening test returned the ball. [Opening and both runs](transfer/cameras/silver.tar.xz)

Both shooting games stopped at the instruction reader. I called the targeting code with only the instruction fields. It returned “skip” before it needed a picture. The first sentence of **Flare Bay** puts the score before the action. In **Abyssal Ping** the instructions describe a beacon near mines, then call the target a bullseye. The player understood the click and excluded red when I gave it the controls alone. The full description failed at the first clause. Those wording checks happened after the matches.

[Scores and timings](transfer/results.json) · [#389 replay](transfer/parent-replay.json) · [#392 replay](transfer/trial-replay.json) · [Video details](transfer/film.json)

## The four rematches

| Game | #389 | #392 | Time to light all eight lamps |
| --- | ---: | ---: | ---: |
| Floe Volley | 0 | 8 | 22.75 s |
| Tideglow | 0 | 8 | 3.25 s |
| Glass Tide | 0 | 8 | 21.95 s |
| Skyfair | 0 | 8 | 3.45 s |

The score display stops at eight. The player kept aiming in the two shooting games and finished with 75 and 74 clicks. The recordings verify when the eighth point appeared. Further hits are unmeasured.

[Scores and timings](rematch/results.json) · [#389 replay](rematch/parent-replay.json) · [#392 replay](rematch/trial-replay.json) · [Video details](rematch/film.json)

## What changed

In Floe Volley the ball started 14.6% of the way across the rotated image. The old player threw away the first 16% to avoid mistaking the score for the ball. The new one checks whether two court lines run alongside both the paddle and the ball. It requires one isolated, filled disc between those lines. After the first short keypress it waits for the pictures to confirm movement. A far serve on an unmarked court can still fail this test. [Serve tests](test_far_serve.py)

Tideglow described a pearl in one sentence and red mines that briefly freeze clicks in another. I split the action, target, danger and consequence into separate parts. The player checks both instruction fields for a previously unseen name, then looks for one moving object of that color. It predicts where to click and checks whether a danger could reach that point during input delay. Conflicting goals and unsupported conditions cancel the shot. [Instruction tests](test_roles.py) · [Changes to both modules](controls.patch)

In Skyfair, the rim and center of the same bullseye sometimes appeared as two objects. The first pilot scored **6/8**. I now check whether one component fits inside the other and whether their movement predicts the same click. The second pilot scored **8/8 in 3.45 seconds**. Both pilots scored eight in the other three games. These are development runs on known games. [First pilot](pilot.json) · [Second pilot](second.json)

## What a single missing number changed

I used the same twelve made-up words and the same two recorded views as [the previous experiment](../motion-binding/README.md). I asked for eight of an object, then for the object without a count. The correct response here means matching the coordinates of the original successful opening click.

| Wording on the same four pictures | #391 | #392 |
| --- | ---: | ---: |
| Count included | 24/24 | 24/24 |
| Count omitted | 0/24 | 24/24 |
| Correctly withheld on controls | 120/120 | 120/120 |

The controls changed the name, made the click conditional, prohibited it, froze the pictures or dropped a frame. These are repeated variations on two inputs, outside the eight-game selection. [Method](wording.py) · [#391](prior-names.json) · [#392](trial-names.json)

## Checks on earlier play

I regraded 27 winning recordings, including the five wins from #391 and both warehouse recordings where the camera caught a move one frame apart. The challenger reproduced all 4,023 decisions from 16,092 pictures and 3,996 receipts. The slowest original round trip took 119.679 ms. The slowest replay with validation took 42.79 ms. [Regrade and replay](history.py) · [Results](history.json) · [#391 control](replay-391.json)

The two builds produced the same notebook. All 1,112 installed tests and 182 regression tests passed. It matched 447 puzzle actions. It also matched 596 actions and corresponding decision pictures on the four organizer starters. [Build](build.json) · [Installed suite](tests.json) · [32 regression suites](regressions.json) · [Puzzles](retention.json) · [Starter comparison](stock-comparison.json)

## Aiming under time pressure

| Test | #389 hits | #392 hits | Median time to aim | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 27.55 → 9.54 ms | 43.43 → 10.64 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 48.31 → 11.27 ms | 56.15 → 11.93 ms |

I measured time to choose a shot on fixed inputs. The two-hazard median fell by 77%. Both players passed all 2,352 control checks, avoided forbidden hits and met the 200 ms deadline in the accepted runs.

My first #389 two-hazard run overlapped other work and missed five deadlines. It scored 988 hits. I kept the [original log](late-parent-targets.json.xz) and repeated it under lower load. The player returned the same 3,024 actions. Two extra shots arrived in time to count. [Regraded timings](aim.json) · [Accepted logs](aim-logs/)

## How I measured it

I compared #392 with #389, the player that won the last practice selection. The leaderboard entry is an earlier notebook. The previous four new games became rematches for development. Three independent coding agents wrote [the next four games](games/) after I [froze both notebooks](https://github.com/lucronn/sdcp/issues/392#issuecomment-8175553570). They knew the two game types, the display and how to score. They worked without access to player code or feedback. Each opening check earned exactly one point from a single action. I published [the seeds, order and hashes](https://github.com/lucronn/sdcp/issues/392#issuecomment-8175613312) before the first match.

Both players got the same instructions and seed, 30 seconds of game time and four 640 × 400 pictures per decision. The organizer’s practice runner recorded each response. I checked that both views matched through the first differing decision, read the eight score lights in every frame and checked the receipt for each previous action. The two types of game and the shared scoring display make this a narrow test of transfer. These games are separate from Kaggle’s hidden evaluation.

All 16 runs produced 149 decisions each. The longest response took 24.554 ms against a 200 ms limit. I replayed 2,384 decisions from 9,536 pictures and 2,368 receipts. I restored 4,086 files for the rematches and 4,029 for the new games. Both sets of grades matched byte for byte. The six checks on the restored data passed. I checked the [local upload format](serialization.json) and stopped at the practice selection.

[Rematch settings](rematch/registration.json) · [New game settings](transfer/registration.json) · [Rematch openings](rematch/controls.json) · [New openings](transfer/controls.json) · [Original files](authors.json) · [Selection](selection.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit are sufficient to verify the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=a23ad746b0190b6b2261a181d0091a492c596680b7521b09cbe698acf00b9d10
transfer=7cc6e8408e97adb4616fa97280b1978815b44a1b983ca70969473b344509d708

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore rematch "$rematch"
restore transfer "$transfer"
python -I -B "$out/rematch/test_circuit.py" "$out/rematch" .. "$KIT"
python -I -B "$out/transfer/test_circuit.py" "$out/transfer" .. "$KIT"
python -I -B select.py . ../motion-binding "$rematch" "$transfer" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. Each archive contains the opening control, both players’ camera data and the organizer's receipts. The registered pairs supply all of the accepted observations. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. Set `PRIOR` to the [#391 notebook](../motion-binding/README.md#rebuild-and-replay) to verify both wording reports. The videos use FFmpeg with libx264.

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

python -I -B history.py .. "$KIT" "$book" "$out/history.json"

replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$PARENT" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
}
replay rematch "$rematch"
replay transfer "$transfer"
python -I -B wording.py .. "$KIT" "$PRIOR" ../motion-binding/build.json "$out/prior-names.json"
python -I -B wording.py .. "$KIT" "$book" build.json "$out/trial-names.json"
```

Compare the per-game requests, tools and arguments. Native binary hashes can vary with the compiler. The recordings use Playwright 1.60.0 and Chrome 148.0.7778.96. To run a new browser comparison, use an empty output folder and generate a new registration after the opening checks. Each recording has its own timings.

```sh
play="$out/new"
python -I -B prepare.py transfer .. build.json "$play"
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
python -I -B ../motion-controls/aim_check.py .. ../first-moves/build.json build.json "$out" "$out/aim.json"
cmp aim.json "$out/aim.json"
```

To collect new timings, run the two commands below sequentially for each build. Use the parent’s build directory in place of `$out/trial` for the other half of the pair and keep the outputs separate. The [starter comparison](../motion-controls/stock.py) uses the organizer's four-game practice output and the [scored notebook archive](../falling-blocks/bar-redraw/mac-entry-archive.json). It reads the original release and build mode from the parent manifest, then runs the existing [comparison](../unfamiliar-game-coverage/verify_stock.py).

```sh
python -I -B ../clear-shots/trials.py "$out/trial" "$KIT" .. "$out/shots.json" --seed 8329476325965810877
python -I -B ../hazard-colors/trials.py "$out/trial" "$KIT" .. "$out/targets.json" --seed 7089810177980130170
```
