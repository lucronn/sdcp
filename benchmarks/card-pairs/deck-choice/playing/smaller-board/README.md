# Choosing the Mac notebook on a smaller board

Both notebooks start on the original six-deck chooser and have one minute to find five pairs. This comparison shrinks the window from 960 × 800 to 840 × 700 and uses a shuffle neither notebook had played. The installed notebook runs first and the frozen challenger second. The evaluator supplies no opening click. [Test registered before play](https://github.com/lucronn/sdcp/issues/71#issuecomment-7904797436) · [Parameters](parameters.json) · [Game and artwork credits](../../#original-game-and-artwork)

The challenger must clear all five pairs, beat the installed notebook on this same shuffle, and pass the two clocks and control replays. It qualified for this test by finishing the two larger boards and reproducing the earlier fruit, emoji and four public competition games. [Development results](../results.json)

## Result

The previous notebook answered all 299 turns without choosing a deck. The challenger clicked a deck at 0.8 seconds and cleared **all five pairs in 38.2 seconds**. Both runs replayed exactly. I selected `08cda412` on my Mac and rebuilt the same notebook from the active sources. [13-second comparison](same-shuffle.mp4) · [Both scorecards](comparison.json) · [Mac installation record](selection.json) · [Selected notebook and full original runs](https://github.com/lucronn/sdcp/releases/tag/card-player-mac-selection)

## Why the first count was four

The first checker shrank each card to 32 pixels across. It counted four pairs. A second check on unscaled pictures counted three when it assumed both icons landed at exactly the same point within a card. The smaller window placed some printed edges about one pixel apart. I retained both readings and checked the original pictures at their measured centers, allowing at most two camera pixels of displacement. All three checks use the same shape-overlap and color thresholds. The contestant and the two recordings stayed frozen. [Initial scorecard](thumbnail-comparison.json) · [Fixed-center native reading](smaller-candidate/native-matches.json) · [Five original pairs side by side](five-pairs.jpg)

On all 45 combinations of the ten pictured faces, the centered check identified the five pairs the game removed and rejected the other 40. The pictures show the last two loaders together at 37.1 seconds and both squares empty at 38.2. The entire board area was empty at 40 seconds. At the end, the game displayed its opening deck chooser again. [Last two faces](smaller-candidate/witness/742.jpg) · [Empty board](smaller-candidate/empty-board.jpg) · [Returned chooser](smaller-candidate/finish.jpg) · [Picture audit](picture-audit.json)

## Reproduce the selection and recording

Use the [original game manifest](../../fixture.json) and replace its viewport, date, duration and seed salt with the values in `parameters.json`. Pass this manifest to the [fixture preparer](../../../prepare.py) and use the same [practice recorder](../../../../unfamiliar-paddle/play.py) as for the larger boards. Download all game archives to one directory, then check the smaller and larger comparisons together.

```sh
python compare.py --archives /path/to/archives --check
python ../../../rejections/replay.py /path/to/archives /tmp/same-shuffle.mp4 --story story.json
```
