# Taking the stairs one turn earlier

![The two agents see the same maze picture. The previous agent waits. The stair trial presses Up and is on floor 5 at 0.6 seconds. The earlier agent reaches it at 0.8 seconds.](stairs.png)

At 39.2 seconds in the March maze, both notebooks had received the same 196 pictures. The previous agent waited. The trial pressed Up. At 39.6 seconds the trial was on floor 5 with 39 charge. The previous agent arrived at 39.8 seconds with the same 39 charge. [March game](march-trial.json.gz) · [Previous March game](../maze-pickup-text/standing-text/march.json.gz)

| Two minutes per notebook | Previous peak | Stair trial peak | Verified faster entrances |
| --- | ---: | ---: | ---: |
| March 11 | 384 | 408 | 3 of 3 |
| June 21 | 312 | 312 | 3 of 3 |

All six comparisons start from byte-identical JPEGs. The old route reached the next floor in 0.8 seconds. The trial took 0.6 and arrived with the same food and charge. In March the trial first reached floor 17 at 119.6 seconds. In June both versions reached floor 13. Each game received all 599 scheduled turns. The average of the best score visible so far rose from 135.05 to 136.35 in March and from 107.41 to 107.81 in June. The organizer's local score file reported zero for these games. The scores above came from the game display. [All entrances, scores and hashes](results.json) · [June game](june-trial.json.gz) · [Previous June game](../maze-pickup-text/standing-text/june.json.gz)

The first arrow sends the player toward an empty square next to the stairs. The trial checks that entering the stairs in two steps gives the best remaining charge and that a nearby flower or battery does not give it a better reason to turn. The game must acknowledge the first arrow while the same board is still visible. Only then will the trial send the stair arrow. It waits for the player on the intermediate tile and then checks the floor number, food, charge and new room. [Participant change](candidate.patch) · [Conditions recorded before play](https://github.com/lucronn/sdcp/issues/25)

## Reproduce the measurements

Run `python3 benchmarks/maze-stair-arrivals/test_arrival.py` and `python3 benchmarks/maze-stair-arrivals/check.py` with Pillow installed. The checker reads the original JPEGs, checks both input acknowledgments and both charge debits, and independently prices the route through all pictured batteries. It compares entrance times only when it finds the same starting board, counters and arrows in the control. The running-best average includes every scheduled turn. A missing score reading carries the preceding best forward. [Original matched approaches](historical.json) · [Installed parent and staged trial hashes](identity.json)

To rebuild the participant locally, run `python reproduce/build_trial.py PROJECT NEW_DIRECTORY .` from this benchmark directory. The builder checks the parent notebook, applies the patch in the new directory, builds the notebook through the normal project entry point and verifies the resulting hash. Run `python reproduce/test_stairs.py NEW_DIRECTORY ../maze-pickup-text/standing-text OUTPUT.json` to exercise the staged participant on the original pictures' board records and broken receipt cases. The two-minute game command is `python reproduce/play.py PROJECT OFFICIAL NOTEBOOK NEW_OUTPUT YYYY-MM-DD` with the organizer's practice environment. [Project suite receipts](suites.json)
