# Avoiding a collision in ten-minute Snake games

I gave two versions of the contest notebook the same ten minutes of Snake. On the wide board, teaching the player to turn when the next square was blocked grew its longest snake from **48 to 77 squares** and cut its restarts from **six to three**. Its longest snake on the second seed grew from **60 to 85**. It collected about 6% less food on both boards. [Watch the first saved turn in real time](first-turn.mp4) · [Watch all ten minutes in one minute](ten-minutes.mp4) · [See both growth curves](length.png)

![Both players see the same food and only one keeps its 36 squares](first-turn.gif)

| Board | Player | Longest snake | Restarts | Confirmed food | First restart | Longest gap between food |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Wide | Installed at start | 48 | 6 | 195 | 89.0 s | 7.6 s |
| Wide | Trial | 77 | 3 | 184 | 116.4 s | 22.4 s |
| Fresh seed | Installed at start | 60 | 4 | 202 | 126.8 s | 7.4 s |
| Fresh seed | Trial | 85 | 4 | 190 | 132.4 s | 13.4 s |

The notebooks chose the same first 441 moves on the wide board. At 88.4 seconds the previous player waited. The trial pressed Right. Three moves later the previous player had one square and the trial still had 36. On the second seed they matched for 630 decisions before the trial pressed Down. Three moves later it still had 50 squares. All four runs answered all 2,999 scheduled turns. [See the three pictures](three-moves.png) · [Compare both first changed moves and their receipts](changes.json)

I replayed every trial decision from the original pictures and input receipts. The new rule produced 40 presses on each board. The gateway accepted all 80. In nine cases the food had just disappeared from view. In the other 71 it was visible and the player had no usable route to it. [Replay trace](fallback-uses.json) · [Check the occupied cells, open turns and key receipts](emergency.json)

## Ordinary contest practice

Both notebooks produced the same four practice outcomes on the Mac. On Linux the trial scored 148 against 169 in the race, earned 500 against 550 in flight, and measured 28.8 against 29.0 seconds of cave battle with two buildings in both. The maze score was 20 for both. The first Linux circuit shared the guest with a separate live desktop game for part of the run. The original study registered one paired repeat for each lower Linux outcome. Both hosts passed all 350 existing tests with the organizer kit on the Python path. Earlier suite launches had omitted that kit and stopped on imports. [Four-game archives and first results](ordinary.json) · [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt)

## Paired Linux repeats and selection

| Measure | First previous | First trial | Repeat previous | Repeat trial |
| --- | ---: | ---: | ---: | ---: |
| Race points | 169 | 148 | 167 | 169 |
| Cave buildings and battle duration | 2 buildings, 29.0 s | 2 buildings, 28.8 s | 2 buildings, 29.0 s | 2 buildings, 29.0 s |
| Flight earnings | 550 | 500 | 550 | 550 |

I selected the trial notebook on the Mac and Linux after the registered comparisons. The Mac build reproduces the selected notebook from the editable contestant sources. The Linux registry serves the same bytes and its frozen source rebuild matches. Both active notebooks scored one point in a fresh six-second maze. The Mac received all 29 scheduled turns and Linux received 28. [Selection checks](qualification.json) · [All six repeated episodes](repeats/) · [Registry receipts and fresh maze games](selected/) · [Verified active notebooks](selection.json)

## How the games were run

I used the existing anonymous Snake fixture and the organizer’s local practice gateway. The wide board rendered at 800 × 600 on the December 19 clock. The second seed rendered at 720 × 680 on the December 20 clock. Both used the same unmodified game source, arrow-key instructions and ten minutes of game time. Each observation supplied four successive JPEGs. The notebook saw the pictures, instructions and previous action receipt. The organizer supplied no score for this external game. [Registered conditions](protocol.json) · [Public registration](https://github.com/lucronn/sdcp/issues/43) · [Pinned game source and earlier boards](../README.md)

I counted a pickup when the head reached the pictured food, the food moved and the snake grew within twelve frames. A collapse required adjacent pictures showing at least four squares and then one square. The files include every source picture the gateway delivered, the key replies, the served notebook identity and the organizer’s Parquet row. Images are stored once per unique JPEG. Repeated frames keep their original timestamps. [Measurement code](audit.py) · [Control runs on both boards](controls.json) · [First-attempt comparison](paired.json)

### The first lost snake

During a separate four-minute scouting game, the installed player collected 81 food and reset twice. At 88.4 seconds its head reached a food square. The next food was briefly invisible. One forward move was already committed. The following square was occupied, and both side squares were clear. The player waited, grew to 36 visible squares, overlapped itself, and restarted at one square. The first scouting launch had stopped before play because its dataset directory was missing. The successful run used the installed organizer dataset. [Four-minute source recording](scout-wide.tar.xz) · [Verify the positions and both resets](diagnostic.json)

The trial keeps its existing route to visible food. If it has no route and moving straight would hit its body or a wall, it can now turn toward the side with more open space. It uses the delay measured from acknowledged keys earlier in that game. I froze the notebook before its two long runs. Rebuilding the trial changed one notebook cell, the growing-trail controller. [Exact change](steer-when-blocked.patch) · [Notebook and source hashes](identity.json) · [Timestamped freeze](https://github.com/lucronn/sdcp/issues/43#issuecomment-7873793830)

### Reproduction

Run these in this directory with Python, NumPy, Pillow and Polars. The video renderer calls FFmpeg and the chart uses Matplotlib. `replay_choice.py` and `replay_decisions.py` also take the frozen contestant project and the organizer dataset paths. `freeze.py` rebuilds the installed parent before applying the recorded change.

```sh
python -m unittest discover -p 'test_*.py'
python diagnostic.py
python audit.py --roles control trial
python compare.py
python check_emergency.py
python replay.py
python trajectory.py control trial
```
