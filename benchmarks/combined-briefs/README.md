# I moved the start instruction and lost four games

“Click Hard Mode to start.” I moved that sentence from the controls into the game description and left the button where it was. My [previous player](../hazard-colors/README.md) waited all 30 seconds. The new one finished eight rounds. [Watch all four pairs](../../media/practice-demos/combined-briefs/briefs.mp4)

## What I changed

I had separate readers for what a game wanted and which buttons to press. Each reader could miss a perfectly good instruction in the other field.

I now look for whole sentences that assign keys, clicks or gestures in either field. I keep qualifiers with the action. A rule after the last key assignment can also explain the goal. If the two fields trade places, the player can swap them back in its local view. The original observation and action history stay intact.

I also taught the individual players a few more ways to describe paddle directions, wrapping at an edge, an odd shade and the end of a disc game. This comparison measures those edits together. [Source changes](instructions.patch) · [Focused tests](test_briefs.py) · [Build](build.json)

## Same words, different place

On each opening I replayed the recorded camera requests and checked the exact tool and arguments for 40 consecutive decisions. I stopped at the first difference because the next picture would describe someone else's move. A full match means the player repeated its earlier opening. It can still lose the game.

| Text given to the player | Earlier | Revised |
| --- | ---: | ---: |
| Original instructions | 16/16 | 16/16 |
| Put the first control sentence before the description | 1/16 | 16/16 |
| Put the last rule after the controls | 10/16 | 16/16 |
| Swap both fields | 0/16 | 16/16 |
| Previously tested control rewrites | 44/48 | 48/48 |
| Previously tested goal rewrites | 36/48 | 42/48 |
| Independently written introductions | 1/32 | 6/32 |

I used the rearrangements and the earlier rewrites during development. All six remaining misses in that set came from the ring puzzle. I recorded the hashes of both notebooks, the scoring code and a separate writer's 32 examples before opening those examples. [Plan](https://github.com/lucronn/sdcp/issues/383) · [Registration](registration.json) · [Fresh writing](independent.json) · [Results](results.json)

The new player waited on all 26 fresh misses. It diverged on the first move 24 times. Fifteen misses involved starting the game, seven with Space, four with Enter and four with a click. There was one setback inside a failed opening. In the second minefield example, the old player got three moves right and the new one missed Enter immediately. [Earlier decisions](parent-audit.json) · [Revised decisions](trial-audit.json)

The revised player took a median of 1.94 ms per decision, with 95% finishing within 12.06 ms. The earlier one took 1.63 ms and 13.92 ms respectively. The revised player reached 2,829 decisions and the earlier one reached 1,229 because each replay stopped at its first mismatch. That gives the two timing samples different mixes of work.

## Four browser games

For this test I put each start sentence at the **end** of the description. Both versions received the edited instructions. Each pair used the same seed, clock, browser and initial pictures. Their cameras agreed through the first different action. The previous player waited on every turn. The revised player requested input on frame 4 and the game applied it on frame 5 in all four pairs.

| Game | Time each | Earlier | Revised | Required |
| --- | ---: | ---: | ---: | ---: |
| Memory rounds completed | 30 s | 0 | 8 | 6 |
| Gates cleared in the best flight | 45 s | 0 | 5 | 5 |
| Red balls dropped on blue | 30 s | 0 | 8 | 8 |
| Red targets hit | 30 s | 0 | 14 | 12 |

I checked 1,342 decisions, 5,368 camera pictures and 1,334 acknowledgements across eight runs. Each game's final action has no following request to carry its receipt. The film shows 4× playback with the game clock and cumulative results. [Setup](browser-freeze.json) · [Scoring](compare.py) · [Measurements](comparison.json) · [Camera archive](cameras.tar.xz) · [Memory and flight credits](LICENSE)

## What can still go wrong

In an early build, the word “a” could turn into the A key. Another version lost the objective when the game described a colored target with the verb “click.” The focused tests cover these cases.

I also tried 72 instructions that conflict with the expected game. Both players acted on 28 in the original layout. When I swapped the fields the earlier player acted on zero and the new player acted on two. It clicked a single tile and pressed Space to start a runner where Up controls the jump. Both actions matched the earlier player's response in the original layout. All 44 earlier waits held in both layouts. Separate checks rejected the old control or goal interpretation on 40 changed assignments and 32 changed goals. [Earlier actions](parent-conflicts.json) · [Revised actions](trial-conflicts.json) · [Assignments](adverse.json) · [Goals](opposites.json)

## Practice selection

The installed build passed 1,112 tests. Across the four organizer starters it repeated every one of 596 actions and 596 pictures. The earlier checks gave 168/168 clear shots, 120/120 optimal swaps, 167/168 hits with one abstention on the exclusion test, and 1,003/1,008 hits with five abstentions on the hazard test. All 2,016 hazard controls passed. [Tests](tests.json) · [Starters](stock-comparison.json) · [Shots](shots.json) · [Swaps](swaps.json) · [Exclusions](exclusion.json) · [Hazards](targets.json) · [Start wording](starts.json)

The upload took 943,323 bytes. Kaggle returned a private offline CPU build with all 36 source cells and eight compiled helpers. I compared the five changed Python files byte for byte. Replaying the returned notebook matched all 671 actions, 2,684 pictures and 667 receipts. I selected it for practice. The ranked entry remains at 0.164. [Upload](serialization.json) · [Private run](hosted.json) · [Files](returned-files.json) · [Local replay](local-replay.json) · [Downloaded replay](download.json) · [Decision](selection.json)

## Reproduce

From this directory, the first command checks the published opening results with Python alone. For the rest I used Python 3.12.11, the GGA 1.3 practice kit, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a native compiler and FFmpeg with libx264. Set `RUNS` to the organizer practice tree and `PARENT` to the [rebuilt previous notebook](../hazard-colors/README.md#reproduce-the-comparison) directory.

```sh
python -I -B grade.py . | cmp results.json -
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
cp browser-freeze.json comparison.json "$out/"
tar -xf cameras.tar.xz -C "$out"
python -I -B compare.py "$out" .. "$KIT" "$out/rescored.json"
cmp comparison.json "$out/rescored.json"
python -I -B film.py "$out" .. ../../site/fonts "$out/briefs.mp4"
python -I -B build.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
python -I -B test_briefs.py "$out/trial" "$KIT"
book="$out/trial/sdcp-contest.ipynb"
python -I -B audit.py .. "$KIT" "$book" "$out/audit.json" --fresh independent.json
python -I -B conflicts.py .. "$KIT" "$book" "$out/conflicts.json"
python -I -B replay.py "$out" .. "$KIT" "$out/local.json" --local
```

Compare the decisions and the replay's `games`, `code` and `modules` fields. Timings and binary hashes of freshly compiled helpers can vary. I rebuilt the notebook from the patch and rescored the archived games. The notebook and comparison matched byte for byte. The second replay differed only in the eight compiled binary hashes.
