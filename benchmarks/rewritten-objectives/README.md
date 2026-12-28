# What happens when “push” becomes “give a crate a shove”?

I changed the instructions on a warehouse puzzle. My player still knew how to push crates. It finished with zero on target. I changed how it reads the goal and it finished with all seven parked in **7.4 seconds**. [Watch both players](../../media/practice-demos/rewritten-objectives/objectives.mp4)

## Same pictures, different words

I gave an independent writer the eight original goals and asked for six ways to say each one. The writer saw only the goals. I published the hashes of the descriptions, both notebooks and the test plan before opening the new wording. [Registration](https://github.com/lucronn/sdcp/issues/373#issuecomment-8167011372) · [Test plan](protocol.md) · [48 descriptions](descriptions.json)

The player uses hand-written rules to choose a visual solver. I broadened the phrases it accepts and added checks for contradictory instructions. In Reversi it looks for which side to play, how to turn over discs and who wins. Getting the fewest discs would be a different game. An early version picked the wrong solver on six of my 32 counterexamples. I fixed those before the independent test. [Player changes](objectives.patch) · [Early version](preflight/objectives.patch) · [Six mistakes](preflight.json) · [Final checks](opposites.json)

Each test starts a fresh player with a recording of the first eight seconds. The organizer sends four pictures every fifth of a second. I replace only the description and compare the tool and arguments with the original move. At the first difference I stop. The next picture would show the consequences of somebody else's move.

| Game | Earlier matches out of 6 | Revised matches out of 6 |
| --- | ---: | ---: |
| Warehouse | 3 | 6 |
| Four in a row | 3 | 6 |
| Reversi | 0 | 5 |
| Minesweeper | 1 | 6 |
| Snake | 0 | 4 |
| Stacking rings | 0 | 0 |
| Find the odd shade | 1 | 4 |
| Merge numbered tiles | 2 | 5 |
| **All 48 openings** | **10** | **36** |

Both players repeated all 320 original moves. The new player kept all ten previous matches and recovered 26 across seven games. It missed every rewrite of the ring puzzle. For example, the rules understood “rightmost” and missed “farthest to the right.” A different move can still be a good move. I tested that possibility by playing four games through the organizer. [Results](transfer.json) · [Earlier moves](parent.json) · [Revised moves](revised.json)

## Four games with the clock running

I used the first wording the earlier player missed on each of the four [previous boards](../board-starts/README.md). That deliberately selects hard cases for the earlier player. Both versions saw the same opening pictures, controls and instructions, with identical seeds and deadlines. I alternated which player went first. [Chosen wording](browser.json) · [Setup](freeze.json)

| Game | Clock | Target | Earlier | Revised |
| --- | ---: | --- | --- | --- |
| Warehouse | 20 s | Park all seven | 0 at finish | All seven in 7.4 s |
| Four in a row | 20 s | Four legal drops | 0 drops | Won in eight drops |
| Minesweeper | 20 s | Open 60 safe squares | 0 | 69, game unfinished |
| Reversi | 40 s | Win as black | No moves | Won 43–21 |

The earlier player met zero targets. The revised player met all four. The cameras delivered 3,968 pictures for 992 decisions. I checked the 984 responses with a following receipt and the final decision in each run. The film shows the decision pictures at four times game speed with a pause at the beginning and end of each pair. [Measurements](comparison.json) · [Scoring code](compare.py) · [Recording data](cameras.tar.xz)

### A last-frame correction

Both warehouse runs began with one crate parked. The earlier player reached three, then dropped back to zero. The original referee stopped on the very last camera picture. A crate moved on frame 396 and there was no next picture to confirm it.

I changed the referee after registration. It checks the legal movement against the acknowledged key and requires the parked count and win status to stay the same. It records this push separately and credits only the 29 confirmed moves. The final push left zero parked. Both referees agree on the revised player's win. [Original referee](registered/compare.py) · [Failure](registered/warehouse.log) · [Registration](registration.json) · [Final hashes](selection.json)

## Qualification

My first test run stopped before discovery because the test harness expected the previous set of changed files. I checked the union of those files and this patch instead. The notebook rebuilt byte for byte and passed [1,112 installed tests](tests.json). The four public starters matched the scored copy on all 596 decisions and their pictures. The [serialized upload](serialization.json) measured 1,028,263 bytes. Kaggle ran the private notebook offline on CPU. I checked all 36 source cells and eight compiled helpers, then replayed the download locally. It repeated all 496 revised browser decisions and the full set of opening results. These are practice measurements. [Public starters](stock-comparison.json) · [Kaggle receipt](hosted.json) · [Browser replay](download.json) · [Opening replay](download-transfer.json)

## Reproduce

Use Python 3.12 with the practice dependencies, the organizer's GGA 1.3 kit at `KIT`, and FFmpeg with libx264. Run from this directory. The [openings](openings.tar.xz) and [browser recordings](cameras.tar.xz) include their source notices. The following commands recheck the recorded results and render the film.

```sh
tar -xf openings.tar.xz
tar -xf cameras.tar.xz
mkdir checked
cp registration.json descriptions.json parent.json revised.json checked/
python -I -B grade.py checked
cmp checked/transfer.json transfer.json
cmp checked/browser.json browser.json
python -I -B compare.py . .. "$KIT" checked/comparison.json
cmp checked/comparison.json comparison.json
python -I -B film.py . ../../site/fonts checked/objectives.mp4
```

Follow the [previous build](../reveal-time/README.md#reproduce) for the parent notebook and installed source at `SOURCE`. Set `RUNS` to the original practice directories used by [the runner](play.py) and `OUT` to an empty absolute path for the generated kits.

```sh
python -I -B build.py ../reveal-time/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
python -I -B opposites.py trial openings checked/opposites.json
python -I -B transfer.py .. openings "$KIT" ../reveal-time/trial/sdcp-contest.ipynb checked/earlier-run.json --challenge descriptions.json
python -I -B transfer.py .. openings "$KIT" trial/sdcp-contest.ipynb checked/revised-run.json --challenge descriptions.json
cp browser.json "$OUT/"
python -B play.py freeze "$RUNS" .. ../reveal-time/trial/sdcp-contest.ipynb trial/sdcp-contest.ipynb "$OUT"
cmp "$OUT/freeze.json" freeze.json
ln -s "$OUT/kits" kits
python -I -B replay.py . .. checked/local.json --local
```

For fresh browser runs, repeat the staging command using `play` in place of `freeze`. To check the private download, supply it as `returned/returned.ipynb` and run the last command with a new output path and without `--local`.
