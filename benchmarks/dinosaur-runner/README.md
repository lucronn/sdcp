# Dinosaur through the contest gateway

The installed player waited to see the landing before jumping again. From three pictures of the descent, the new player queued its next jump **0.2 seconds earlier**. On Mac and Linux it cleared **44 cactus groups instead of 29**. On a second course it cleared **50 groups instead of 32** and was still running at the one-minute limit. I installed the new notebook on Mac and Linux after it passed the four public practice games on both. [Play the matched runs](earlier-jump.mp4)

## What appeared on screen

Each cell gives cactus groups cleared / last readable distance. A result shared by both hosts appears once.

| Course and limit | Installed | Shorter key hold | Earlier jump |
| --- | ---: | ---: | ---: |
| Original, 30 seconds | 21 / 273 | 21 / 273 | 21 / 273 |
| Original, 120 seconds | 29 / 366 | 29 / 366 | 44 / 508 |
| Different browser date, original seed, 60 seconds | 29 / 366 | 29 / 366 | — |
| Independent short-hold course, 60 seconds | 9 / 132 | 9 / 132 | — |
| Independent earlier-jump course, 60 seconds | 32 / 364 | — | 50 / 583 |

The start-only control hit the first cactus after 5.95 seconds, at distance 45. The installed player was still moving at the end of 30 seconds. [Watch the first obstacle](runner.mp4) · [First attempts](first-runs.json)

Shortening the Space hold made the runner reach standing height two frames earlier on each of two jumps. The next request still came at frame 780 and both runs showed the same GAME OVER picture at 782. The landing forecast moved the second request to 760 from 764. The cactus that had ended both runs appeared behind the new player at frame 785. The six obstacle strips leading up to the old collision matched.

![Runner height through the two jumps and the actual runner pictures at frame 763](shorter-jump.png)

## Four public contest games

| Host | Replies, installed → candidate | Race points | Maze points | Cavebots seconds on screen | Ship cash |
| --- | --- | --- | --- | --- | --- |
| Mac | 596 → 596 | 169 → 169 | 20 → 20 | 29.0 → 29.0 | 540 → 540 |
| Linux | 596 → 596 | 169 → 169 | 20 → 20 | 29.0 → 29.0 | 550 → 550 |

I installed the new notebook on Mac and Linux after it passed the four public practice games on both. Each native landing build passed 392 source tests. [Qualification and thresholds](qualification.json)

[Selected contest notebook](selected.ipynb) · [Mac registry receipt](mac-registry.json) · [Linux registry receipt](linux-registry.json)

## How I counted a jump

The organizer sent an 800 × 600 game picture 20 times a second. The notebook could choose a control every fourth frame. The referee looked for a cactus ahead of the runner, a pictured airborne runner as it approached, and the same group emerging behind. It read distance from the game's five HUD digits. For a game over it required both the lettering and restart icon. Reports include the frame number and picture digest for every clearance. The organizer supplied no official score for this external game.

The start-only notebook opens the game with the same Space key and then skips every runner decision. Its first changed reply came on frame 108 on both hosts, with the same picture as the installed player at that moment. The comparison is against that control. The 30-second cutoffs are still-running distances.

## Courses, builds and raw evidence

This is an external browser game served through a local copy of Kaggle's Generalist Gaming Agent gateway. The two machines used identical game files and all 32 organizer Python sources matched their reference copies. The participant received the gateway's anonymous description, controls, pictures and previous-input receipts. [Pinned game source](https://github.com/wayou/t-rex-runner/tree/5455bfa408ec6b707c7300ff194b7390733a766d) · [Fixture and source hashes](protocol.json) · [Mac receipt](mac-kit.json) · [Linux receipt](linux-kit.json)

Changing the practice date alone left the obstacle seed at 3510301554. The December 23 unsalted games are repeat runs on that course. For the independent comparisons I recorded the seed salts before playing and checked the seed recorded by the gateway and the obstacle pixels ahead of the runner. Each archive contains the original pictures, controls, organizer receipts and served notebook identity. [Test registration and first attempts](https://github.com/lucronn/sdcp/issues/65) · [Registered independent seeds](https://github.com/lucronn/sdcp/issues/65#issuecomment-7895598605)

Run `python summary.py` and `python landing_check.py` in this directory to regenerate the result files with Python 3.11+, NumPy, Pillow and Polars. Run `python verify_sources.py` to rebuild the frozen changes and test them against the published notebooks. The two native suites exercised the source used on Mac and Linux. [Original and short-hold results](results.json) · [Landing forecast results](landing-results.json) · [Release decision](selection.json)

The older 17-second clip used Chrome’s built-in Dinosaur game. Its original recording is archived separately. [Older prototype video](chromium-prototype.mp4) · [Recording receipt](chromium-prototype.json)
