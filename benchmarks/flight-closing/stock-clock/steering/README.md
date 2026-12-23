# Steering with a missing ship position

The two-minute flight comparison uses the same released participant and organizer on two courses. Each movement trial changes what the player does when its ship detector has no current position. [First comparison](registration.md) · [Waypoint comparison](waypoint-registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/145)

To rebuild the notebooks, unpack the published practice source and provide the organizer kit. The scripts check the released agent and notebook hashes before play. Use the same Python environment and organizer revision as the stock flight. [Published practice source](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures) · [Organizer revision and run environment](environment.json)

```sh
mkdir flight-study
python trial.py flight-study --prepare /path/to/practice-source /path/to/organizer-kit
python waypoint.py flight-study --prepare
python trial.py flight-study
python waypoint.py flight-study
python analyze.py flight-study /path/to/practice-source > first-results.json
python analyze.py flight-study /path/to/practice-source --candidate waypoint > waypoint-results.json
```

## The waypoint after the ship disappears

When the released player lost sight of its ship at 60.6 seconds, it advanced to the next waypoint. The first trial stayed on the previous waypoint. On identical pictures, all 49 later steering differences with a visible ship coincided with different waypoint indices. I froze a second trial that keeps the original waypoints and releases only the movement keys. It reproduced every visible-ship movement across 2,999 stock decisions and 299 Ubuntu decisions. It withheld steering on 253 and 15 pictures respectively. [First movement change](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/fixed-stock.json) · [Second live comparison and acceptance rule](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/waypoint-registration.md)

## How the fresh game ended

The released player earned $2,300 in a single game and ended with three ships. Both waiting policies restarted once, earned $1,540 in their best game and $2,120 in total, and ended with six ships after the restart. Across the two courses, the waiting policies produced identical pictures at all 1,198 decisions. All 599 stock controls matched. On the fresh course their only different control came at 26.2 seconds.

## The six first attempts


| Player | Stock cash | Stock ships | Fresh cash | Fresh ships |
| --- | ---: | ---: | ---: | ---: |
| Released player | $2,190 | 5 | $2,300 | 3 |
| Wait and hold the waypoint | $2,330 | 4 | $2,120 | 6 |
| Wait and update the waypoint | $2,330 | 4 | $2,120 | 6 |

[First trial and matched controls](trial-results.json) · [Waypoint trial and matched controls](waypoint-results.json) · [Download the original recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials)

Extract `flight-steering-cameras.tar.zst` into an empty directory. Run the two `analyze.py` commands above with that directory as the first argument and the unpacked practice source as the second. The verifier rereads the photographed HUD for each decision and the final pair, then compares the original controls, clocks and organizer files.

## Two ways to steer after the ship disappears

The released player earned **$4,490** over the stock and fresh two-minute courses. Waiting for a visible ship earned **$4,450** with the waypoint held and **$4,450** with the route still updating. The six original recordings contain 3,594 decisions. Both movement trials passed 697 source tests. Both trials missed the registered acceptance rule. The released notebook stays selected. [Cash, remaining ships and the first different controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/README.md) · [Six original game recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](flight-steering.mp4#t=0.1)

The Ubuntu verifier downloaded the published camera archive and source. It independently reproduced both complete scorecards and all six ending balances and ship counts. [Hosted replay](https://github.com/lucronn/sdcp/actions/runs/51214648680)
