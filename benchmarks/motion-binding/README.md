# From zero to eight on four rematches and one new game

I kept #389 as my practice player. The challenger won all four rematches, then won **one of four** games written after the freeze. I had set a minimum of three rematches and two new wins with no losses. The contest score is still **0.164**. I checked the local upload format only. [Selection](selection.json) · [Rule](intro.md) · [Serialization](serialization.json) · [Issue #391](https://github.com/lucronn/sdcp/issues/391)

| Game | #389 | #391 | Time to score eight |
| --- | ---: | ---: | ---: |
| Wallball | 0 | 8 | 24.35 s |
| Orbit Relay | 0 | 8 | 4.70 s |
| Breakwater | 0 | 8 | 20.95 s |
| Sky Snap | 0 | 8 | 4.75 s |
| **New games** | | | |
| Floe Volley | 0 | 0 | — |
| Tideglow | 0 | 0 | — |
| Glass Tide | 0 | 8 | 21.95 s |
| Skyfair | 0 | 0 | — |

[Watch the rematches](https://lucronn.github.io/sdcp/#replay-e717df1c78a4ff30) · [Watch the new games](https://lucronn.github.io/sdcp/#replay-81f888d762fbdad4) · [Rematch measurements](rematch/results.json) · [New game measurements](transfer/results.json)

## What I tested

I compared two offline notebooks in the GGA 1.3 practice runner. I kept #389 as the reference. I built #391 twice from that notebook using a [patch to two modules](controls.patch). The builds had the [same SHA-256](build.json). Both players received four 20 Hz JPEGs per decision plus the instructions, current control state and prior receipt. A reply could request one action. The recorder checked the 200 ms limit.

I first measured the four games that both players in [#390](../motion-controls/) had skipped. The development build scored eight on each. Those four games count as rematches. After I [froze the notebooks](https://github.com/lucronn/sdcp/issues/391#issuecomment-8175111413), three separate coding agents wrote [four more games](games/) from briefs that specified paddle and aiming tasks, timing, a common eight-light display and a one-point opening test. They chose the artwork, rules, words and layouts. This tests transfer within two game types. The four new games are a small sample. [Pilot](pilot.json) · [Author file hashes](authors.json) · [Registration before first play](https://github.com/lucronn/sdcp/issues/391#issuecomment-8175147443)

A separate program earned exactly one visible point in every opening test. Each frozen player then had 30 seconds per game on the same seed. I checked matching camera pictures through the first different action, read the score lights and checked each receipt. These original games lack an organizer score reader. The videos show the lights, the actual input requests and the opening control. [Registered rematches](rematch/registration.json) · [Registered new games](transfer/registration.json) · [Opening tests](transfer/controls.json)

## Why three games got zero

- In Floe Volley the player understood the arrow keys. When I replayed the first image, the player found one paddle, but a rule excluded the first 16% of the rotated court. The ball was 58.5 pixels from the edge of a 400-pixel image. The cutoff was 64. The player waited for movement in a game that starts on the first keypress. [Court filter](controls.patch#L213) · [Instructions](games/north.json)
- Tideglow asked the player to catch a pearl as it ricocheted through a reef. The reader rejected that sentence. It can learn a new object name when a numbered goal repeats it. This goal had no count. [Instructions](games/east.json)
- Skyfair gave a clear target, then added “to light the lamps.” The reader rejected that clause. It also missed the wording for a brief stun in the warning about red discs. Both aiming games stopped before tracking a target. [Instructions](games/west.json) · [Recorded decisions](transfer/trial-replay.json)

### A narrower test of unfamiliar names

After the comparison I changed the names in the instructions for the first four pictures of Orbit Relay and Sky Snap. I used the freeze URL to generate 12 invented names that occur in neither notebook. For each name I supplied a click command and a matching goal, such as “Hit eight green …”. On those two views #391 made the same click as for “target” in **24 of 24** cases. Both coordinates also matched its original click. #389 skipped all 24. With the generic label #389 clicked on the green balloon and skipped the mint target.

Both players withheld all 72 control clicks when the names disagreed, the pictures were stationary or a frame was missing. The result depends on a counted goal. Tideglow shows the limit of that approach. These are variations on two recorded inputs, excluded from selection. [Method](labels.py) · [#389](parent-labels.json) · [#391](trial-labels.json)

## Timing and replay

I excluded two Sky Snap recordings for incomplete clocks. In the first, frame 532 had already rendered when the response to frame 528 arrived after 167.918 ms. The runner recorded 148 of 149 decisions. The next attempt recorded 134, with five responses over 200 ms and a maximum of 471.689 ms. Both ran alongside other games. I kept their logs and repeated only that player with the same settings on its own. It returned all 149 replies with a maximum of 34.27 ms. [First clock](attempt-1/practice.json) · [First replies](attempt-1/turns.jsonl) · [Second clock](attempt-2/practice.json) · [Second replies](attempt-2/turns.jsonl)

In the accepted runs the maximum round trip was 133.188 ms. The players saw identical pictures through the first different move for five games and for all 596 frames of each tie. I replayed all 2,384 decisions from 9,536 pictures and 2,368 receipts. Both replays matched every action and its arguments. I restored 6,030 files from the eight archives and got byte-identical scores for both comparisons. [Rematch baseline](rematch/parent-replay.json) · [Rematch challenger](rematch/trial-replay.json) · [New baseline](transfer/parent-replay.json) · [New challenger](transfer/trial-replay.json)

## Retained behavior

The challenger matched all 447 puzzle actions. In four starter runs it matched the scored copy on 596 actions and 596 corresponding images. The starter readings were 168, 9, 29 and 590 in their respective game units. The installed suite ran 1,112 tests with zero skips. All 164 focused and inherited tests passed. [Puzzles](retention.json) · [Starters](stock-comparison.json) · [Installed tests](tests.json) · [Regression checks](regressions.json)

In the previous warehouse comparison a crate changed position one frame earlier in one recording. I regraded each successful run against its own pictures. This retained both warehouse paths. Across all 22 successful recordings #391 reproduced 3,278 actions from 13,112 pictures and 3,256 receipts. The longest original round trip was 74.756 ms. The slowest replay including validation took 15.19 ms. These are checks on previous play. [History](history.json) · [Replay code](history.py)

As a check on the method I ran the same data through #390, which matched all 3,278 actions. #389 differed on 72 paddle turns and eight targeting turns. One #389 replay also took 372.976 ms on frame 436 of an older aiming game. [#390 control](replay-390.json) · [#389 control](negative-389.json)

| Fixed aiming exercise | #389 hits | #391 hits | Median time #389 → #391 | 95th percentile #389 → #391 |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 26.11 → 10.00 ms | 34.53 → 12.55 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 48.67 → 13.13 ms | 67.09 → 20.53 ms |

The challenger withheld six shots in the two-hazard exercise. Both players passed all 2,352 controls apiece with zero forbidden hits and zero late replies on these fixed draws. [Aim measurements](aim.json) · [Compressed logs](aim-logs/)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit are sufficient to verify the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=54127666e5c6510ee8d3ec9263eaff56d64c030e4e36930506d4acacc1f56c0f
transfer=7c2d96b3fa7ba3edb43afb32d87de088297aa550441c955b92860ae5d9aa8fc8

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
python -I -B select.py . ../motion-controls "$rematch" "$transfer" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. Each archive contains the opening control, both players’ camera data and the organizer's receipts. The two rejected Sky Snap attempts are outside the graded archives. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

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
python -I -B labels.py "$out/rematch" .. "$KIT" "$PARENT" "$out/parent-labels.json"
python -I -B labels.py "$out/rematch" .. "$KIT" "$book" "$out/trial-labels.json"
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
