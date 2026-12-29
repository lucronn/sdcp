# Eight stars in eight clicks

In [the last run](../visible-controls/), SDCP spent 30 seconds waiting for a ball to move. The game was waiting for SDCP to serve.

I taught it to check whether moving the paddle starts play. It now serves and returns the ball eight times. The same problem showed up in a shooting game. SDCP had to hit the first target to start the clock. Once I fixed that, it hit all eight stars and kept clicking the lettering on the victory screen. The pilot used 68 clicks. The frozen player used eight.

[Watch the four rematches](https://lucronn.github.io/sdcp/#replay-df324a0049a6e22a) · [Watch the four new games](https://lucronn.github.io/sdcp/#replay-02ad5e441dd8f65f) · [Watch the original six](https://lucronn.github.io/sdcp/#replay-f9a971769b7f036a)

## What transferred

I froze the player before three other coding agents wrote these four games. The two puzzle skills transferred. The two motion skills still depend too much on how someone writes the instructions.

| New game | #385 | #389 | What happened |
| --- | ---: | ---: | --- |
| Prism Exchange | 0 | 8 | Eight drags cleared eight boards. |
| Dock Shift, orange crate | 0 | 8 | 31 key presses delivered eight crates. |
| Neon Squash | 0 | 0 | Both players tried 32 generic movement sequences and missed every return. |
| Ion Drift | 0 | 0 | Both players waited for all 149 decisions. |

In Neon Squash, the player read “move the paddle left or right” as two conflicting paddle locations. In Ion Drift it rejected the target description before looking for cyan pixels. The score display, the aiming tip and the X on the mines each tripped the instruction reader. A separate control program scored on its first try in each game.

[New games](games/) · [Opening checks](unseen/controls.json) · [Scores](unseen/results.json) · [Decision paths](unseen/trial-replay.json) · [Video details](unseen/film.json)

## The ten games used for development

| Game | Selected player #385 | Experiment #388 | #389 |
| --- | ---: | ---: | ---: |
| Tide Rally | 0 | 0 | 8 |
| Sunken Stars | 0 | 0 | 8 |
| Prism Pact | 0 | 0 | 8 |
| Dock Shift, yellow crate | 0 | 0 | 8 |
| Breakwater Rally | 0 | 8 | 8 |
| Aurora Range | 0 | 8 | 8 |
| Jewel Trays | 0 | 8 | 8 |
| Night Shift Freight | 3 | 8 | 8 |
| Parcel Dash | 0 | 0 | 0 |
| Orchard Ferry | 0 | 0 | 0 |

The cameras show eight lights per game. A lit lamp counts one successful return, hit, board, delivery or crossing. Two authors picked the title Dock Shift. Their instructions, colors, layouts and HTML hashes differ. The folder named `fresh` holds the four games that were new in #388. The four new games in this experiment are in `unseen`.

[Rematches](fresh/results.json) · [Original six](known/results.json) · [Earlier four](../visible-controls/fresh/results.json) · [Earlier six](../visible-controls/known/results.json) · [Rematch video](fresh/film.json) · [Original video](known/film.json)

## What changed

- A stationary ball and a visible paddle can justify one short serve when the controls say movement starts play. The player then checks for motion.
- The player follows the target across four pictures and estimates where to click. It checks the path of nearby hazards over the input delay. A stationary letter on the victory screen fails the motion check.
- Colored text above the jewel board used to look like an extra row. The player now checks that pieces also line up in columns. It accepts swaps along either axis when the rules allow both.
- The crate solver uses the repeated floor and wall colors around the board. It can plan a push even when a wall has gaps along the perimeter.

I tried two new descriptions of each opening. The pilot waited seven times and used a generic move once. After the changes, each pair of descriptions produced the same action and parameters on the recorded first picture. Those eight checks measure the first move only.

[Source changes](controls.patch) · [Pilot](pilot.json) · [Descriptions](wordings.json) · [First attempt](pilot-openings.json) · [New openings](openings.json)

## How I checked it

I restored all ten earlier games and regraded them. The old reports matched byte for byte. I reused their #385 runs and opening checks and played #389 on the same seeds. After the [freeze](https://github.com/lucronn/sdcp/issues/389#issuecomment-8174246462), the three authors got the game mechanics, screen size, clock and score display. I posted the [new registration](https://github.com/lucronn/sdcp/issues/389#issuecomment-8174281280) after verifying the opening controls and before either player ran. On the new games I alternated which player went first.

Each player got 30 seconds per game and one seed. The local GGA browser supplied the instructions, input feedback and four 640 × 400 JPEGs every 200 ms. I checked that the pictures matched through the first different decision. The videos show both players at 4× speed and the six-second opening check at normal speed.

Across 28 runs, replay matched **4,172 decisions**. I verified 16,688 picture samples and 4,144 receipts. The slowest reply took 74.756 ms against a 200 ms deadline. I restored the three recording sets into empty directories and reproduced all three score reports byte for byte.

[Authors’ file hashes](authors.json) · [Original settings](known/registration.json) · [Rematch settings](fresh/registration.json) · [New settings](unseen/registration.json) · [Original replay](known/trial-replay.json) · [Rematch replay](fresh/trial-replay.json)

## Practice decision

The [registered rule](intro.md) required gains on three of the four rematches and two of the four new games, with every earlier score protected. #389 improved four rematches and two new games. All 135 regression checks across 25 suites passed. The installed build passed 1,112 tests, the rebuilt notebook was identical, and the four organizer starters matched 596 decisions and 596 pictures.

[Build](build.json) · [Regression checks](regressions.json) · [Installed tests](tests.json) · [Starters](stock-comparison.json) · [Earlier puzzles](retention.json) · [Selection](selection.json)

I selected #389 for local practice. It has a weakness in a separate test with two hazards. It hit 990 of 1,008 targets and passed on 18. #385 hit 1,003. The median time on those shots rose from 11 ms to 45 ms. Both players avoided every forbidden target.

I also ran the two aiming tests alongside other jobs. One of 504 replies in the short test and six of 3,024 in the larger test exceeded 200 ms. That cost two hits. I kept both failures and repeated each test separately with the same pictures. The actions and coordinates matched, all replies arrived on time and the player hit 168 of 168 and 990 of 1,008. It also made all 120 optimal tile swaps. [All runs and late replies](compatibility.json)

Kaggle completed a private offline CPU save. The download preserved all 36 cell sources, the five changed Python outputs and eight compiled helpers. Running the downloaded code locally reproduced 2,086 decisions in these games plus all 447 earlier puzzle decisions. The submission rehearsal used a simulated request.

I submitted this player to Kaggle on December 29 as entry **60649316**. It scored **0.161**. My December 28 entry, 60604440, kept the higher public score of **0.164**. [Both scores and standings](leaderboard.json) · [Issue #389](https://github.com/lucronn/sdcp/issues/389#issuecomment-8185766603)

[Upload](serialization.json) · [Private save](hosted.json) · [Returned sources](returned-files.json) · [Original six](known/download.json) · [Rematches](fresh/download.json) · [New four](unseen/download.json) · [Puzzle replay](download.json) · [Rehearsal](rehearsal.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit are sufficient to verify the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
known=4af64a85330ff02d16e05e6c5fd0c788ea4205c0094304be487788af074d657e
fresh=72fac103db3423dc0247f9e0ab272963d5fe2d5db0c894d19986a2dcbc7775d0
unseen=46005126152db83b99b7a8965da91dd92ca8e50ae3c45c6fc7110f1dbbf164a7

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    shift 2
    python -I -B prepare.py "$group" .. build.json "$dest" "$@"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore known "$known" --with-parent "$KIT"
restore fresh "$fresh" --with-parent "$KIT"
restore unseen "$unseen"
python -I -B "$out/known/test_circuit.py" "$out/known" .. "$KIT"
python -I -B select.py . ../visible-controls "$known" "$fresh" "$unseen" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. For the first ten games, it restores the parent and opening records from [#388](../visible-controls/), runs that judge and verifies the original report. Each new archive adds only the challenger’s run. The four newest archives contain all three runs. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#385 notebook](../number-instructions/README.md#reproduce) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. The last step uses FFmpeg with libx264.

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
python -I -B wordings.py "$out/trial/modules" "$KIT" "$out/archive" "$out/openings.json"
python -I -B ../visible-controls/retention.py .. "$KIT" "$book" "$out/retention.json"

replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$PARENT" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
}
replay known "$known"
replay fresh "$fresh"
replay unseen "$unseen"
```

Compare the per-game requests, tools and arguments. Native binary hashes can vary with the compiler. The recordings use Playwright 1.60.0 and Chrome 148.0.7778.96. To run a new browser comparison, use an empty output folder and generate a new registration after the opening checks. Each recording has its own timings.

```sh
play="$out/new"
python -I -B prepare.py unseen .. build.json "$play"
python -I -B "$play/circuit.py" prove "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/controls.json" --controls
python -I -B "$play/circuit.py" freeze "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$play/registration.json")
python -I -B "$play/circuit.py" play "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/results.json" --registration "$pin"
```

To repeat the three extra diagnostic runs, use the same seeds. Run each in its own process. The [starter comparison](stock.py) uses the organizer's four-game practice output and the [scored notebook archive](../falling-blocks/bar-redraw/mac-entry-archive.json). It reads the original release and build mode from the parent manifest, then runs the existing [comparison](../unfamiliar-game-coverage/verify_stock.py).

```sh
python -I -B ../clear-shots/trials.py "$out/trial" "$KIT" .. "$out/shots.json" --seed 8329476325965810877
python -I -B ../hazard-colors/trials.py "$out/trial" "$KIT" .. "$out/targets.json" --seed 7089810177980130170
python -I -B ../tile-swaps/trials.py "$out/trial" "$KIT" .. "$out/swaps.json" --seed 6086201913696396019
```
