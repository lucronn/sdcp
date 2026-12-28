# Can the snake still get out?

At 8:49.6 the snake was 85 squares long. Straight ahead it could reach 48 squares. Down gave it 491. The previous player went straight and crashed three seconds later. The trial turned down, reached food two seconds later and survived the rest of the ten minutes. [Watch both players](../../media/practice-demos/trail-escape/one-turn.mp4)

The two players had made the same 2,647 decisions. Their first 10,599 pictures matched. They both had one step left in the old direction before an arrow could take effect. The next pictures show the turn, the food and the reset. [Wide game and first split](wide.json)

| Board | Resets | Peak length | Food pickups |
| --- | ---: | ---: | ---: |
| Wide | 2 → 1 | 86 → 106 | 176 → 172 |
| Tall | 1 → 1 | 126 → 126 | 164 → 159 |

The change traded four pickups for an extra 20 squares of length and one fewer reset on wide. On the [tall board](tall.json) it postponed the crash by 12 seconds, from 7:15 to 7:27. Both snakes grew to 126, both crashed once and the trial collected five fewer items.

I ran 1,112 installed tests and 54 focused tests. The player matched all 596 pictures and replies on the [four public starters](stock.json). It also passed the 334 movement checks, the original 144 shots, ten exclusions and all 232 drag cases. The two color tests repeated the previous results of 144 hits in 144 and 167 in 168. It skipped one shot. It hit zero forbidden targets.

I selected this version for practice after the [private Kaggle CPU save](hosted.json) returned all 34 source cells and seven compiled helpers. The control and trial played on two known public boards. The test shows the cost of surviving longer on those boards. Kaggle's hidden games determine the leaderboard score.

## How I chose the turn

The player steers from pictures, the supplied controls and the previous action receipt. If it can get to food, it follows the usual route. If the way forward is blocked, it uses the existing escape rule.

I changed the case in between. The next square is clear and the player has lost the food route. It checks how many squares it can reach straight ahead, allowing for the step already in motion. It keeps going if the region fits the body or reaches the square the tail just left. Otherwise a turn needs at least twice as much space and four extra squares. The check needs a measured response delay of zero or one step. [Player change](escape.patch) · [Focused tests](test_escape.py)

![At three recorded forks, straight ahead reaches 48, 4 and 9 squares. Turning reaches 491, 36 and 69.](comparison.png)

The [previous notebook](../target-exclusions/README.md) reproduced all 8,997 decisions in three [recorded games](../growing-trail/vacated/README.md). I fed the trial those same pictures and the original action receipts. Three answers changed. Each map shows a separate decision on the old path. The second map shows where the old player was 1.6 seconds after the first. [Previous answers](parent-forks.json) · [Trial answers](trial-forks.json) · [Map renderer](figure.py)

I froze the code, drew a seed and compared its turns with a separate calculation that labels connected regions. They agreed on all 4,096 generated positions. Of those, 65 had a large enough side exit to justify turning early. The test includes boards with walls and boards where opposite edges connect. These are checks of the rule. Survival comes from the live games. [Freeze](freeze.json) · [Draw](draw.json) · [Positions](positions.json) · [Independent check](positions.py)

## How I scored it

Each player had 600 seconds in the local browser. The organizer rendered 12,000 frames. I checked the 11,996 pictures it delivered, all 2,999 decisions and all 2,998 available receipts per run. One reply comes after the final observation. The [picture reader](../growing-trail/measure_trail.py) counts a pickup when the head reaches the food, the body grows and food appears elsewhere. A reset is a drop from at least four squares to one.

I required fewer resets on wide and allowed an equal count on tall. Each run also had to reach the old peak and collect at least 90% as much food. The practice gateway returned an empty raw score. These are local measurements. [Criteria](https://github.com/lucronn/sdcp/issues/365) · [Scorer](compare.py) · [Build](build.json) · [Environment](environment.json) · [Selection](selection.json)

## Reproduce

Run from this directory. Use Python 3.12.11 with the dependencies in the environment file, Matplotlib, FFmpeg and the same browser. Set `PARENT` to the previous build folder, `SOURCE` to the installed bar-redraw source, `OFFICIAL` to the public organizer kit and `OUT` to an empty folder. The two installed trees below use the base source with the notebook's Python modules overlaid. The recorder can also share identical JPEGs with a prior recording after a byte comparison.

```sh
python -B ../growing-trail/prepare.py "$OFFICIAL" "$OUT/kit" --alternate-controls
python -B build_escape.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
for side in parent trial
do
  book="$OUT/trial"
  if [ "$side" = parent ]; then book="$PARENT"; fi
  tree="$OUT/$side-installed"
  cp -R "$SOURCE" "$tree"
  cp "$book"/modules/*.py "$tree/"
  python -B forks.py "$tree" "$OUT/kit" .. "$book/sdcp-contest.ipynb" "$OUT/$side-forks.json"
done
python -B figure.py "$OUT/parent-forks.json" "$OUT/trial-forks.json" "$OUT/comparison.png"
python -B positions.py "$OUT/trial-installed" "$OUT/positions.json" --seed 8392220670829597002
for side in parent trial
do
  book="$OUT/trial"
  if [ "$side" = parent ]; then book="$PARENT"; fi
  GGA_PER_GAME_CAP_S=900 python -B ../unfamiliar-paddle/play.py "$OUT/parent-installed" "$OUT/kit" "$book/sdcp-contest.ipynb" "$OUT/wide/$side" field_a --day 2026-12-19 --seed-salt gga-v1 --minutes 10
done
python -B compare.py .. "$OUT/kit" "$PARENT/sdcp-contest.ipynb" "$OUT/trial/sdcp-contest.ipynb" "$OUT/wide/parent" "$OUT/wide/trial" "$OUT/wide/comparison.json"
python -B replay.py "$OUT/wide" "$OUT/replay.mp4"
```

The scorer exits 0 for qualification, 1 for a measured miss and 2 for incomplete or inconsistent evidence. After a wide win, repeat the paired game and scorer with `tall`, `field_b` and `2026-12-21`.
