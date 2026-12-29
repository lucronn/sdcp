# Three more starts. I needed four.

I took the 15 cases where my [previous player](../combined-briefs/README.md) missed the start command and taught it to recognize an instruction inside a longer sentence. It recovered all 15. A different writer then described the same games in 32 new ways. The player improved from **9 to 12** complete openings. I had set 13 as the minimum, so I kept the earlier notebook for practice. [Plan](https://github.com/lucronn/sdcp/issues/384) · [Results](results.json) · [Selection](selection.json)

## What a match means

I replay the actual camera requests for each opening. The player must choose the same tool with the same arguments for 40 consecutive decisions. As soon as one decision differs, I stop. Later pictures would show the result of a move the player never made.

The four browser games below measure what happens when the players can change the scene. The opening test measures whether telling a player the same thing in different words changes its decisions.

| Instructions | Previous | Trial |
| --- | ---: | ---: |
| Original | 16/16 | 16/16 |
| Rearranged fields | 48/48 | 48/48 |
| Earlier control rewrites | 48/48 | 48/48 |
| Earlier goal rewrites | 42/48 | 42/48 |
| Introductions used for development | 6/32 | 22/32 |
| New introductions | 9/32 | 12/32 |

I saw the development examples before editing the player. The gains covered nine games and included a sixteenth case where the old player got as far as the third move of a crate puzzle. The six earlier goal misses still involve stacking rings. [Before](parent-audit.json) · [After](trial-audit.json) · [Earlier writing](../combined-briefs/independent.json)

The second writer had only the original game descriptions and controls. I published the digests of both players, the judges and the unopened writing before running the comparison. The three gains came from memory, flight and four-in-a-row. The trial kept every previous full match. Of its 20 misses, 15 came on the first decision. The remaining five came on decisions 2, 2, 3, 10 and 27. In each case it waited. [Registration](registration.json) · [New writing](independent.json) · [Previous replies](parent-new.json) · [Trial replies](trial-new.json)

## Which words mattered?

After scoring, I replayed the 20 misses twice. I restored the original controls in one run and the original description in the other. **Nine** openings recovered with the original controls alone, **six** with the original description alone, and **five** still failed both ways. The writer sometimes moved instructions between fields, so a substitution can also duplicate or omit information.

For all four sliding puzzles the new controls worked once I restored the old description. The two number-merging puzzles went the other way. The new rules worked with the old key list. These diagnostic replays are outside the registered score. [Substitution test](substitute.py) · [Outcomes](substitutions.json)

## What changed in the player

“Keep the default settings and start with Enter” used to fail because the reader tried to match a key binding against the whole sentence. I let it recognize default settings, an opening gesture and a following task separately. For mouse games it can extract the gesture while keeping the target, destination and excluded colors available to the next decision. For a flying game it can connect the start key to a flap described in the other field. The visual checks and action acknowledgements still decide when to move on. [Patch](openings.patch) · [Focused tests](test_openings.py)

I checked 72 conflicting prompts in the original layout and again with the fields swapped. Each version acted on 28 in the original layout and two with the fields swapped. The trial added no new action or changed coordinates. The separate checks rejected all 40 altered control mappings and 32 opposite goals. [Previous](parent-conflicts.json) · [Trial](trial-conflicts.json) · [Mappings](adverse.json) · [Goals](opposites.json)

## Four paired games

I ran both players in the browser with the same earlier rewrite, seed and clock for each pair. They received identical pictures up to the first different move. The previous notebook waited through all four games. The trial requested its first input on frame 4 and the game applied it on frame 5 each time.

| Outcome | Earlier | Trial | Minimum |
| --- | ---: | ---: | ---: |
| Memory rounds in 30 seconds | 0 | 8 | 6 |
| Gates in the best flight in 45 seconds | 0 | 5 | 5 |
| Verified drops in 30 seconds | 0 | 8 | 8 |
| Targets hit in 30 seconds | 0 | 14 | 12 |

I checked 1,342 decisions, 5,368 images and 1,334 acknowledgements. Each game's last action has no next request to carry its receipt. The local trial replay matched all 671 decisions from 2,684 images and 667 receipts. [Recording at 4× speed](../../media/practice-demos/opening-actions/openings.mp4) · [Camera archive](cameras.tar.xz) · [Credits](LICENSE) · [Browser results](comparison.json) · [Local replay](local-replay.json)

The first video render failed because the command line used the drawing function's name for a loop variable. I kept the registered source and called its renderer through a [separate entry point](render.py).

## Regression checks

The installed notebook passed all 1,112 tests, 14 focused tests and ten earlier instruction tests. The serialized upload measured 946,943 bytes. All 596 moves and pictures from the four starter games matched. I also checked 168 clear shots, 120 optimal tile swaps, 167 hits in 168 exclusion cases and 1,003 hits in 1,008 hazard cases. It passed all 2,016 hazard controls. The practice decision stopped at the independent writing threshold, before any private save or ranked entry. [Suite](tests.json) · [Focused cases](test_openings.py) · [Size](serialization.json) · [Starters](stock-comparison.json) · [Shots](shots.json) · [Swaps](swaps.json) · [Exclusions](exclusion.json) · [Hazards](targets.json) · [Start wording](starts.json)

The starter reader initially rejected my experiment name in the build's mode field. The [compatibility check](check_starters.py) verifies the inherited movement and targeting modules, every module hash and the notebook digest, then supplies the parent’s combined layout label to the original reader in a temporary copy.

## Reproduce

Run these commands from this directory in the benchmarks checkout. The first command only needs Python. A successful reproduction of the measured miss prints the exact report and exits with code 1.

```sh
out=$(mktemp -d)
python -I -B grade.py . > "$out/results.json" || test "$?" -eq 1
cmp results.json "$out/results.json"
```

For the camera replay I used Python 3.12.11, the GGA 1.3 practice kit, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a native compiler and FFmpeg with libx264. Set `RUNS` to the local organizer practice tree, and `PARENT` to the directory containing the [rebuilt #383 notebook](../combined-briefs/README.md#reproduce). The opening and conflict judges are reused directly from that study.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_openings.py "$out/trial" "$KIT"
python -I -B ../combined-briefs/audit.py .. "$KIT" "$book" "$out/old.json" --fresh ../combined-briefs/independent.json
python -I -B ../combined-briefs/audit.py .. "$KIT" "$book" "$out/new.json" --fresh independent.json
python -I -B ../combined-briefs/conflicts.py .. "$KIT" "$book" "$out/conflicts.json"
python -I -B substitute.py . .. "$KIT" "$book" | cmp substitutions.json -
cp registration.json browser-freeze.json comparison.json "$out/"
tar -xf cameras.tar.xz -C "$out"
python -I -B compare.py "$out" .. "$KIT" "$out/checked.json"
cmp comparison.json "$out/checked.json"
python -I -B replay.py "$out" .. "$KIT" "$out/replay.json" --local
python -I -B render.py "$out" .. ../../site/fonts "$out/openings.mp4"
```

Compare the decisions, requests and Python hashes in the local replay. Timings and compiled binary hashes can vary.
