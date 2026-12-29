# I lost a puzzle before the first move

My player could solve the Tower of Hanoi. Then I changed “A larger ring may never rest on a smaller one” to “No larger ring may go on a smaller ring.” It took the minute off.

I changed how the player reads the destination and which ring can sit on top. Only [ring_stack.py](rules.patch) changed. The player still works from the organizer’s instructions, camera pictures and acknowledgements. It uses the same shortest-path solver.

[Watch the 25-second comparison](../../media/practice-demos/ring-rules/rings.mp4) · [Test plan](protocol.md) · [Issue 376](https://github.com/lucronn/sdcp/issues/376)

## Two browser games

I used two known misses from the [earlier test](../rewritten-objectives/descriptions.json). Both players got the same initial picture, seed, wording, controls and time limit in each pair. I reversed the order for the second game. [Exact instructions](browser.json)

| Puzzle | Previous legal drops | Revised legal drops | First frame with a finished stack |
| --- | ---: | ---: | ---: |
| Three rings | 0 | 7 of 7 | 10.9 s |
| Five rings | 0 | 31 of 31 | 50.1 s |

The five-ring game starts with three. The revised player clicked the plus button twice and waited for visible changes. The earlier player never clicked. The times include setup. Both solutions used the minimum number of transfers. The longest response took 23.95 ms out of 200 ms. No inputs timed out. I counted legal drops from the pictures after matching requests and replies. [Game results](comparison.json) · [Camera archive](cameras.tar.xz) · [Recording details](film.json) · [Tower of Hanoi by Douile](LICENSE)

## Four blind tests

I published a hash for each player and each independent test before opening that set. For each equivalent instruction the player had to repeat **all 40 decisions**. I stopped at the first difference. For an incompatible instruction the ring solver had to stay off and the first action had to be a wait. I required 18 of 24 equivalent openings, an improvement over the parent and zero false accepts. All four builds missed at least one requirement.

| Registration | Equivalent openings, earlier → revised | False accepts, earlier → revised |
| --- | ---: | ---: |
| [First](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168362725) | 6 → 13 | 13 → 4 |
| [Second](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168395260) | 7 → 21 | 13 → 5 |
| [Third](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168419253) | 8 → 16 | 11 → 2 |
| [Fourth](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168442215) | 6 → 18 | 11 → 1 |

The video uses the fourth build. Its one false accept was item 18. It read “keep the smallest ring at the bottom” as a prohibition because the next clause began with “don’t.” [All results](wording.json) · [Fourth set](prompts.json) · [Earlier decisions](parent.json) · [Revised decisions](revised.json)

I [split the clauses](followup/clauses.patch) and added several ways of describing which ring supports the other. I had seen all four sets by then. The [follow-up](followup/build.json) matched 96 of 96 openings, rejected all 96 conflicts and passed [1,112 installed tests](followup/tests.json). Those are regression results. [First](followup/first.json) · [Second](followup/second.json) · [Third](followup/third.json) · [Fourth](followup/final.json)

On a fresh set, that repair matched 20 of 24 openings and accepted three incompatible instructions. Two later revisions each accepted at least one conflict. I kept the compact practice player. [Three further blind tests and two browser comparisons](audits/README.md)

## What else I checked on the fourth build

- All six familiar ring descriptions now worked. The earlier goal test went from 36 to 42 of 48. The controls test held at 44 of 48. I checked the first differences for the misses too. [Goals](objectives.json) · [Controls](controls.json) · [Development](dev.json) · [Other conflicts](adverse.json)
- All 1,112 installed tests passed. The four starter games matched all 596 actions and pictures. The Kaggle client sent 930,562 bytes of notebook text, leaving 118,014 bytes. [Tests](tests.json) · [Starter games](stock-comparison.json) · [Upload](serialization.json)
- Both notebooks repeated all 388 decisions from their own games. Kaggle also ran the fourth build privately on an offline CPU. I checked the 36 returned source cells, eight compiled helpers and the ring module. The downloaded notebook repeated all 388 decisions locally, using 1,552 pictures and 386 acknowledgements. The [compact notebook](../notebook-headroom/README.md) remains my hosted practice choice. [Earlier replay](parent-replay.json) · [Fourth replay](trial-replay.json) · [Private run](hosted.json) · [Returned module](returned-files.json) · [Downloaded replay](download.json)

## Reproduce

Use Python 3.12 with the [previous practice environment](../notebook-headroom/README.md#reproduce), GGA 1.3, a C/C++ compiler and FFmpeg with libx264. Run from this directory with assertions enabled. Set `KIT` to the organizer kit and `SOURCE` to the installed practice source directory.

```sh
mkdir checked
python -I -B grade.py . ../notebook-headroom > checked/wording.json
cmp checked/wording.json wording.json
tar -xf cameras.tar.xz -C checked
cp browser.json registration.json checked/
python -I -B compare.py checked .. "$KIT" checked/comparison.json
cmp checked/comparison.json comparison.json
python -I -B film.py checked ../../site/fonts checked/rings.mp4
```

Rebuild the compact parent and extract the [original openings](../rewritten-objectives/openings.tar.xz) under `../rewritten-objectives`. Use fresh output directories.

```sh
parent=../notebook-headroom/trial/sdcp-contest.ipynb
opening=../rewritten-objectives/openings/ring
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. checked/trial
trial=checked/trial/sdcp-contest.ipynb
python -I -B replay.py checked .. "$KIT" "$parent" checked/parent.json --role parent
python -I -B replay.py checked .. "$KIT" "$trial" checked/trial.json
python -I -B transfer.py .. "$KIT" "$opening" "$trial" prompts.json checked/fourth.json
cmp checked/fourth.json revised.json
python -I -B followup/build.py "$parent" "$SOURCE" "$KIT" .. checked/fix
python -I -B transfer.py .. "$KIT" "$opening" checked/fix/sdcp-contest.ipynb prompts.json checked/fix.json
cmp checked/fix.json followup/final.json
```

Use `first/prompts.json`, `second/prompts.json` and `third/prompts.json` to repeat the earlier sets. Each folder contains the corresponding patch and both original outcomes. The follow-up builder reads the complete [patch against the compact parent](followup/rules.patch). Use `--downloaded` with the fourth notebook returned by Kaggle to check source cells after reformatting.
