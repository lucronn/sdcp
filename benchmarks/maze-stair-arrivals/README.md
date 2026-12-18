# Taking the stairs one turn earlier

![The two agents see the same maze picture. The previous agent waits. The stair trial presses Up and is on floor 5 at 0.6 seconds. The earlier agent reaches it at 0.8 seconds.](stairs.png)

At 39.2 seconds in the March maze, both notebooks had received the same 196 pictures. The previous agent waited. The trial pressed Up. At 39.6 seconds the trial was on floor 5 with 39 charge. The previous agent arrived at 39.8 seconds with the same 39 charge. [March game](march-trial.json.gz) · [Previous March game](../maze-pickup-text/standing-text/march.json.gz)

| Two minutes per notebook | Previous peak | Stair trial peak | Verified faster entrances |
| --- | ---: | ---: | ---: |
| March 11 | 384 | 408 | 3 of 3 |
| June 21 | 312 | 312 | 3 of 3 |
| August 23, held out | 391 | 391 | 1 of 1 |

All six March and June comparisons start from byte-identical JPEGs. The old route reached the next floor in 0.8 seconds. The trial took 0.6 and arrived with the same food and charge. In March the trial first reached floor 17 at 119.6 seconds. In June both versions reached floor 13. Each game received all 599 scheduled turns. The average of the best score visible so far rose from 135.05 to 136.35 in March and from 107.41 to 107.81 in June. The organizer's local score file reported zero for these games. The scores above came from the game display. [All entrances, scores and hashes](results.json) · [June game](june-trial.json.gz) · [Previous June game](../maze-pickup-text/standing-text/june.json.gz)

On the August layout, both notebooks received 599 turns. For the first 584 decisions they made the same moves. Both saw the same starting picture on floor 15. The trial reached floor 16 at 117.4 seconds. The previous agent arrived at 117.6 seconds with the same 23 food and 39 charge. Both games peaked at 391. Their average running-best scores were 116.47 and 116.39, respectively. [Held-out result](holdout.json) · [Previous game](august-selected.json.gz) · [Stair trial](august-trial.json.gz)

The first arrow sends the player toward an empty square next to the stairs. The trial checks that entering the stairs in two steps gives the best remaining charge and that a nearby flower or battery does not give it a better reason to turn. The game must acknowledge the first arrow while the same board is still visible. Only then will the trial send the stair arrow. It waits for the player on the intermediate tile and then checks the floor number, food, charge and new room. [Participant change](candidate.patch) · [Conditions recorded before play](https://github.com/lucronn/sdcp/issues/25)

## Running the trial on the VPS

I kept the previous notebook selected on both machines. The Mac received all 296 scheduled turns across the four games. The Linux VM received 287. It missed one maze turn after the opening Space key and eight Asteroid Capitalist turns after frame 12. The original suite passed 335 tests on Mac and 275 on Linux with the trial source. [Four-game receipts](circuits.json) · [Project suites](suites.json) · [Selected notebook hashes](selection.json)

The two notebooks had seen exactly the same opening maze JPEG in their separate Linux checks. The old one took 171 ms to return Space and the trial took 204 ms. Both missed frame 8. I timed a fresh 30-second maze on each notebook. On that same opening picture they took 128 ms and 94 ms, and both received frame 8. Later in the old notebook's run, seven turns passed during a 1,428 ms exchange. The gateway thread used 1,386 ms of CPU after preparing the request and before entering prediction. The trial received all 149 turns in its fresh maze. [Two-process clocks and input receipts](clocks.json)

In the four-game check the Asteroid Capitalist exchange took 1,704 ms, including 20 ms inside the agent. In a fresh 30-second game the first three pictures and moves matched exactly. The same exchange took 12 ms and all 149 turns arrived. Two older Linux runs also received those pictures and took 6.6 and 7.9 ms on the third one. The original 1,704 ms exchange has no inside-the-gateway trace, so its cause is still open. [Original flight picture](timings/9ea7043699acfb24d5b96d78ed136383bd03da0dab7cc8564adb95649e73d912.jpg) · [Clock comparison](clocks.json) · [VPS timing investigation](https://github.com/lucronn/sdcp/issues/22)

## Reproduce the measurements

With Pillow installed, run `python3 benchmarks/maze-stair-arrivals/test_arrival.py` and `python3 benchmarks/maze-stair-arrivals/check.py --holdout` from the repository root. The checker reads the original JPEGs, checks both input acknowledgments and both charge debits, and independently prices the route through all pictured batteries. It compares entrance times only when it finds the same starting board, counters and arrows in the control. The running-best average includes every scheduled turn. A missing score reading carries the preceding best forward. [Original matched approaches](historical.json) · [Installed parent and staged trial hashes](identity.json)

Run `python3 benchmarks/maze-stair-arrivals/check_circuits.py` to verify the four-game counts and notebook selection. Run `python3 benchmarks/maze-stair-arrivals/check_clocks.py` to join the gateway and notebook clocks and compare the Linux input histories.

To rebuild the participant locally, run `python reproduce/build_trial.py PROJECT NEW_DIRECTORY .` from this benchmark directory. The builder checks the parent notebook, applies the patch in the new directory, builds the notebook through the normal project entry point and verifies the resulting hash. Run `python reproduce/test_stairs.py NEW_DIRECTORY ../maze-pickup-text/standing-text OUTPUT.json` to exercise the staged participant on the original pictures' board records and broken receipt cases. The two-minute game command is `python reproduce/play.py PROJECT OFFICIAL NOTEBOOK NEW_OUTPUT YYYY-MM-DD` with the organizer's practice environment. [Project suite receipts](suites.json)
