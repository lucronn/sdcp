# My player spent 30 seconds looking at a button

I changed “Click Hard Mode to start” to “Start by clicking Hard Mode” and rewrote the next sentence. The button stayed put. My earlier player sat there for the whole game. The new one completed **eight rounds**. [Watch both players](../../media/practice-demos/rewritten-controls/controls.mp4)

## I changed how the player reads controls

The [last test](../rewritten-objectives/README.md) changed the goals. This time I kept the goals, tools and pictures fixed and changed the instructions for using the keys and mouse.

The old player could miss a jump when one sentence assigned Space to both starting and jumping. I taught it to recognize a shared key and connect a phrase like “press it again” to an earlier instruction. Two paddles need the opposite treatment. Each side has to get its own pair of keys. For a menu choice the player still has to locate the printed label in the picture. [Changes to the player](controls.patch)

I used one example per game while developing the change. The earlier player matched **one of eight**, the revision **eight of eight**. I also tested 40 instructions that give a key a different job, contradict the rule or require another button. The earlier player took a right click for a left click in the tile game. The new one rejected all 40 unsupported assignments. [Practice wording](development.json) · [Before](development-parent.json) · [After](development-trial.json) · [Counterexamples](adverse.json) · [Earlier check](adverse-parent.json) · [Revised check](adverse-trial.json)

## A second writer tried 48 more

An independent writer received only the eight original control descriptions. I recorded the hashes of both players and the unopened set before looking at these 48 cases. [Protocol](protocol.md) · [Registration](https://github.com/lucronn/sdcp/issues/374#issuecomment-8167510969) · [Instructions](controls.json)

Every attempt starts a fresh player. I checked the original organizer requests before substituting a single string. One success means the same tool and arguments for all 40 decisions in the first eight seconds. At the first different move I stopped because the recording would be showing the consequences of another player's move. Both players repeated all 320 original decisions.

| Game | Earlier matches out of six | Revised matches out of six |
| --- | ---: | ---: |
| Slide with keys | 2 | 6 |
| Slide several tiles with a click | 0 | 5 |
| Two paddles | 0 | 5 |
| Repeat the flashes | 0 | 5 |
| Jump over obstacles | 0 | 6 |
| Fly through gaps | 0 | 6 |
| Drag and drop | 0 | 6 |
| Moving targets | 0 | 5 |
| **All 48 openings** | **2** | **44** |

All four misses were waits. The tile, memory and target players missed the first move. The paddle player missed the second decision when the instructions described both upward controls together and both downward controls together. [Totals](transfer.json) · [Earlier decisions](parent.json) · [Revised decisions](revised.json)

## What happened in a browser

I chose the first missed wording for each of four games using only the earlier player's results. These are deliberately difficult cases for that player. Both versions saw the same controls, initial picture, seed and clock. I alternated which version went first. The camera supplied four pictures per decision. [Chosen wording](browser.json) · [Setup](freeze.json)

| Game | Time | Target | Earlier | Revised |
| --- | ---: | ---: | ---: | ---: |
| Memory on Hard Mode | 30 s | 6 completed rounds | 0 | 8 |
| Flight | 45 s | 5 points on one flight | 0 | 5 |
| Drag and drop | 30 s | 8 confirmed drops | 0 | 8 |
| Moving targets | 30 s | 12 confirmed hits | 0 | 14 |

The earlier player made no moves in these four games. The revision met all four targets. The camera pictures matched through the first different action in every pair. I checked the flashed sequence and next round in memory, the pictured counter in flight, and the lamps after each drop or hit. The two sides of the film share one game clock. Playback runs at four times normal speed with pauses to read the controls and outcomes. [Results](comparison.json) · [Referee](compare.py) · [Camera archive](cameras.tar.xz)

## Verification

The frozen player repeated all 36 successful rewrites of the previous goals. All 1,112 installed tests passed and the notebook rebuilt byte for byte. The four starters matched the scored copy on 596 decisions and pictures. I serialized 1,035,360 bytes and ran the notebook privately on Kaggle's offline CPU. The download matched all 36 source cells and compiled all eight helpers. I replayed it locally against the 671 revised browser decisions and the entire opening test. The public leaderboard uses separate games. [Earlier objectives](objectives.json) · [Tests](tests.json) · [Public starters](stock-comparison.json) · [Kaggle receipt](hosted.json) · [Browser replay](download.json) · [Opening replay](download-transfer.json) · [File hashes](selection.json)

## Reproduce

Run from this directory with Python 3.12, the practice dependencies, the organizer's GGA 1.3 kit at `KIT`, Pillow and FFmpeg with libx264. Source notices are in the two archives. The first set of commands checks the published results and renders the video from the recorded pictures.

```sh
tar -xf openings.tar.xz
tar -xf cameras.tar.xz
mkdir checked
cp registration.json controls.json parent.json revised.json checked/
python -I -B grade.py checked
cmp checked/transfer.json transfer.json
cmp checked/browser.json browser.json
python -I -B compare.py . .. "$KIT" checked/comparison.json
cmp checked/comparison.json comparison.json
python -I -B film.py . ../../site/fonts checked/controls.mp4
```

Rebuild the [previous practice notebook](../rewritten-objectives/README.md#reproduce) and set `SOURCE` to the installed practice source directory. The next commands build the candidate and repeat the input tests. Timing fields can vary. Compare the decisions in `cases` and the totals.

```sh
python -I -B build.py ../rewritten-objectives/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
python -I -B adverse.py trial openings adverse.json checked/adverse.json
python -I -B transfer.py .. openings "$KIT" ../rewritten-objectives/trial/sdcp-contest.ipynb checked/earlier-run.json --challenge controls.json
python -I -B transfer.py .. openings "$KIT" trial/sdcp-contest.ipynb checked/revised-run.json --challenge controls.json
python -I -B replay.py . .. "$KIT" checked/local.json --local
```

Use `--development development.json` in place of `--challenge controls.json` for the eight development cases. To check the Kaggle download supply it at `returned/returned.ipynb`, omit `--local` and use a fresh output path. Fresh browser games require the original practice kits, calibration pictures and runs listed in [play.py](play.py). Copy `browser.json` into a fresh directory alongside the prior studies, then run `play.py freeze` followed by `play.py play` with the runs directory, benchmarks directory, both notebook paths and that fresh directory.
