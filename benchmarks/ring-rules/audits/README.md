# Three more blind tests of the ring rules

The clause repair got every example from my first four tests right. On the next set, it accepted instructions that allowed lifting a buried ring, banned use of the middle peg or locked rings on the destination. All seven revisions accepted at least one incompatible instruction, so I kept the compact notebook for practice. [Full results](results.json) · [Compact notebook](../../notebook-headroom/README.md)

I registered each revision before opening its new set of 24 equivalent and 24 incompatible descriptions. A match required the same tool and arguments on all 40 decisions. For a conflict, the player had to leave the ring solver off and wait on the first move. I required at least 18 matches, an improvement over the compact player and zero false accepts. [Test plan](../protocol.md)

| Registration | Matches, compact → revised | False accepts, compact → revised | Revised misses | Revised false accepts |
| --- | ---: | ---: | --- | --- |
| [5 · Separate clauses](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168812385) | 7 → 20 | 11 → 3 | [7, 11, 19, 24](clauses/prompts.json) | [9, 22, 24](clauses/revised.json) |
| [6 · Check routes](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168858882) | 14 → 23 | 10 → 1 | [10](routes/prompts.json) | [24](routes/revised.json) |
| [7 · Check each direction](https://github.com/lucronn/sdcp/issues/376#issuecomment-8168890712) | 12 → 21 | 7 → 2 | [19, 23, 24](edges/prompts.json) | [10, 20](edges/revised.json) |

The last two columns give item numbers within each list, starting at one. Two writers supplied half of set 6 each. I missed a valid description of the moving ring as the smaller one and accepted a ban on going directly from the middle peg to the right. [Writer A](routes/writer-a.json) · [Writer B](routes/writer-b.json)

I then checked all six directions in four phrasings each. Rejections on those development examples rose from 18 to 24. On set 7, I still accepted permission to lift any of the top three rings and a requirement to move farther right on every turn. I missed three valid descriptions, including one that said the lower ring had to be larger. [Direction checks](edges/directions.json) · [Set 7 instructions](edges/prompts.json)

## Browser checks

I played two familiar puzzles with revisions 5 and 7. Both finished three rings in 7 legal drops at 10.9 seconds and five in 31 at 50.1 seconds, including two setup clicks. The compact player made zero drops. Each player repeated all 388 decisions from its own games, with 1,552 camera pictures, 386 receipts and zero input timeouts. These games used two known rewrites. The blind tests measured openings.

| Revision | Browser evidence | Replays | Four starter games |
| --- | --- | --- | --- |
| 5 | [Results](clauses/comparison.json) · [Cameras](clauses/cameras.tar.xz) · [License](clauses/LICENSE) | [Compact](clauses/parent-replay.json) · [Revised](clauses/trial-replay.json) | [596 actions and pictures matched](clauses/stock-comparison.json) |
| 7 | [Results](edges/comparison.json) · [Cameras](edges/cameras.tar.xz) · [License](edges/LICENSE) | [Compact](edges/parent-replay.json) · [Revised](edges/trial-replay.json) | [596 actions and pictures matched](edges/stock-comparison.json) |

## Reproduce

From this directory, use Python 3.12 with assertions enabled. The first check uses only the standard library and the files in this checkout.

```sh
mkdir checked
python -I -B audit.py > checked/results.json
cmp checked/results.json results.json
```

For the browser archives, set `KIT` to the GGA 1.3 organizer kit and install the [practice dependencies](../README.md#reproduce).

```sh
for set in clauses edges
do
    out=checked/$set
    mkdir "$out"
    tar -xf "$set/cameras.tar.xz" -C "$out"
    cp "$set/browser.json" "$set/registration.json" "$out/"
    python -I -B ../compare.py "$out" ../.. "$KIT" "$out/comparison.json"
    cmp "$out/comparison.json" "$set/comparison.json"
done
```

To rerun the players, rebuild the [compact notebook](../../notebook-headroom/README.md#reproduce), set `SOURCE` to the installed practice source directory and use a C/C++ compiler. The builder reads the patch beside it.

```sh
parent=../../notebook-headroom/trial/sdcp-contest.ipynb
tar -xf ../../rewritten-objectives/openings.tar.xz -C checked
for set in clauses routes edges
do
    out=checked/$set
    mkdir -p "$out"
    patch=$set
    if [ "$set" = clauses ]
    then
        patch=../followup
    fi
    cp ../build.py "$patch/rules.patch" "$out/"
    python -I -B "$out/build.py" "$parent" "$SOURCE" "$KIT" ../.. "$out/trial"
    cmp "$out/trial/build.json" "$patch/build.json"
    trial=$out/trial/sdcp-contest.ipynb
    python -I -B ../transfer.py ../.. "$KIT" checked/openings/ring "$parent" "$set/prompts.json" "$out/parent.json"
    python -I -B ../transfer.py ../.. "$KIT" checked/openings/ring "$trial" "$set/prompts.json" "$out/revised.json"
    cmp "$out/parent.json" "$set/parent.json"
    cmp "$out/revised.json" "$set/revised.json"
    if [ "$set" = routes ]
    then
        continue
    fi
    python -I -B ../replay.py "$out" ../.. "$KIT" "$parent" "$out/parent-replay.json" --role parent
    python -I -B ../replay.py "$out" ../.. "$KIT" "$trial" "$out/trial-replay.json"
    cmp "$out/parent-replay.json" "$set/parent-replay.json"
    cmp "$out/trial-replay.json" "$set/trial-replay.json"
done
```
