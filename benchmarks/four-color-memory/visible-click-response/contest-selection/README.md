# One contest player for the memory board and both paddles

The previous contest download spent both 30-second memory games on the start menu. I restored the menu and flash reader from an earlier experimental player to the release that can correct reversed paddle controls. Only two of the original notebook cells changed and one was added. This was an integration change. [Source changes](menu.patch) · [Notebook and camera archives](https://github.com/lucronn/sdcp/releases/tag/contest-memory-paddle)

| Completed rounds in 30 seconds | Previous download | Earlier experiment | Combined download |
| --- | ---: | ---: | ---: |
| Mac Easy | 0 | 0 | 6 |
| Mac Hard | 0 | 8 | 8 |
| Ubuntu Easy | 0 | 6 | 6 |
| Ubuntu Hard | 0 | 8 | 8 |

A round counts when the camera shows the required flashes, the input log and visible pad responses confirm the clicks, and the next level appears. All twelve games supplied all 149 decisions and 596 pictures. [Watch the two Mac Hard games](../../../../media/practice-demos/contest-memory-paddle/the-player-that-left-the-menu.mp4) · [Mac readings](mac-fresh.json) · [Ubuntu readings](ubuntu-fresh.json)

I replayed 32 short episodes through one copy of the Kaggle-saved player, then reversed the order. All 6,418 moves in each direction matched the recorded moves and clean processes on Mac and Ubuntu, including the switched paddle controls. In separate fresh runs all four standard games matched the previous release on 596 decisions and decision-time pictures per host. The package passed 866 installed tests, both Ubuntu notebook layouts and a private Kaggle CPU save. Kaggle produced its ordinary placeholder on save. The practice runs supply no leaderboard score. [Mac replays](mac-boundaries.json) · [Ubuntu replays](ubuntu-boundaries.json) · [Archive procedure](../../../submission-output/episode-boundaries/) · [Mac standard games](mac-stock.json) · [Ubuntu standard games](ubuntu-stock.json) · [Kaggle receipt](hosted.json) · [Selection criteria and decision](qualification.json)

A fresh installation from the public release completed eight confirmed Hard rounds and repeated all 149 moves and 596 pictures in a new game. [Installed-entry receipt](normal-entry.json)

### One frame that still matters

At 0.50 seconds one Mac Easy recording still showed the menu and the other already showed the board. I exchanged only that picture in the two recorded openings and ran both notebooks on both versions. Both clicked green at 1.00 seconds when the board appeared early. Both waited when it appeared a frame later. The menu integration preserves this timing sensitivity. [Compare the two original pictures](first-cue.png) · [All eight input traces](first-cue.json) · [Reproduce the one-picture swap](first_cue.py)

### Reproduce

Use the source archives from the [preceding selection](https://github.com/lucronn/sdcp/releases/tag/paddle-key-feedback) and the [earlier memory experiment](https://github.com/lucronn/sdcp/releases/tag/visible-click-response). With the organizer practice kit and dependencies installed, run the following commands from this directory. Each package directory supplied to the fresh runner needs its original notebook and extracted source. The Ubuntu workflow includes the full setup.

```sh
python build.py SELECTED/practice-source.tar.gz EXPERIMENT/practice-source.tar.gz KIT COMBINED
python fresh.py NEW_GAMES KIT SELECTED EXPERIMENT COMBINED
python decision.py .
```

[Original registration](registration.md) · [Ubuntu qualification](https://github.com/lucronn/sdcp/actions/runs/51698606506) · [Ubuntu episode replays](https://github.com/lucronn/sdcp/actions/runs/51698781347) · [Asset checksums](archives.json)
