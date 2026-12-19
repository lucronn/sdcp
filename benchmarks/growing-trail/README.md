# When to turn in Snake

The first trail player steered toward the food and drove in a small circle around it. In one minute it pressed an arrow 281 times and ate nothing. It made the same mistake on all three settings.

The pictures explained it. At 2.00 seconds the player pressed Down. The gateway accepted the press at 2.05. The head moved one more square right at 2.20 and finally moved down at 2.40. In each game, 140 turns could be matched from the accepted key to the first picture of the new direction. All 420 had that extra straight step. [See the three pictures](first-turn.png) · [Check the input and movement times](first-turns.json)

I used the original browser game and the contest organizer’s local gateway. The notebook received JPEGs, the movement rules and legal controls. The two primary viewports had different seeds. In the wide-board wording check I changed “turn” to “steer”. That gave the previous contest player a fairer test. It issued 62 movement sequences and still collected no food. All six games delivered 299 of 299 decision turns. [Rules and settings](protocol.json) · [Test registered before play](https://github.com/lucronn/sdcp/issues/42) · [Game results](games.json) · [Original pictures and replies](games/)

The controller estimates the grid spacing and object colors from the picture. It identifies the head from the square that just became occupied. It plans around the visible body and uses edge wrapping when the brief describes it. The follow-up measures how many straight steps are visible after an accepted turn. It needs two consistent observations before planning one cell ahead. [First controller](growing_trail.py) · [Timing change](early-turns.patch) · [Frozen timing revision](early-identity.json)

## Reproduce the first games

Install Python, Pillow, NumPy and Polars. From this directory run the following commands.

```sh
python test_trail.py
python test_timing.py
python measure_trail.py
python turns.py --first
python draw_turn.py
```

The selected parent digest is recorded in the protocol. The ordinary contestant project must reproduce those bytes before the builder applies the change. Supply a new staging directory and a new notebook path for each build. The timing revision adds the `--early-turns` switch. [Reproducible build](build.py) · [Prepare the anonymous organizer kit](prepare.py) · [Ordinary gateway runner and picture recorder](../unfamiliar-paddle/play.py)
