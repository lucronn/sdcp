# Remembering a pair the game turned down

The first notebook kept a picture of each card it had seen. It forgot what happened when it tried two of them together. On the original emoji board it chose two different cats 26 times. After the first rejection, that's **25 repeat requests**. [Original minute and card pictures](../) · [Every two-card request and the frames showing what happened](known-first-mismatches.json)

On the same board the repair tried those two cats once. At 15.8 seconds the first player went back to the cat on the left. The repair chose a covered card on the right. By **33.05 seconds** all eight pairs were visible. The game had rejected seven combinations and the repair never asked for one again. [Original final screen](known-emoji/finish.jpg) · [All 15 two-card attempts](known-emoji/mismatches.json)

I kept the two intermediate runs. Remembering rejected squares took the same board from two matched pairs to five. At five, the notebook stopped with two identical cats face up because their images fell between sample rows. Comparing faces half a sample apart got it to six. It then spent the rest of the minute looking at two matching cherries. [Five-pair screen](emoji-diagnosis/finish.jpg) · [Six-pair screen](emoji-alignment/finish.jpg)

The revised player waits to see both selected faces and then both original backs before recording a rejection. It excludes those squares from future pairings in either order. It also times how long mismatches take to turn back over. If two uncertain faces stay up for at least 2.2 seconds and twice the longest observed rejection, it can try a third card. Seeing the third face while the previous two remain visible confirms that the game accepted the pair. [Notebook implementation](card_pairs.py) · [Regression tests](test_rejections.py)

## The fresh shuffle

The first player found six of eight pairs. Its last click, at **25.4 seconds**, uncovered a cat in the bottom-right square. It remembered all 16 locations but couldn't choose a unique partner. It answered the next 172 turns without clicking. The repair tried the remembered candidate that looked closest, ruling out pairs the game had already rejected. All eight pairs were visible by **29.65 seconds**. Both notebooks got 299 of 299 turns on the same starting board. [Watch the two boards](same-two-cats.mp4) · [First player's final screen](fresh-emoji-first/finish.jpg) · [Repair's final screen](fresh-emoji-repair/finish.jpg) · [Notebook fingerprint published before either fresh game](https://github.com/lucronn/sdcp/issues/71#issuecomment-7904363759)

## How to check it

| One minute per board | First trial | Repair | Rejected pairs the repair tried again |
| --- | --- | --- | --- |
| Original emoji board | 2 of 8 | 8 of 8 by 33.05 s | 0 of 7 |
| Fresh emoji shuffle | 6 of 8 | 8 of 8 by 29.65 s | 0 of 6 |
| Fresh fruit shuffle | No paired control | 6 of 6 by 23.45 s | 0 of 3 |

The repair made 38 two-card attempts across these three boards. The pictures show 22 matches and 16 rejections, accounting for every attempt. All 897 scheduled replies arrived. Each recorded control was reproduced from the original observations. The times above mark when the final picture settled. [Fresh fruit finish](fresh-fruit-repair/finish.jpg) · [Per-board checks](results.json)

On the four public competition games, all 596 pictures and controls matched the installed notebook’s recorded run. The repair passed all 428 source tests and qualified for the separate selection game. That game opened with six illustrated deck choices. Both players answered all 299 turns without choosing a deck, so I kept the existing notebook installed. [Four-game record](candidate-roster.json.gz) · [Source test output](source-tests.txt) · [Independent game and replay](../deck-choice/)

Each archive contains the original 20 Hz pictures, requested actions, receipts and organizer output. An independent check uses the card centers in the full-size game pictures. It looks for two acknowledged clicks, two consecutive pictures with both faces exposed, then a picture with both original backs restored. It counts a retry in either order. A final click can be requested without another picture arriving to acknowledge it. [Picture and receipt checker](mismatches.py)

Download the [first frozen notebook and original emoji game](https://github.com/lucronn/sdcp/releases/tag/remembering-card-pairs) and the [new notebooks and game archives](https://github.com/lucronn/sdcp/releases/tag/card-memory-fresh-shuffle). Put the game archives in one directory. From this study directory, run the following with Python 3.11 or later, Pillow, NumPy and Polars. Rendering the film also requires FFmpeg.

```sh
python rebuild.py /path/to/card-memory-first.ipynb /tmp/card-memory-feedback.ipynb
python score.py --check --archives /path/to/archives
python replay.py /path/to/archives /tmp/same-two-cats.mp4
```
