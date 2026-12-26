# Recognizing a maze after the wall appears

On the second visit to floor 4, the selected player went right. The trial went up, picked up two nutrients and lasted ten seconds longer. It reached 32 points at **90.8 seconds**, compared with **179.8 seconds** for the selected player. Both peaked at 32 over the full four-minute Ubuntu game. Both stopped on floor 4. The existing notebook stays selected. [Watch the original pictures and turns](https://lucronn.github.io/sdcp/#replay-3131cb56c277ba1f) · [Paired scorecard](ubuntu-diagnostic.json)

A yellow animation covered one brick square in the first room picture at 22.0 seconds. The brick was visible at 22.6. On all four later entrances the selected player's camera saw it immediately. That single square changed the room's identifier, so the selected player missed what it had learned from its first depletion. [Four original camera crops](uncovered.png) · [Selected Mac replay](mac-selected-trace.json)

The trial keeps a second opening only after clean, consecutive pictures show the newly exposed wall. It checks the other walls, stairs and stationary supplies, requires a paid move between two agreeing readings and checks the terrain again when the charge reaches zero. On a later exact match it can use the existing charge policy. It keeps the current game's board, player and supply readings intact. In the recorded Mac game, the first 394 controls matched before the proposed turn changed. On Ubuntu the trial took that turn in the actual game. Both inputs were acknowledged on the next picture, and both different landings appeared at 79.4 seconds. [Notebook change](opening.patch) · [Failure and ambiguity tests](test_uncovered_opening.py) · [Recorded Mac comparison](mac-shadow-trace.json)

| November 20 Ubuntu game | Selected | Wall memory trial |
| --- | ---: | ---: |
| Charge at the start of the changed floor-four visit | 30 | 30 |
| Nutrients collected on that visit | 0 | 2 |
| Seconds on floor 4 during that visit | 10.4 | 20.4 |
| First time at 32 points | 179.8 s | 90.8 s |
| Peak across 240 seconds | 32 | 32 |
| Highest floor | 4 | 4 |

The original selected game comes from the previously published November 20 run. The worker rebuilt the selected notebook and reproduced that original audit before playing the frozen trial. Each camera reproduced all 1,199 decisions and 1,198 subsequent input receipts. The test required a higher four-minute peak and floor 5 before opening the three qualification boards. Both requirements were missed. [Registration](registration.md) · [Decision](results.json) · [Native run](https://github.com/lucronn/sdcp/actions/runs/51955677734) · [Issue 268](https://github.com/lucronn/sdcp/issues/268)

## Reproduce the result

Use Python 3.12, GitHub CLI, Zstandard and the pinned organizer dependencies. The restore command downloads the original selected camera and the trial difference, verifies the reconstructed file, replays both notebooks and checks the published scorecard. The film command uses those same camera files and needs FFmpeg.

```sh
python3 -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python3 benchmarks/maze-reserves/uncovered-wall/restore.py diagnostic /tmp/wall-downloads /tmp/wall-pair
python3 benchmarks/maze-reserves/uncovered-wall/film.py /tmp/wall-pair /tmp/remember-the-wall.mp4
```

[Release files](https://github.com/lucronn/sdcp/releases/tag/maze-uncovered-wall-trial) · [Download index with byte counts and hashes](ubuntu-diagnostic-index.json)
