# One board, two ways to explain it

I gave two players the same board and the same instructions. The earlier one could already solve these puzzles. A change in wording was enough to make it sit there for 30 seconds.

The new reader connects the order of the numbers to the final empty corner even when they appear in different fields. It can also read the horizontal and vertical keys in separate sentences. It requires four distinct bindings and checks that a click can move the intervening tiles. [Patch](numbers.patch) · [Tests](test_numbers.py)

## A third writer tried it

The writer got the original 16 descriptions and controls and supplied two versions of each. I registered the digests of both players, the judges and the unopened file before scoring it. To count as a match the player must reproduce the tool and arguments on every one of the first 40 decisions. I stop at the first change because the next recorded picture belongs to the original action. [Registered plan](https://github.com/lucronn/sdcp/issues/385) · [Writing](independent.json) · [Results](results.json)

| Same camera requests | Selected #383 | Candidate |
| --- | ---: | ---: |
| Original instructions | 16/16 | 16/16 |
| Rearranged fields | 48/48 | 48/48 |
| Earlier control rewrites | 48/48 | 48/48 |
| Earlier goal rewrites | 42/48 | 42/48 |
| First writer, development | 6/32 | 27/32 |
| Second writer, development | 9/32 | 18/32 |
| Third writer, unseen | 8/32 | 14/32 |
| Number puzzles within the unseen set | 1/6 | 3/6 |

I kept the experimental opening reader from [the previous attempt](../opening-actions/README.md). On the new writing, two gains came from number puzzles, two from memory and two from flight. All eight earlier successes held. The candidate still missed 18 introductions, including the second version of each number puzzle. [Previous responses](parent-blind.json) · [Candidate responses](trial-blind.json)

I also ran 72 conflicting prompts in two layouts. Both players acted on 28 in the original layout and two in the other. The candidate added or changed zero active responses. [Earlier actions](parent-conflicts.json) · [Current actions](trial-conflicts.json)

## What happened in the browser

I used the second writer's first introduction for each puzzle, with the same settings, shuffle and 30-second clock for both players.

| Game | #383 | Candidate |
| --- | --- | --- |
| Fifteen with arrows | Waited | Solved in 24.8 s, 61 swaps |
| Fifteen with clicks | Waited | Solved in 19.2 s, 47 clicks, 10 moved several tiles |
| 2048 with remapped keys | Waited | 73 confirmed shifts, 804 merge points |

The two players saw identical frames through the first changed decision in each pair. I counted points from confirmed board transitions. The last matching score read also showed 804. I could not read one board in each sliding game. The recordings still confirmed all 61 swaps and all 47 clicks.

The first line-click trial missed four observations. Its first reply took 451.5 ms against a 200 ms limit while other games were running. I kept the failed recording locally and repeated both sides in isolation with the same notebooks, prompts, judges and seeds. [Initial timing and digests](timing-check.json) · [Full comparison](comparison.json) · [Video](../../media/practice-demos/number-instructions/puzzles.mp4)

## Practice selection

I selected this build for practice after downloading the private, offline CPU run from Kaggle. Its 36 source cells and six changed files matched. I replayed all 447 decisions against 1,788 pictures and 444 action receipts. The local and downloaded players agreed on every decision. The ranked score of 0.164 belongs to the earlier submission 60604440. [Kaggle return](hosted.json) · [Local replay](local-replay.json) · [Download replay](download.json) · [Practice selection](selection.json) · [Submission rehearsal](rehearsal.json)

The installed build passed 1,112 tests. A rebuild from the installed sources and a second patch build produced identical notebooks. The four starter games matched all 596 controls and 596 pictures. The serialized upload took 949,075 bytes. [Tests](tests.json) · [Starters](stock-comparison.json) · [Upload](serialization.json) · [Targeting](targets.json) · [Tile swaps](swaps.json) · [Starts](starts.json)

The recordings show Simon Tatham's Fifteen and Gabriele Cirulli's 2048. The checks use the organizer's pictures and action receipts. [Credits and notices](LICENSE) · [Camera archive](cameras.tar.xz)

## Reproduce

Run from this directory in the benchmarks checkout. The opening score needs Python and the earlier studies.

```sh
out=$(mktemp -d)
python -I -B grade.py . > "$out/results.json"
cmp results.json "$out/results.json"
```

For replay I used Python 3.12.11, GGA 1.3, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a native compiler and FFmpeg with libx264. Set `RUNS` to the local organizer practice tree and `PARENT` to the directory with the [rebuilt #383 notebook](../combined-briefs/README.md#reproduce).

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_numbers.py "$out/trial/modules" "$KIT"
python -I -B ../combined-briefs/audit.py .. "$KIT" "$book" "$out/new.json" --fresh independent.json
python -I -B ../combined-briefs/conflicts.py .. "$KIT" "$book" "$out/conflicts.json"
cp registration.json browser-freeze.json comparison.json "$out/"
tar -xf cameras.tar.xz -C "$out"
python -I -B compare.py "$out" .. "$KIT" "$out/checked.json"
cmp comparison.json "$out/checked.json"
python -I -B replay.py "$out" .. "$KIT" "$out/replay.json" --local
python -I -B film.py "$out" .. ../../site/fonts "$out/puzzles.mp4"
```

Compare the decisions, camera requests and Python hashes. Timing and compiled helper hashes can vary.
