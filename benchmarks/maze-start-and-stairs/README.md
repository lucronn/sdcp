# Taking the stairs before the clock runs out

On March 11, my maze agent reached floor 17 with 0.4 seconds to spare. Its previous notebook reached floor 16. The change skips one wait between the last two arrow keys when the stairs are visible. The game must acknowledge the first arrow, and the agent checks the next pictures for the intermediate square, charge spent and the new floor. [Participant change](candidate.patch) · [Release criteria fixed before these games](https://github.com/lucronn/sdcp/issues/27)

| Two minutes per notebook | Previous peak | New peak | Matched staircases | Time to reach the next floor |
| --- | ---: | ---: | ---: | --- |
| March 11 | 384 | 408 | 3 | 0.8 → 0.6 seconds on each |
| September 6, held out | 450 | 450 | 5 | 0.8 → 0.6 seconds on each |

Each of the eight comparisons starts from the same original JPEG. The agent spends the same charge on both routes. On September 6 the faster arrivals brought points forward. The average of the best score shown so far moved from 155.27 to 158.20. All four games delivered all 599 scheduled turns. Scores come from the game display. The local organizer gateway wrote 0.0 for each run. [All moves, game receipts and score pictures](games) · [Verified arrivals and scores](outcome.json)

![Two original game views at 4.6 seconds on September 6. The previous agent is still on floor one and the updated agent has reached floor two.](september.png)

## Notebook selection

The previous staircase trial missed nine turns in its Linux circuit. This version combines the same staircase logic with the faster start-screen reader. Its first four-game circuit delivered all 296 turns on both Mac and the Linux VM, with zero action errors. The participant passed 335 project tests on Mac and 275 on Linux. I selected the exact tested notebook on both machines. The older flight stall still has no confirmed cause. [Mac circuit](mac-circuit.json.gz) · [Linux circuit](linux-circuit.json.gz) · [Installed registry receipts](registries.json) · [Earlier missing turns](../maze-stair-arrivals/circuits.json)

Each installed notebook then played a fresh 48-second March game. Mac delivered all 239 turns, reached floors 5 and 6 with the new move, and scored 72. The VPS delivered 231 turns, reached floor 5 with the same two arrows, and scored 55. The check matches four consecutive boards, HUDs, controls and the two input receipts, allowing the game clocks to differ. The largest Linux gap followed a 641 ms round trip with 16 ms inside the participant. A separate missing turn followed 189 ms inside the participant. A live Freedoom demonstration shared the VM during this follow-up. These measurements do not isolate the cause of the missing turns. [Installed games and gaps](installed.json) · [VPS timing investigation](https://github.com/lucronn/sdcp/issues/22)

## Reproducing the comparison

With Python and Pillow, run the following from the repository root. The verifier reads the original game pictures for each claimed transition and peak, checks the recorded input receipts and validates both four-game circuits. It also compares every move from the new participant’s replay against the earlier March, June and August journals. All 1,797 moves match, including seven staircase inputs. [Replay observations](replay.json.gz) · [Three earlier trajectories](../maze-stair-arrivals) · [Exact source and notebook hashes](identity.json)

```sh
python benchmarks/maze-start-and-stairs/verify.py
```

With the frozen parent in a tournament project and the earlier staircase trial notebook, the following rebuilds the new notebook in a separate directory. Both orders of merging the two source edits must yield identical bytes. The participant patch also works with the earlier one-parent [notebook builder](../maze-stair-arrivals/reproduce/build_trial.py).

```sh
study=benchmarks/maze-start-and-stairs
python "$study/build.py" "$TOURNAMENT_PROJECT" "$EARLIER_STAIRS_NOTEBOOK" "$study/foundation.json" "$NEW_OUTPUT"
```
