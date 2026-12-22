# When the corner gives you a two

**69 safe squares on the calibration board. One on each unseen board. Zero wins.** The current download opened zero on all three boards. Each board had 100 squares and 20 mines. The six runs each received all 299 decisions. [Watch the 25.2-second comparison](minefield.mp4) · [Jump to the unseen opening](minefield.mp4#t=13.6) · [Registered release test](registration.md)

| Original game | Practice seed | Release open | Trial open | Proved clicks after opening | Scorecards and picture | Original archives |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Calibration | 1377833137 | 0 | 69 | 32 | [Release](release-a/score.json) · [Trial](trial-a/score.json) · [Last picture](trial-a/finish.jpg) | [Release](release-a/game.tar.gz) · [Trial](trial-a/game.tar.gz) |
| Unseen B | 1806511220 | 0 | 1 | 0 | [Release](release-b/score.json) · [Trial](trial-b/score.json) · [Last picture](trial-b/finish.jpg) | [Release](release-b/game.tar.gz) · [Trial](trial-b/game.tar.gz) |
| Unseen C | 2094413879 | 0 | 1 | 0 | [Release](release-c/score.json) · [Trial](trial-c/score.json) · [Last picture](trial-c/finish.jpg) | [Release](release-c/game.tar.gz) · [Trial](trial-c/game.tar.gz) |

On the calibration board, the opening click uncovered 37 squares by 0.8 seconds. The next click came at 1.0 seconds. The trial made 32 clicks after the opening. For each one, the independent checker ruled out a mine using the clues in the preceding picture, then found that square open in a later picture. The two unseen seeds both produced a blue 2 in the corner. Any of its three neighbors could be a mine. All 1,196 timestamped pictures matched between those two trial runs. The hidden layouts were unobserved. [Each proved click and its picture](trial-a/score.json) · [Side-by-side results](outcomes.json)

The registered test required one fresh win. I kept the existing release. A fresh build of each notebook reproduced all 1,794 recorded decisions across the six games. [Replay verification](replays.json) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/moving-card-prints)

## What the player saw

The organizer supplied a 900 × 760 JPEG four times per decision, the game's short written rules, and a receipt for the previous control. The trial found the raised grid from its edges, read the shapes of the numbers on open squares, and checked which neighbors could still contain mines. After the opening guess it waited for an acknowledged click and a visible change before trying another square. The game name, seed and hidden board were unavailable to the player. [Trial source](minefield.py) · [Rebuildable notebook](trial.ipynb) · [Fixture and written rules](fixture.json)

The separate checker read printed colors and tile borders from the original JPEGs. For every click after the opening, it asked whether **any** arrangement consistent with the numbers could put a mine on that square. It also checked the input receipt and located the first later picture showing the square open. The final check used the 20 flags printed below the board. The game returned an empty raw organizer score and the saved submission row contained zero, so the tables count visibly open squares. [Independent checker](verify.py) · [Registration before either held-out game](https://github.com/lucronn/sdcp/issues/102#issuecomment-7931664770)

## Reproduce the comparison

Run these commands from the repository root in a Python 3.12 environment with Git and FFmpeg. The first command installs the separate checker. The archived verification re-reads all six original game files, including their Parquet rows. The film check compares 18 encoded panels with the original pictures.

```sh
python -m pip install 'Pillow==13.0.0' 'numpy==2.5.5' 'polars==2.2.0' 'z3-solver==4.15.4.0'
study=benchmarks/pictured-minefield
python "$study/outcomes.py"
python "$study/movie.py" --check
work=$(mktemp -d)
curl -fL https://github.com/lucronn/sdcp/releases/download/moving-card-prints/practice-source.tar.gz -o "$work/source.tar.gz"
python "$study/rebuild.py" "$work/source.tar.gz"
```

To replay the decisions or play fresh games, install the pinned organizer dependencies and the native C/C++ and JPEG development tools. The staging script verifies the organizer files and downloads the original released notebook and its practice runner. New play writes to a new working directory. The archived captures travel with this repository.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python -m playwright install --only-shell chromium
python benchmarks/submission-output/public-roster/hosted-linux/prepare.py "$work/organizer"
python "$study/prepare.py" "$work/organizer/kit" "$work/minefield-kit"
python "$study/replay.py" "$work/minefield-kit" "$work/organizer/sdcp-contest.ipynb"
python "$study/play.py" "$work/organizer/source" "$work/minefield-kit" \
  "$work/organizer/sdcp-contest.ipynb" "$study/trial.ipynb" "$work/new-games" \
  release-a release-b trial-b trial-c release-c trial-a
```

The games ran on an Apple M4 Mac with Chromium 148.0.7778.96. The fixture is Faisal Akhtar’s MIT-licensed Minesweeper, captured from the pinned upstream version. [Upstream source](https://github.com/faisalAkhtar/minesweeper/tree/9c005702e1477741c4ef6f3adf20035212671f6b) · [Game license](GAME-LICENSE) · [Source test run](source-tests.txt) · [Independent GitHub check](https://github.com/lucronn/sdcp/actions/workflows/pictured-minefield.yml)
