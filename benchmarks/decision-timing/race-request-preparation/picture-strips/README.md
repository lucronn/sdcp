# Packing game pictures directly into the move request

Every turn, the local contest gateway sends the agent a JPEG, a strip of recent pictures and sometimes pictures from further back. The previous builder already reused the list of available controls. It still built the picture strips and observation as separate protobuf messages, then copied them into the request. The new builder writes each ordinary JPEG and timestamp into its final field. Other values keep the organizer’s serializer. [Previous builder](../builder.py) · [Direct picture writes](practice_tool_catalog.py)

![The maze as it appeared in the sampled request. On 12 original Linux messages, both builders produced identical bytes. The median CPU used for the three maze samples fell from 9.17 to 0.60 milliseconds.](picture-preparation.png)

The chart uses three original messages per game, each rebuilt nine times with a warm catalog. The sampled maze messages were 2.33–2.56 MB. Both builders reproduced all 12 game messages on both hosts. [Original outgoing bytes](linux-new.wires.tar.gz) · [Linux clocks](linux-live-samples.json) · [Mac clocks](mac-live-samples.json)

## Rebuilding the same saved requests

I rebuilt 16 original Mac requests and 16 VPS requests on each machine. Both builders matched the organizer's bytes for every message in nine alternating passes. The comparison below uses 270 warm calls per builder on each host. It excludes the first call with each catalog. The checks also cover empty strips, tuple and list types, edits to the controls, unfamiliar fields, and 48 concurrent requests. [Original Mac messages](../mac-messages.tar.gz) · [Original Linux messages](../linux-messages.tar.gz) · [Mac clocks](mac-replay.json) · [Linux clocks](linux-replay.json)

| Preparation CPU | Previous median | Direct median | Previous 95th percentile | Direct 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Mac | 0.189 ms | 0.105 ms | 0.241 ms | 0.129 ms |
| Linux VM | 0.370 ms | 0.220 ms | 0.489 ms | 0.291 ms |

## Playing with the selected notebook

The VPS played the March 11 race, maze, CaveBots and Asteroid Capitalist for 30 game seconds each with the previous and revised builders. It played a separate one-minute CaveBots control with the candidate. On Mac the two Asteroid Capitalist runs used the opposite order. All 149 pictures and moves matched on Mac. Median preparation CPU went from 0.58 to 0.27 ms there. [Trial order and qualification rule](https://github.com/lucronn/sdcp/issues/22#issuecomment-7843875027) · [Mac previous](mac-old.json.gz) · [Mac direct](mac-new.json.gz)

| VPS game | Previous turns | Direct turns | Previous median preparation CPU | Direct median preparation CPU |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 149 | 149 | 0.61 ms | 0.44 ms |
| Blarglike | 148 | 149 | 4.42 ms | 0.77 ms |
| CaveBots | 149 | 149 | 1.97 ms | 0.62 ms |
| Asteroid Capitalist | 149 | 149 | 1.04 ms | 0.60 ms |

At maze frame 8 both agents saw the same picture and chose to wait. The previous builder spent **118.3 ms** preparing the 2.56 MB request. The direct builder spent **5.8 ms**. Both then waited **52.4 ms** for the RPC reply. The old game missed frame 12. The revised game delivered it. The median complete maze exchange went from 27.2 to 22.2 ms. These are two individual game runs. [Previous Linux game clocks](linux-old.json.gz) · [Direct Linux game clocks](linux-new.json.gz)

The four Linux game results tied across the two runs. Off Line showed 169 racing points, the maze reached 32 points, CaveBots showed 29.0 continuous seconds of battle, and Asteroid Capitalist earned $550. The Mac runs earned $540 each. [Original Linux practice summaries](linux-practice.tar.gz) · [Original Mac practice summaries](mac-practice.tar.gz)

The separate one-minute VPS CaveBots run delivered all 299 turns. Combined with the 596 from the four-game circuit, that meets the 895-turn qualification. No actions were refused or dropped and no agent error was reported. [One-minute control](linux-minute.json.gz) · [Reconciled clocks and outcomes](results.json)

## Installed practice command

The Mac and VPS now use direct picture writes when the practice command includes `--reuse-tool-catalog`. The normal command without that option uses the organizer’s builder. The installed versions passed 342 Mac tests and 282 Linux tests. [Mac installation and turns](mac-installation.json) · [Linux installation and turns](linux-installation.json)

I ran a fresh nine-second maze through the installed command on each host. Mac received all 44 decisions. The VPS received 43. After frame 64 the VPS took 154 ms to return the up arrow, including 148 ms inside the agent and 145 ms of agent-thread CPU. The preceding four-game run had the same picture and up arrow and spent 21 ms inside the agent. The next frame, 68, was missing only in the installed run. [The 16 original pictures through frame 64](linux-maze-opening.tar.gz) · [Matched picture and timings](results.json)

## Running the checks

From this directory, `python3 check.py` checks the packed results using the Python standard library. With the organizer kit and its practice environment installed, the commands below rebuild the original wire messages, measure both builders and play a fresh timed game. The project and output locations must be separate, and the game output directory must be new.

```sh
python replay.py "$COMPETITION_DATA" ../builder.py ../mac-messages.tar.gz ../linux-messages.tar.gz replay-results.json
python sample_replay.py "$COMPETITION_DATA" ../builder.py linux-new.wires.tar.gz sample-cpu.json
LP_NUM_THREADS=1 python observe.py "$CONTEST_PROJECT" "$COMPETITION_DATA" practice_tool_catalog.py "$NEW_OUTPUT" asteroid_capitalist .5
```

The live timing probe records elapsed time and gateway-thread CPU during preparation and the interval spent waiting for the local notebook RPC. The separate participant timer runs inside the decision callback. Each Linux game preserves its first, last and slowest-preparation request hashes. The collector rebuilds their original bytes after play. [Probe and collector](observe.py) · [Receipt checks](check.py)
