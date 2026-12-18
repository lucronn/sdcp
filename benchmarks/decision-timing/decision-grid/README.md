# Why a 155 ms reply missed a 200 ms turn

Blarglike asks the agent to move every four frames. At 20 frames per second that gives the game a decision point every 200 ms. In the earlier 48-second VPS run, the game had already advanced one frame when it handed over each of the six pictures that preceded a gap. That left less than **150 ms** to get the reply back in time. The six late replies cost eight turns. [Original Linux game](../../maze-start-and-stairs/games/linux-installed.json.gz) · [Reconstructed clocks](results.json)

![Six horizontal bars show the time taken to return each late reply. All crossed the 150-millisecond boundary. Three turns were missed after the longest, at 641 milliseconds.](late-replies.png)

After picture 584, the game had rendered frame 586 when it received the action. Its elapsed-time rule counted the reply at frame 597, so the next decision came at frame 600. The agent used 16 ms of the 641 ms exchange. In another exchange, after picture 664, the agent itself used 189 ms. The records support different investigations for those two delays. [Public action receipts](results.json) · [Timing investigation](https://github.com/lucronn/sdcp/issues/22)

## What the practice report now records

Every game receipt includes counts for missed points the renderer had already reached, additional points the organizer counted by elapsed time, and points the evidence cannot explain. The report keeps up to eight gap examples with the original rendered and counted frame numbers. When the elapsed-time rule puts the reply ahead of the renderer, its rounded clock can also establish a range of possible handout frames. The report gives the corresponding strict time limits for reaching the next decision. The first and last delivered observations bound this count. [Installed report code](practice_grid.py) · [Both practice recorder versions](stage_runner.py)

I ran the organizer's actual frame-counting and action-scheduling functions on Mac and Linux. The check covered **18,428 gaps**. Of the **10,020** cases where the elapsed-time rule put the reply ahead, **4,935** had more than one possible handout frame after millisecond rounding. The report keeps that uncertainty. [Boundary checks](contract.py) · [Test output](contract.json)

## Stock requests and tool-catalog reuse

Each host played the March 11 maze twice for 48 game seconds from the same installed notebook. Mac ran stock first. Linux ran reuse first, and the desktop was also running the Freedoom movement demo during both Linux games. The reuse option avoids serializing unchanged descriptions of the available controls. The game still gets the current picture and the complete request. [Comparison fixed before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7843080221) · [Request builder and byte comparison](../race-request-preparation)

| Host and request mode | Delivered turns | Peak HUD score | Median reply |
| --- | ---: | ---: | ---: |
| Mac, stock | 239 / 239 | 72 | 9.76 ms |
| Mac, reuse | 239 / 239 | 72 | 9.51 ms |
| Linux VM, stock | 235 / 239 | 66 | 26.68 ms |
| Linux VM, reuse | 239 / 239 | 72 | 26.80 ms |

On Mac all 239 pictures and moves matched. On Linux the first 135 matched. Both versions chose to wait on frame 540. The stock reply took 742 ms, of which 13 ms was inside the agent. The reuse reply took 44 ms, of which 20 ms was inside the agent. The stock run then missed three turns, and missed a fourth later. One game per setting leaves the cause of the slow exchange open. The default remains stock. [Four original game journals](games) · [Verified timings, scores and matched moves](results.json)

## Linux qualification

With the stock settings, Off Line and Blarglike each delivered all 149 turns. CaveBots delivered 146 and Asteroid Capitalist delivered 145. One Asteroid reply took 751 ms, with 12 ms inside the agent, and cost four turns. The organizer's elapsed-time rule accounted for all seven misses across the four games. [Four-game receipts](games/linux-four.json.gz)

The separate one-minute CaveBots game delivered all 299 turns. In total the VPS delivered **888 of 895**, below the 895 required by issue #22. There were zero refused or dropped actions and zero reported agent errors. The records show when each turn was lost. The part of the round trip behind the longest pauses is still open. [One-minute game](games/linux-cave-minute.json.gz) · [Qualification and missing frame numbers](qualification.json)

## Reproduce the checks

From this directory, the first three commands use only the Python standard library. Supply the competition dataset and its practice Python to run the boundary check directly against the organizer's installed implementation.

```sh
python3 -m unittest discover -p test_grid_receipts.py
python3 verify.py
python3 qualify.py
python contract.py --official "$COMPETITION_DATA"
```

The measured Mac and Linux runner sources differ. To rebuild an entry point from its measured predecessor, run `python stage_runner.py ORIGINAL_RUNNER NEW_RUNNER` and place `practice_grid.py` beside the new file. The collector reads the completed notebook, original opening pictures, practice receipt, Parquet row and turn clocks. [Source and runner digests](installation.json) · [Paired game collector](pack.py) · [Four-game and CaveBots collector](pack_gate.py)
