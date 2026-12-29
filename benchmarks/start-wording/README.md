# Five games lost to word order

My player knew what to do with “Click Play to start.” I changed the sentence to “Start by clicking Play.” It sat there for the entire game.

The old player looked for the button name right after a word like “click.” A second check inside each game handler also expected the action first. I put the rule for a named button in one place. It looks for a single primary action, the printed label and an optional reason for clicking. The camera still has to show a matching button. The player uses the organizer’s acknowledgment and the next pictures to tell when it can start playing. [Change to agent.py](start.patch) · [Focused tests](test_commands.py)

## Could it read someone else's wording?

I tested two sets of 48 instructions written independently of the player. Each set used one recorded Play screen and a fresh player for each instruction. On 24 it should click the same spot as the original recording. On 24 it should wait. I set the minimum at 18 correct clicks and 24 correct waits before I read the instructions.

| Test | Correct clicks | Correct waits |
| --- | ---: | ---: |
| Previous player, first set | 0/24 | 24/24 |
| First attempt, first set | 4/24 | 24/24 |
| Revision after studying the first set | 24/24 | 24/24 |
| Previous player, fresh set | 0/24 | 24/24 |
| Revision, fresh set | **19/24** | **24/24** |

The first fix handled both sentence orders I had tested. It still missed commands phrased as a noun, such as “Give the on-screen Play button one tap to begin.” I kept the failed build and its results, changed the grammar and registered a fresh test. [Original registration](https://github.com/lucronn/sdcp/issues/380) · [First attempt](first/revised.json) · [Second registration](https://github.com/lucronn/sdcp/issues/380#issuecomment-8170459706) · [First set retest](initial-retest.json)

The revision missed five instructions on the fresh test. Two mention where the button appears. The others use “kick off,” “challenge” or “turn.” I repeated the same 48 commands on four other menus, substituting the visible button name. It missed exactly the same five on every menu. [Previous](parent.json) · [Revision](revised.json) · [Four more menus](across.json) · [All misses](results.json)

I also replayed the six original recordings, including the icon menu. Both players matched all 794 recorded actions. With the opening sentence rewritten in each of two ways on the five named menus, the revision repeated all 645 decisions each time. The previous player missed the first click every time. Subsequent recorded pictures show what the original player did, so I ran both builds live to measure actual outcomes.

## What happened when I let both players play?

I changed the first sentence in each of five practice games. Within each pair the two builds saw identical opening frames. The old one waited on all **645** decisions. The revision clicked the labeled button at the first opportunity, 0.2 seconds in, on all five.

| Practice game | Result with the new instructions |
| --- | --- |
| Sokoban | Parked all seven crates in 34 moves, including 12 pushes |
| Four in a Row | Won on the eighth drop |
| Minesweeper | Revealed 69 safe squares using three hints and left the game unfinished |
| Reversi | Won 43–21 as black |
| Target practice | Hit all 14 red targets and zero green targets |

I checked 1,290 decisions, 5,160 camera pictures and 1,280 acknowledgments. The film holds each opening click and speeds up later gameplay on both sides. The longest response from the new player took 46.9 ms. Neither player timed out. These are the same practice games I used for development. The results measure entry into games the player already knew how to play. [Film](../../media/practice-demos/start-wording/starts.mp4) · [Live results](comparison.json) · [Cameras](cameras.tar.xz) · [Frozen games and instructions](freeze.json)

## What I checked before selecting the practice build

- All [1,112 installed tests](tests.json) passed. Both versions also passed the 13 earlier pointer tests. I verified the earlier keyboard, icon, ambiguous label and delayed board cases. [Earlier player](pointer-parent.json) · [Revision](pointer-trial.json) · [Opening checks](proof.json)
- The two earlier wording tests held at 44/48 and 36/48. The player retained 120/120 best immediate swaps and 168/168 clear shots with zero errors on their 456 combined controls. The public starter games matched on all 596 pictures and actions. [Controls](controls.json) · [Goals](objectives.json) · [Swaps](swaps.json) · [Shots](shots.json) · [Starters](stock-comparison.json)
- The formatted notebook takes 1,057,725 bytes. The Kaggle CLI sent 937,748 bytes of the 1 MiB limit. I verified all 36 source cells, eight helper outputs and the edited module from the private offline CPU run. The downloaded player matched all 645 actions on 2,580 pictures with 640 receipts. My ranked entry is still the earlier build. [Upload size](serialization.json) · [Kaggle run](hosted.json) · [Local replay](local-replay.json) · [Download](download.json) · [Selection](selection.json) · [Submission rehearsal](rehearsal.json)

## Reproduce the checks

Use the full benchmarks tree, Python 3.12.11, the GGA 1.3 practice dependencies, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, z3-solver 4.12.6.0, a compiler for the eight helpers, and FFmpeg with libx264. The five live courses require the offline practice assets listed in the [board runner](../board-starts/play.py). The [license file](LICENSE) contains the board game notices.

Run from this directory. Set `RUNS` to the local practice runs tree and `parent` to the [#379 notebook](../tile-swaps/README.md#reproduce-the-checks). The first command checks the reported counts from the saved actions without the SDK.

```sh
python -I -B score.py . | cmp results.json -
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_commands.py "$out/trial" "$KIT"
python -I -B audit.py "$book" "$KIT" .. "$out/revised.json" --blind prompts.json
python -I -B across.py "$parent" "$book" "$KIT" .. prompts.json "$out/across.json"
cmp across.json "$out/across.json"
```

The archived comparison reuses the case names, order, original assets and SDK from the earlier studies. The freeze step rebuilds the kits and checks the original hashes before changing the start sentence.

```sh
tar -xf cameras.tar.xz -C "$out"
python -I -B courses/play.py freeze "$out" "$RUNS" .. "$parent" "$book"
cmp freeze.json "$out/freeze.json"
python -I -B courses/compare.py "$out" .. "$out/kits/walk" "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
python -I -B courses/replay.py "$out" .. "$out/local.json" --local
python -I -B film.py "$out" ../../site/fonts "$out/starts.mp4"
```

The native library hashes can vary with temporary compiler paths. I compare module identities, pictures, receipts and actions. For a new live run with Chromium, freeze in an empty directory, then run `courses/play.py play` with those same arguments. The [first build](first/) uses its own patch and prompt hash. Its audit exits unsuccessfully on the recorded four correct starts.
