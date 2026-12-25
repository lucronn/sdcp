# The pictures arrived on the next turn

A missed decision and a missing picture have different consequences for a memory game. The player already reads the organizer’s recent pictures and history. The scorekeeper counted only the recent strip. I corrected the scorekeeper and the two published replays that had shown a blank screen for frame 8. [Watch the blue flash arrive in history](https://lucronn.github.io/sdcp/#replay-9da3d36eabc9b1f6) · [Original experimental game cameras](https://github.com/lucronn/sdcp/releases/tag/practice-camera-history)

## What happened in the Ubuntu games

In the most recent comparison both notebooks saw **596 pictures and cleared six rounds in all four games**. Each received the frame-8 decision on two starts. In the other two the organizer moved directly from decision 4 to decision 12 and sent pictures 5–8 with decision 12. The earlier report counted 592 recent pictures in those games and left the round total unverified. The previous one-thread experiment also produced six rounds in all eight games. Its single-thread build met the decision deadline in two games and its default-thread build in zero. Both experiments still missed their registered cadence targets. [Corrected paired results](../flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/ubuntu-games.json) · [Corrected single-thread results](../flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/ubuntu-rematches.json)

| Audit of four releases | Result |
| --- | ---: |
| Archived games rescored | 44 |
| Organizer requests matched byte for byte | 6,523 |
| Previously uncounted pictures delivered in history | 80 |
| Games with all 596 pictures | 43 |
| Genuine gap in the remaining game | 52 pictures |

The camera supplies at most eight pictures in its history strip. In one Mac duplicate-menu run, the recent strips contained 536 pictures and history supplied another eight. Its round total is still unknown. [All games, delivery times and round evidence](rechecked.json) · [Recompute from released archives](recheck.py)

## What the player did with a late flash

One diagnostic held an already computed reply for 240 ms on frame 12. The game clock kept running. The next decision was frame 20. Its history contained four original pictures of the blue pad during its flash, captured on frames 13–16. The player clicked blue on frame 20 and completed six rounds in the live game. [Actual pictures, clicks and visible pad responses](delay-games.json) · [Timing wrapper](delay.py)

On replay the released notebook reproduced **148 of 148 live replies**. I then removed just those four history pictures from the frame-20 request. The current picture, instructions and remaining recorded inputs were identical. The first difference was immediate. The player waited on frame 20. Across the fixed recording, 24 replies differed. Only the original live game supplies a round total. [Request and reply comparisons](replay.json) · [Fresh ordinary games and duplicate controls](fresh-games.json) · [Registered diagnostic](delay-test.md)

A fresh Ubuntu runner independently downloaded the original archives and experimental player, reproduced all 44 per-game results and matched all 148 recorded replies. It reproduced the click-to-wait change on frame 20. [Ubuntu receipt](ubuntu-verification.json) · [Public verification run](https://github.com/lucronn/sdcp/actions/runs/51718599092)

## How a round is verified

The scorer reconstructs the organizer request and checks it against the recorded byte length and digest. It verifies each referenced JPEG. Each picture has a capture frame and a decision on which the player received it. Repeated identical pictures at the same capture time count once. Conflicting evidence fails verification. A complete picture timeline passes to the existing independent scorer, which checks the level heading, flashed pad sequence, actual click acknowledgements and visible pad responses. Decisions retain their original timestamps. [Timeline implementation](../../unfamiliar-paddle/camera_replay.py) · [Round scorer](../flash-format/independent-modes/audit_camera.py) · [Missing or conflicting evidence tests](controls.json)

## Reproduce

Use the dependencies pinned under `benchmarks/submission-output/public-roster/owned-reader/arm-linux`. Use the public organizer kit and paired reader staged with `benchmarks/submission-output/public-roster/hosted-linux/prepare.py` and the paired-reader `release.json`. From this directory, set `PYTHONPATH` to the absolute path of that kit. Run the following with your staged package and an empty work directory.

```sh
python recheck.py "$work/archives" "$kit" "$work/rechecked.json"
cmp "$work/rechecked.json" rechecked.json
python check_controls.py "$work/archives" "$kit" "$work/controls.json"
cmp "$work/controls.json" controls.json
```

For the diagnostic replay, unpack the release’s `delay-games.tar.gz` under `$work/delay/games`. Copy `delay-games.json` to `$work/delay/games.json` and `diagnostic-builds.json` to `$work/delay/builds.json`. Run `python replay.py "$work/delay" "$kit" "$package" "$work/replays" "$work/replay.json"`. With the local English engine installed, this sends the original requests to the frozen notebook and tests the same history ablation. To render the film, run `python film.py "$work/delay/games" "$work/the-late-flash.mp4"`.
