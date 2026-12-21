# Finding the paddle inside the court

On four matched 30-second Breakout games, the installed notebook had **3–5 bricks missing at once**. The revision reached **12–16** and kept all three spare paddles on the first two courts. [Watch all four matched games](finding-the-paddle.mp4) · [Original game scorecards](enclosed-paddle/outcomes.json) · [Download the research notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-paddle-walls)

Each pair below shows the installed player first and the revision second.

| Court | Window | Peak bricks gone | Registered returns | Returns in the replay audit | Misses in the replay audit |
| --- | --- | ---: | ---: | ---: | ---: |
| A | 1024 × 768 | 5 → 15 | 2 → 4 | 2 → 11 | 3 → 0 |
| B | 1088 × 768 | 3 → 16 | 0 → 6 | 0 → 11 | 3 → 0 |
| C | 960 × 768 | 3 → 12 | 0 → 4 | 0 → 5 | 3 → 2 |
| D | 1152 × 768 | 3 → 12 | 0 → 2 | 0 → 3 | 3 → 2 |

The revision answered all 596 decisions. The registered test required at least four photographed returns on **each** court. D reached two. I kept the previous notebook selected on my Mac and published this one as a research build. [Selection decision](selection.json)

The original Breakout player could see the paddle and ball, but its estimate of the walls moved with the wallpaper. At 4.8 seconds on the first board it put the boundaries at x=0 and x=366 in its 400-pixel-wide view. The painted walls were at x=118 and x=281.5. [The earlier game and independent referee](../block-court/breakout/) · [Experiment record](https://github.com/lucronn/sdcp/issues/82)

## What changed

The first revision read both vertical edges of each rail at five heights. On the original board it caught the first incoming ball, then followed a mark near the score when the paddle touched a wall. It finished with one confirmed return and three misses. The installed notebook had two returns and three misses. The first revision also changed 90 of the 149 decisions in an older Pong replay. [First scorecards](outcomes.json) · [Older controls](older-paddles.json) · [First frozen change](paddle.patch)

The second revision sampled three stripes of the paddle while its outline was clear. When the outline joined a wall, the player could find the same width and stripes in the next picture. It returned four balls on the original board, with all three spare-paddle icons still showing. Fifteen bricks were missing together. On the wider board, the earlier shape detector had chosen a seam in the wallpaper below the court. [Second scorecards](at-the-wall/outcomes.json) · [See the two shapes in the original picture](which-paddle.jpg) · [Pixel coordinates](diagnosis.json)

The third revision looked for a paddle at the foot of two rails, with a textured playing area above it. It matched **all 447 controls** from three earlier games, including keyboard Pong and mouse-controlled Breakout. Each comparison replayed the actual organizer pictures, timing and previous action receipt through both contestants. [Three-game compatibility check](enclosed-paddle/older-paddles.json) · [Final frozen change](enclosed-paddle/paddle.patch)

I also ran the revision through the four regular contest games. All **596 controls and 596 decision pictures** matched the installed notebook. Both runs showed 169 racing points, 20 maze points, at least 29 seconds of Cavebots battle and $540 earned in Asteroid Capitalist. [Four-game comparison](regular-games.json)

| Original picture and action archives | Installed | First revision | Second revision | Third revision |
| --- | --- | --- | --- | --- |
| A | [Installed](../block-court/breakout/game.tar.gz) | [Walls](A-trial/game.tar.xz) | [At the wall](at-the-wall/A-guard/game.tar.xz) | [Inside the court](enclosed-paddle/A-court/game.tar.xz) |
| B | [Installed](B-installed/game.tar.xz) | [Walls](B-trial/game.tar.xz) | [At the wall](at-the-wall/B-guard/game.tar.xz) | [Inside the court](enclosed-paddle/B-court/game.tar.xz) |
| C | [Installed](at-the-wall/C-installed/game.tar.xz) | — | [At the wall](at-the-wall/C-guard/game.tar.xz) | [Inside the court](enclosed-paddle/C-court/game.tar.xz) |
| D | [Installed](enclosed-paddle/D-installed/game.tar.xz) | — | — | [Inside the court](enclosed-paddle/D-court/game.tar.xz) |

## How the score was checked

Each game ran for 30 seconds on the local organizer. Both notebooks saw the same opening picture, instructions, seed, viewport and decision clock within each comparison. Game names and genres were withheld. The contestant only had the delivered pictures, control descriptions and input receipts. The referee ran separately after each game. [Registered criteria](registration.md) · [Second registration](at-the-wall/registration.md) · [Third registration](enclosed-paddle/registration.md)

The referee uses the same five consecutive pictures as the original study. A return needs a descending ball to turn upwards over the paddle. A miss needs a ball to cross the paddle's top edge outside its span and keep descending. The game can lose a life while the ball is partly hidden at the side, so the scorecards also retain every confirmed change in the spare-paddle icons. A brick counts as missing after three interior samples agree for four consecutive pictures. The reported brick count is the largest number missing together. Each court is checked against both painted side rails before applying the referee coordinates. [Referee](score.py) · [Original contact rule](../block-court/breakout/contacts.py)

## Two losses the first count missed

Two spare-paddle icons disappeared on D, yet the first count showed zero misses. In each crossing picture, a dark speck away from the ball made its footprint look too wide. I measured clusters of touching pixels and required exactly one ball-sized cluster. The same five-picture rule now caught both misses. The ball was **67 pixels** beyond the paddle at 8.65 seconds and **42 pixels** beyond it at 13.85. [Audit method recorded before the final C game](referee-note.md) · [Extra events with the original frame hashes](component-audit.json)

Across the four matched games this check kept every previously verified encounter and found 14 additional returns by the revision. The replay uses these counts. The adoption decision uses the original counts. The archived title screen produced zero contacts across 596 pictures. [Independent reader](component_audit.py) · [Test cases](test_component_audit.py)

## Reproduction

With Python 3.11 or later, NumPy and Pillow installed, run `python score.py --check`, then repeat with `--study at-the-wall` and `--study enclosed-paddle`. The verifier checks the archive and every original JPEG digest, the notebook identity, seed, viewport, timing and action receipts. It also requires the original A scorecard to reproduce the five encounters already published.

To rebuild a notebook, start with the [previous Mac-selected notebook](https://github.com/lucronn/sdcp/releases/download/pictured-tetris-court/sdcp-contest.ipynb). Run `python ../../unfamiliar-paddle/pointer/build.py parent.ipynb result.ipynb --patch-folder enclosed-paddle` from this directory. Use `.` or `at-the-wall` for the earlier revisions. [Notebook identities](enclosed-paddle/identity.json)

Run `python component_audit.py --check` to reproduce the second count. The release source includes all 22 picture fixtures used by the notebook tests. A clean extraction built the identical notebook, compiled all six native helpers and passed 464 tests on the Mac with the organizer SDK available. [Clean-source test output](enclosed-paddle/portable-tests.txt)

To repeat timed practice, run `python prepare_cases.py competition.zip /tmp/paddle-cases` with the organizer ZIP. Pass each registry, notebook and game key `bricks` to the [practice recorder](../../unfamiliar-paddle/play.py), with `--minutes .5` and the matching date and seed salt listed in [the four case definitions](score.py). The organizer reports no numeric score for this external game.
