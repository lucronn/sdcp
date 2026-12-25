# When the paddle touches the wall

The first two-paddle reader lost sight of both ends as soon as one paddle ran into a wall and its outline joined the wall. At 960 × 680 the independent camera could still see both white paddles. The player had usable positions on just 35 of 299 decisions. Its longest rally was 1 return.

The revision measures the light or dark paddle on two lines while the outline is clear. If it loses the outline, it compares both lines with their neighbors. It accepts the position only when each line still shows a single paddle-width run and the two agree on the center. On those very same 299 decisions it could locate both paddles 283 times. Its largest error on the accepted centers was 5.25 original pixels. [Every position compared with the independent camera](replayed-paddles.json) · [Participant source change](recovery.patch)

In a new minute on the wider court its longest rally reached **9 returns**, and **one ball** went past the paddles. The first two-paddle notebook had let 8 go past. The recording covers the full minute at twice game speed. Amber lines mark frames where the new player had to recover the paddles. The green marker is its own predicted intercept. [Watch the full comparison](../../../../media/practice-demos/paddle-at-the-wall/both-paddles-at-the-wall.mp4) · [All 299 reproduced controls and visual marks](intercepts.json)

| Host | Window | Longest rally | Total returns | Misses | Replies, previous / trial |
| --- | --- | ---: | ---: | ---: | ---: |
| Mac | 800 × 600 | 7 → 9 | 8 → 9 | 3 → 1 | 299 / 299 |
| Mac | 960 × 680 | 1 → 9 | 4 → 9 | 8 → 1 | 299 / 299 |
| Mac | 1024 × 720 | 1 → 9 | 4 → 9 | 8 → 1 | 299 / 299 |
| Ubuntu | 960 × 680 | 1 → 9 | 4 → 9 | 8 → 1 | 299 / 299 |

The 1024 × 720 window was held out until the second notebook was frozen. All three sizes use the same external Pong game and the same underlying court. Every pair started with matching pictures. A return requires the ball to reverse at a paddle. A passage beyond either one ends a rally. [Mac scorecards](mac.json) · [Ubuntu scorecard](ubuntu.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51689531557) · [Criteria frozen before play](registration.md) · [Original recordings and packaged source](https://github.com/lucronn/sdcp/releases/tag/paddle-at-the-wall)

The package built from the previous release, compiled six native helpers and passed **838 tests**. On the previous three single-paddle cameras, all 447 moves still matched the selected notebook. This notebook subsequently passed selection on reflected courts and the four standard games. [Selection evidence](qualification/) [Package receipt](package.json) · [Single-paddle controls](single-paddle-controls.json)

![The original paddle touches the bottom wall. The two marked strips locate its center at 579.8 pixels.](one-frame.png)

## Reproduction

Use the organizer SDK and the two-paddle-rally release archive. With the previous standard and wide games retained in FILES and their fixture kits prepared, run the following commands.

~~~sh
python build.py /path/to/two-paddle-rally/practice-source.tar.gz /path/to/official /tmp/wall-build
mkdir /tmp/wall-games
python play_wall.py /tmp/wall-games FILES /tmp/wall-build/installed /path/to/first.ipynb /tmp/wall-build/sdcp-contest.ipynb
python score_wall.py FILES /tmp/wall-games mac.json
python guard_evidence.py /path/to/first-installed /tmp/wall-build/installed /path/to/official FILES replayed-paddles.json
python ../intercepts.py /tmp/wall-build/installed FILES/kit-wide /tmp/wall-games/wide-trial intercepts.json
python film_wall.py FILES/wide-trial /tmp/wall-games/wide-trial mac.json both-paddles-at-the-wall.mp4
~~~
