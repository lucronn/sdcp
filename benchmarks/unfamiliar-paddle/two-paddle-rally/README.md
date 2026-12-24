# One player, both ends of Pong

I gave the previous notebook both sets of keys. In a minute it returned one ball and let thirteen go past. The trial returned eight and missed three. Seven of the returns were in one rally, with six changes of paddle. Both notebooks received the same four opening pictures and answered all 299 scheduled decisions on the standard Mac court. [Watch the full minute side by side at 2×](../../../media/practice-demos/two-paddle-rally/both-ends-of-pong.mp4) · [Check the photographed contacts](standard-mac.json)

Both notebooks use the unmodified external Pong game and the organizer’s keyboard interface. The trial reads the two paddles and ball from a pair of recent game pictures. The ball’s direction picks the receiving side. The player projects its path, including wall bounces, then uses the key pair named for that paddle in the instructions. It abstains when it cannot establish a unique flight. The green marker in the recording comes from the actual decision code. Replaying the original requests reproduced all 299 controls. [Participant changes](rally.patch) · [299 camera decisions and their marks](intercepts.json) · [Replay code](intercepts.py)

The first ball was already close to the right paddle and both players missed. The successful rally started at 4.75 game seconds. At 50.50 seconds the left paddle missed again. The recording includes every passage. The independent scorer checks for a reversal at the paddle across five camera samples and counts a miss when the ball appears beyond the paddle. [Camera scorer](audit.py) · [Original recordings and frozen notebook](https://github.com/lucronn/sdcp/releases/tag/two-paddle-rally)

## Both window sizes

Each pair uses the same initial camera strip and the same minute of the same underlying game. The larger window changes the size of the game in the participant's thumbnail.

| Host | Window | Longest rally | Total returns | Misses | Replies, previous / trial |
| --- | --- | ---: | ---: | ---: | ---: |
| Mac | 800 × 600 | 1 → 7 | 1 → 8 | 13 → 3 | 299 / 299 |
| Mac | 960 × 680 | 1 → 1 | 1 → 4 | 13 → 8 | 299 / 299 |
| Ubuntu | 800 × 600 | 1 → 7 | 1 → 8 | 13 → 3 | 299 / 299 |
| Ubuntu | 960 × 680 | 1 → 1 | 1 → 4 | 13 → 8 | 299 / 299 |

[Mac camera scorecards](mac.json) · [Ubuntu camera scorecards](ubuntu.json) · [Original camera archives](https://github.com/lucronn/sdcp/releases/tag/two-paddle-rally) · [Ubuntu gateway run](https://github.com/lucronn/sdcp/actions/runs/51688932548)

## How early did it see the return?

After scoring the standard Mac game, I compared each recorded target with the ball’s pictured height as it reached the paddle. On **5 of 11** approaches the player produced a target between 1.0 and 1.4 seconds ahead. Its median error on those five was **5.5 pixels**. Using the ball’s height at the time of the prediction would have missed by **105.5 pixels** at the median. The other six approaches had no forecast in that window, including all three misses. [All eleven approaches](forecast-mac.json) · [Reproduce the reading](forecast_error.py)

## Reproduction

Use the public organizer SDK, the practice Python environment with Chromium installed, and the source archive and notebook from the five-rail-rows release. The registry builder checks the upstream HTML hashes. Both window sizes use the same underlying playing surface. The comparison is a practice experiment. [Frozen criteria](registration.md) · [Build and fixture identities](pins.json) · [Parent release](https://github.com/lucronn/sdcp/releases/tag/five-rail-rows)

```sh
python build.py /path/to/five-rail-rows/practice-source.tar.gz /path/to/official /tmp/rally-build
mkdir /tmp/rally-games
python prepare_courts.py /path/to/official /path/to/original-html /tmp/rally-games
python play_pairs.py /tmp/rally-games /tmp/rally-build/installed /path/to/five-rail-rows/sdcp-contest.ipynb /tmp/rally-build/sdcp-contest.ipynb
python audit.py /tmp/rally-games mac.json
python verify_requests.py /tmp/rally-games /path/to/official requests.json
python intercepts.py /tmp/rally-build/installed /path/to/official /tmp/rally-games/standard-trial intercepts.json
python film.py /tmp/rally-games mac.json both-ends-of-pong.mp4
```

The clean build compiled all six native helpers and passed 836 tests. On the original keyboard Breakout, keyboard Pong and mouse Breakout cameras, all 447 controls matched the selected notebook. [Build receipt](package.json) · [One-paddle comparisons](single-paddle-controls.json)
