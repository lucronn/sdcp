# One target and one color to avoid

I ran the [moving-target game](../pointer-openings/README.md) with the same seed, controls, artwork and timing. I added “Avoid green targets.” to the description. The previous player had a rule against acting when it saw two colors in a request. That rule also decided whether the player knew enough to press Start.

![At 26.6 seconds the previous player is on the title and the revised player has lit thirteen lamps. The final row shows all fourteen hits at 29.8 seconds.](comparison.png)

## What happened in the browser

Each browser rendered 600 pictures in 30 seconds. Both players received 149 packets with four pictures each. I checked all 148 available receipts on each side. The first four pictures matched. At 0.2 seconds the revised player pressed Start. The previous player skipped every turn. Its 596 supplied pictures all match the title screen.

The revised player took 14 shots and lit all 14 lamps. On the first shot, the red target was at x = 112. The player aimed 20 pixels ahead. By the last picture before the click, the center was at x = 128. The light turned white on the next frame. [Shot evidence](browser.json) · [Referee](browser.py) · [Figure](figure.py)

## Was this just the start button?

I also removed the menu from the test. I used the exact same 1,152 JPEGs as the earlier aim test and named one distractor that was already in each scene.

| Instructions | Previous player | Revised player |
| --- | ---: | ---: |
| One requested color | 144 hits | 144 hits |
| Same pictures, one other color explicitly forbidden | 0 hits | 144 hits |

The previous player skipped every opportunity under the second wording. With the change I saw zero wrong-color clicks and zero clicks after the target disappeared. [Original decisions and picture hashes](original.json) · [Before](control.json) · [After](paired.json)

I froze the player and drew a new seed. Eight colors give 56 ordered pairs. Each appeared at 480 × 320, 720 × 480 and 960 × 540. The instructions varied the order of clauses, used four ways to state a prohibition and put it in the description or the controls. The minimum was 160 hits. I recorded **167 hits, one skip and zero forbidden clicks**. The skipped picture contained an extra four-pixel-wide blue patch with no matching history. All 168 disappearance checks passed. The slowest of the 336 replies took **27.5 ms** against a 200 ms decision interval. [Freeze](freeze.json) · [Draw](draw.json) · [Fresh decisions](fresh.json)

The generated tracks stay separated and move at constant velocity. The player reads a positive instruction and a separate exclusion, checks for a primary click, then measures both colors in three pictures from the current packet. If an excluded object occupies the aim point or could move onto it, the player skips the shot. I tested crossings and contradictory instructions separately. [Player change](exclusions.patch) · [Focused tests](test_exclusions.py)

## A circle was the easy case

My first frozen player hit all 168 targets in an earlier draw. Then I put a wide green rectangle across the intended click. It took three shots it should have skipped. It was using the short side to estimate how far the rectangle reached.

I now check the full diagonal of the excluded region. My first attempt at this treated tiny JPEG color fragments as objects and cost 18 of the 144 shots. I restored the minimum size and fill checks. The final player passed the three rectangle checks, hit all 168 shots on the earlier draw and scored the 167 above on a new draw after a second freeze.

## Other checks

I ran 1,112 installed tests and 49 focused tests. The first draft broke four checks because the drag player shared a JPEG reader. I restored that entry point. The revised notebook passed all 334 movement cases, the original ten targeting exclusions and 232 drag cases. One drag on the earlier build took 211.4 ms during parallel testing. Repeating the 120 assignments gave a maximum of 10.6 ms. The final player passed all 120 twice, with maximum times of 16.2 and 20.2 ms.

The first attempt to start the earlier draw failed when a local verifier named `select.py` shadowed a Python module. I renamed the verifier and ran the same draw with the frozen player. [Measurements and failures](results.json) · [Build](build.json)

The four original public starters matched all 596 pictures and controls. The private Kaggle CPU save completed with all 34 source cells and seven compiled helpers verified. I selected this version for further practice. The ranked entry is still the earlier player. [Public starters](stock.json) · [Private save receipt](hosted.json) · [Issue 364](https://github.com/lucronn/sdcp/issues/364)

## Reproduce

Run from this directory. Use the [previous notebook](../merge-alignment/README.md) and its build folder as `PARENT`. Set `RUNS` to the practice runs folder, `SOURCE` to the installed bar-redraw source, `KIT` to the public organizer kit and `OUT` to a new working directory. The JPEG trials use Python 3.14.6 and Pillow 12.3.0. The practice browser uses the Python 3.12.11 environment from the previous run. The referee checks the generator and archived images before scoring.

```sh
python3 -B build_exclusions.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
python3 -B trials.py "$PARENT" "$KIT" ../unfamiliar-game-coverage "$OUT/control.json" --archive original.json
python3 -B trials.py "$OUT/trial" "$KIT" ../unfamiliar-game-coverage "$OUT/paired.json" --archive original.json
python -B browser.py play "$RUNS" .. "$PARENT/sdcp-contest.ipynb" "$OUT/before"
python -B browser.py play "$RUNS" .. "$OUT/trial/sdcp-contest.ipynb" "$OUT/after"
python -B browser.py compare .. "$OUT/before" "$OUT/after"
python3 -B figure.py .. "$OUT/before" "$OUT/after" "$OUT/comparison.png"
python3 -B trials.py "$OUT/trial" "$KIT" ../unfamiliar-game-coverage "$OUT/fresh.json" --fresh 2169569175949970737
```

Read `summary.passed` for the JPEG result. The control is expected to finish with zero hits.
