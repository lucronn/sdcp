# When to turn in Snake

I asked the same three players to collect food on the same board for one minute. The previous contest notebook and the first trail controller ate nothing. The version that learned when an arrow took effect ate **22 pieces of food** and grew to 26 squares. It used 33 arrow presses. The first controller used 281. [Watch the full minute side by side](replay.mp4)

| One-minute setting | Previous player | First trail controller | Learns the turn timing | Longest timed snake |
| --- | ---: | ---: | ---: | ---: |
| Wide board | 0 | 0 | 22 | 26 |
| Tall board | 0 | 0 | 17 | 21 |
| Wide board with alternate wording | 0 | 0 | 22 | 26 |
| Fresh seed and window size | 0 | — | 20 | 24 |

The alternate wording uses the same seed and window as the first row. The older player recognized those instructions and moved 62 times. The fresh seed was registered before the revised notebook played any games. Every run received all 299 turns. The counter credits a pickup after the head reaches the old food, the food reappears elsewhere and the pictured body grows. The timed player had no visible resets in these four games. Snake here is an external browser game running through Kaggle’s local practice gateway. The results are food counted from the pictures. [Game pictures and confirmed pickups](timed-games.json) · [Fresh seed registered before play](https://github.com/lucronn/sdcp/issues/42#issuecomment-7870803441)

Replaying the eleven original runs produced the same 3,289 replies. Swapping all three color channels in the four timed runs preserved their 1,196 choices. The color check reruns the participant on the recorded sequence. [Decision replay receipts](decisions.json) · [Replay program](replay_decisions.py)

The first trail player steered toward the food and drove in a small circle around it. In one minute it pressed an arrow 281 times and ate nothing. It made the same mistake on all three settings.

The pictures explained it. At 2.00 seconds the player pressed Down. The gateway accepted the press at 2.05. The head moved one more square right at 2.20 and finally moved down at 2.40. In each game, 140 turns could be matched from the accepted key to the first picture of the new direction. All 420 had that extra straight step. [See the three pictures](first-turn.png) · [Check the input and movement times](first-turns.json)

I used the original browser game and the contest organizer’s local gateway. The notebook received JPEGs, the movement rules and legal controls. The two primary viewports had different seeds. In the wide-board wording check I changed “turn” to “steer”. That gave the previous contest player a fairer test. It issued 62 movement sequences and still collected no food. All six games delivered 299 of 299 decision turns. [Rules and settings](protocol.json) · [Test registered before play](https://github.com/lucronn/sdcp/issues/42) · [Game results](games.json) · [Original pictures and replies](games/)

The controller estimates the grid spacing and object colors from the picture. It identifies the head from the square that just became occupied. It plans around the visible body and uses edge wrapping when the brief describes it. The follow-up measures how many straight steps are visible after an accepted turn. It needs two consistent observations before planning one cell ahead. [First controller](growing_trail.py) · [Timing change](early-turns.patch) · [Frozen timing revision](early-identity.json)

## Public practice

All 596 Mac pictures and moves in the ordinary four-game circuit matched the installed player. The scores on Mac were 169 race points, 20 maze points, two paid buildings and $540 in the flight game. On Linux the timed notebook received all 596 turns. The previous player received 591. The race went from 167 points to 169, and the other three outcomes held at 20 maze points, two buildings and $550. The two players made the same decision on every shared, identical Linux picture. Both hosts passed 350 project tests. [All six circuits](circuits.json) · [Suite output](suites/) · [Selection criteria](qualification.json)

The new notebook adds the trail module and changes two methods in the unfamiliar-game handler. All other notebook cells matched their previous source. [Source comparison](source-scope.json) · [Ordinary builder](build.py)

The timed notebook is now the selected contest player on Mac and the Linux VM. A fresh six-second maze launch from each active link earned one point and first pressed an arrow on frame 64. The Mac received 29 of 29 decisions. Linux received 28 of 29. These are local practice results. [Installed notebook and fresh games](selection.json) · [Original selection receipts](selected/)

## Reproduce the measurements

Install Python, Pillow, NumPy and Polars. From this directory run the following commands.

```sh
python test_trail.py
python test_timing.py
python measure_trail.py
python turns.py --first
python draw_turn.py
python measure_trail.py --early
python turns.py
python circuits.py
python qualification.py
python selected.py
python render.py
```

The selected parent digest is recorded in the protocol. The ordinary contestant project must reproduce those bytes before the builder applies the change. Supply a new staging directory and a new notebook path for each build. The timing revision adds the `--early-turns` switch. [Reproducible build](build.py) · [Prepare the anonymous organizer kit](prepare.py) · [Ordinary gateway runner and picture recorder](../unfamiliar-paddle/play.py)
