# My player could win at Reversi if someone clicked Play

I put a button in front of four games my player could already play. The previous build used all 496 turns to look at them. I kept the game strategies and changed how the player starts. [Watch the four pairs](../../media/practice-demos/board-buttons/buttons.mp4)

| Game | Button | Previous | Revised |
| --- | --- | --- | --- |
| Sokoban | Play | 0 moves | Parked seven crates in 34 moves, 7.4 seconds |
| Four in a row | Start | 0 drops | Won in eight red drops, 3.75 seconds |
| Minesweeper | Start | 0 squares | Opened 69 of 80 safe squares, then used three hints. Unfinished |
| Reversi | Play | 0 moves | Won 43–21 as black in 24.5 seconds |

I added the buttons to four offline practice games and named each button in the controls. The location changed between games. Both players got the same first picture, seed, controls and time limit within each pair. I alternated which player went first. The clocks include the title. Each game ran for 20 seconds except Reversi, which ran for 40. The film holds some frames and speeds up later moves. The times above come from the 20 Hz game camera. [Paired results](comparison.json) · [Frozen cases](freeze.json)

My first check treated every Minesweeper click after Start as a square. It rejected this recording. The 33 board clicks had already opened 69 safe squares. Three more clicks used the game’s Help button. I checked the same tape with the [existing hint reader](../pictured-minefield/visible-help/score.py). Each time, both counters fell by one and one new flag persisted in two consecutive pictures. I counted those three separately. The target was 60 safe squares.

## Why it worked

The player already recognized the four boards. That was the problem. As soon as it read the rules it handed the game to a specialist. The specialist saw a title screen, looked for the board and waited.

I added a check before the first move. The controls have to name a single button, the last four pictures have to agree, input has to be idle and the board has to be absent. The player looks for the word in both light and dark text. If two plausible copies appear, it waits. Once it clicks, it waits for the matching acknowledgement, pointer position and a visible board. An existing board goes straight to its specialist. Only `agent.py` changed. [Source patch](buttons.patch) · [Build](build.json) · [Opening checks](proof.py)

My first build missed three of four off-center Start labels and clicked on all four screens with two Play labels. Some letters touched. I changed how the player groups the letters and made a second plausible match veto the click. [First attempt](first-attempt.txt) · [Parent](parent.json) · [Revised](trial.json)

I kept each title on screen for a separate 496-decision test. The parent waited all 496 times. The revised player clicked four times, once per game. I also checked two button sizes, a delay before the board appeared, Enter and Space, incomplete frames, conflicting instructions, busy controls and incorrect receipts. These tests use generated images and four existing board openings. The browser pairs use a separate [frozen setup](freeze.json).

Both builds also hit all 48 targets and made all 56 drops in the earlier pointer layouts. Two of 13 separate [pointer unit tests](../pointer-openings/test_opening.py) failed on both builds. In that older game the player clicked on “Click Start only if ready.” and waited on “Click START to begin.” Those cases are outside the installed suite.

## What I verified

The two players made 992 decisions. I checked all 3,968 camera pictures, 984 acknowledgements and every pictured move. There were zero input timeouts. Both builds made the same 596 decisions on the same 596 starter pictures. The earlier wording tests stayed at 44/48 on controls and 36/48 on objectives. The installed suite passed all 1,112 tests. [Starter comparison](stock-comparison.json) · [Controls](controls.json) · [Objectives](objectives.json) · [Tests](tests.json)

The private CPU run used 923,734 upload bytes. I matched all 36 source cells, the names of all eight compiled helpers and the returned `agent.py`. The downloaded player repeated 496 decisions on 1,984 pictures with 492 acknowledgements. I chose this version for practice and [rehearsed the submission locally](rehearsal.json). These four staged openings measure how the player gets past a title screen. A leaderboard score requires a separate ranked run. [Upload](serialization.json) · [Kaggle run](hosted.json) · [Returned code](returned-files.json) · [Local replay](local-replay.json) · [Download replay](download.json) · [Selection](selection.json)

## Reproduce the comparison

Use Python 3.12 with the organizer’s GGA 1.3 practice dependencies, Pillow, NumPy, Polars and z3-solver. Set `KIT` to the SDK directory containing `kaggle_evaluation`. From this directory with FFmpeg and libx264 available, you can recheck the complete recordings and render the film from the archived JPEGs.

```sh
out=$(mktemp -d)
tar -xf cameras.tar.xz -C "$out"
cp freeze.json "$out/"
python -I -B compare.py "$out" .. "$KIT" "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
python -I -B film.py "$out" ../../site/fonts "$out/buttons.mp4"
```

The archive contains the JPEGs the player saw, requests, actions, organizer logs and [four license notices](LICENSE). [Camera archive](cameras.tar.xz) · [Film details](film.json) · [Referee](compare.py)

To rebuild the player, first follow [the compact notebook instructions](../notebook-headroom/README.md#reproduce). Use its source directory for `SOURCE`. For live practice and replay you also need the offline assets and SDK at the paths in the [board runner](../board-starts/play.py) under `RUNS`, plus a compiler for the eight helpers.

```sh
parent=../notebook-headroom/trial/sdcp-contest.ipynb
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
setup=$(mktemp -d)
python -I -B play.py freeze "$RUNS" .. "$parent" "$book" "$setup"
cmp freeze.json "$setup/freeze.json"
ln -s "$setup/kits" "$out/kits"
python -I -B replay.py "$out" .. "$out/local.json" --local
python - "$out/local.json" local-replay.json <<'PY'
import json
import sys
from pathlib import Path

actual, recorded = (json.loads(Path(path).read_bytes()) for path in sys.argv[1:])
assert set(actual.pop("native")) == set(recorded.pop("native"))
assert actual == recorded
PY
```

The native helper hashes vary on a fresh Mac build. I checked two compilations and found a different temporary library path embedded in every binary. The check above compares the eight filenames and every other replay field, including all 34 module hashes, requests, pictures, decisions and acknowledgements.

The separate start checks use [the font identified in the report](trial.json). Pass its path with `--font` on systems without the default macOS font path. For a fresh run, use `python -I -B play.py play "$RUNS" .. "$parent" "$book" "$setup"`. The downloaded replay uses the same command as the local replay with `--local` removed and the private notebook at `$out/returned/returned.ipynb`.

[Registration](https://github.com/lucronn/sdcp/issues/377) · [Targets](protocol.md) · [Title overlay](start.html) · [Player pair](play.py)
