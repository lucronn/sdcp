# Steering with a missing ship position

The two-minute flight comparison uses the same released participant and organizer on two courses. Each movement trial changes what the player does when its ship detector has no current position. [First comparison](registration.md) · [Waypoint comparison](waypoint-registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/145)

To rebuild the notebooks, unpack the published practice source and provide the organizer kit. The scripts check the released agent and notebook hashes before play. Use the same Python environment and organizer revision as the stock flight. [Published practice source](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures) · [Organizer revision and checks](../../../first-person-maze/opening-bounds/stock-clock/registration.md)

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
