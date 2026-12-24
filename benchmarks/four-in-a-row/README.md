# Four in a row from the contest camera

[Watch the 20-second replay](four-in-a-row.mp4) · [Download the original games](https://github.com/lucronn/sdcp/releases/download/column-game-trial/column-games.tar.zst)

The notebook selected before this test placed no discs during either 30-second game. The trial drew its first game in **8.6 seconds of game time**. Against a different author’s offline opponent, it put four red discs in a row in **3.35 seconds**. I checked all 29 of the trial’s drops across the two completed rounds against accepted clicks and the original pictures. Each player answered all 149 turns in each game. [Six original game records](games.json) · [Qualification](qualification.json) · [Frozen trial](https://github.com/lucronn/sdcp/releases/tag/column-game-trial)

The first implementation uses a dashed grid. The second draws circles on a canvas. Both notebooks got a short brief about dropping a disc into a column. The organizer withheld the title, game ID and genre. I published the trial notebook before opening the second game. [Development opponent](https://github.com/BanhmiDev/connect-four-js/tree/ad421c5dc509dea820b743a6cf3cd3adb078e426/plain/alphabeta) · [Independent opponent](https://github.com/marcomelilli/four-in-a-row-js-minimax/tree/875faeaeb266900d6e95ef5181f75664a5ea6a05) · [Freeze record](https://github.com/lucronn/sdcp/issues/190#issuecomment-8023579112)

| Game | Previous notebook | Trial notebook | Pictured result |
| --- | ---: | ---: | --- |
| First opponent | 0 drops | 21 drops | All 42 spaces filled, draw |
| Independent opponent, original CDN URL | 0 drops | 1 drop | Computer made no reply |
| Independent opponent, exact dependency served locally | 0 drops | 8 drops | Four red across the second row from the bottom |

The first canvas run kept the upstream page’s external jQuery URL. The trial placed one disc and waited for the rest of the round. For the offline pair I mirrored the same jQuery bytes, checking them against the original HTML integrity attribute. Both notebooks faced the original opponent at its default depth. [Original URL and local copy](stage.py) · [Report before the offline trial](https://github.com/lucronn/sdcp/issues/190#issuecomment-8023628354)

The package passed 779 tests after its six native helpers were installed. A first source-only test invocation omitted those helpers. The released notebook repeated all **596 moves** the previous player made across the four organizer games on both Mac and Ubuntu. A fresh Ubuntu machine installed it from the public project link, answered all **596 turns** and wrote a valid submission file in each of the two supported Kaggle directory layouts. The local contest workspace rebuilt the same notebook bytes and passed 781 tests. [Mac originals](mac-stock.json) · [Ubuntu originals and saves](ubuntu-stock.json) · [Public download rehearsal](public-rehearsal.json) · [Workspace](workspace.json) · [Release decision](selection.json) [Tested notebook and source identities](notebooks.json) · [Package](package.json)

The winning picture is organizer frame 67. The red player had eight discs and the yellow opponent had seven. The game's banner says “You Win!” The scorekeeper sampled the original disc colors independently, reconstructed alternating legal drops under gravity and matched red's last move to its accepted click. [Original winning picture](winning-board.jpg) · [Independent camera reader](review.py)

On the Mac, the gateway took a median **9.4 ms** to prepare a picture request and receive the notebook’s click across the 29 confirmed drops. The slowest took **72.3 ms**. The clock stops at the reply. The disc appears in a later game picture. These times come from the `relay_ms` field on the click records in the two completed rounds. [Original turn logs](https://github.com/lucronn/sdcp/releases/download/column-game-trial/column-games.tar.zst)

## Reproduce the games

Use Python 3.12 with the [practice requirements](../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), FFmpeg and zstd. From this directory, download the six-game archive and compare its SHA-256 to the recording receipt. The archive includes the original cameras, actions, acknowledgements, participant identities and organizer output. The checker reopens every delivered picture by its recorded hash. [Recording size and SHA-256](recording.json)

```sh
mkdir -p originals
gh release download column-game-trial --repo lucronn/sdcp --pattern column-games.tar.zst --dir originals
tar --zstd -xf originals/column-games.tar.zst -C originals
python qualify.py originals
python film.py originals games.json replay.mp4
```

To play a new round, write the chosen record from `notebooks.json` to a JSON file and pass it to the [public notebook installer](../submission-output/public-roster/hosted-linux/prepare.py) with `--release-file`. The installer downloads the organizer kit and rebuilds the notebook from its published source. The example uses the selected notebook at the start of the comparison. Use the `trial` record for the challenger and fresh output directories for each run.

```sh
python -c 'import json; print(json.dumps(json.load(open("notebooks.json"))["control"]))' > control.json
python ../submission-output/public-roster/hosted-linux/prepare.py contestant --release-file control.json
python stage.py contestant/kit organizer development
python ../unfamiliar-paddle/play.py contestant/source organizer contestant/sdcp-contest.ipynb game columns --minutes .5 --day 2026-12-24 --seed-salt columns-dec24
```

Use `transfer` with practice date `2027-03-02` and salt `columns-mar02` for the second opponent. Add `--upstream-cdn` to the stage command to reproduce the first canvas pair. The six games ran on an Apple M4 with Chromium using Metal. The organizer returned no numeric game score and exported 0.0 for each practice run.
