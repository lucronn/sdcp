# Checking the full public contest run

The stock organizer gives each of its four public games ten minutes. The Linux rehearsal now accepts `--public-roster` to run that schedule with one selected notebook. Both ordinary save layouts run first. The original rehearsal command plays its 30-second race. [Organizer registry](games.json) · [Full-run protocol and progress](https://github.com/lucronn/sdcp/issues/49)

## What finished on the VPS

The second full rehearsal ran on a separate four-core worker on the same VPS. It reached 7:38 in the maze and 7:28 in flight. Cavebots stopped after 11.65 game seconds on its second attempt. Racing remains the only game to reach ten minutes on either VPS configuration. [Both runs side by side](render-time/#what-happened-over-four-full-length-games)

One notebook served all four games during the first 51-minute Linux rehearsal. Both save layouts wrote the required file. The stock gateway marked all four games `ok`. **Only the race played all ten minutes.** Each of the other games hit its wall-clock limit before five game minutes. All four raw scores were missing, and the stock organizer wrote zeroes in the score file. [Both saves and original outputs](linux/) · [Parquet score file](linux/gateway/submission.parquet) · [Full check](stock.json)

| Game | Game clock | Available turns | Replies counted by the game | Turns lost to the cutoff |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 10:00.0 | 2,999 | 2,998 | 0 |
| Blarglike | 4:35.5 | 1,377 | 1,376 | 1,622 |
| Cavebots | 4:41.5 | 1,407 | 1,406 | 1,592 |
| Asteroid Capitalist | 4:57.3 | 1,486 | 1,485 | 1,513 |
| **Total** | **24:14.3** | **7,269** | **7,265** | **4,727** |

The schedule had 11,996 turns. The gateway logged 7,268 steps after calling the player. The games counted 7,265 replies at their input grid points. Each capped game ended with one more gateway step than applied reply. The race had one available turn without a reply. The games reported zero refused or dropped inputs, and the single participant server logged zero callback exceptions. The installed verifier returned exit code 1 for the short episodes. [Gateway log](linux/gateway/process.log) · [Per-game clocks and counters](linux/gateway/gga_run_details.json) · [Participant log](linux/participant/process.log) · [Installed verifier](installed.json)

The same notebook had passed the earlier 30-second maze on both machines. Those 30 seconds took **110.1 seconds on Linux** and **30.0 seconds on Mac**. Each practice run had 340 wall seconds available. [Earlier run clocks](earlier.json)

The updated output checker passed the project suites on both installations, with 359 tests on Mac and 299 on the VPS. It reproduced the incomplete result from the original Linux files. The follow-up timed the game renderer and player separately on the same short Linux maze. [Installation and test records](install/) · [Four measured mazes](render-time/) · [Open performance issue](https://github.com/lucronn/sdcp/issues/49)

## What the Mac player saw

On the Mac practice runner, the same notebook played all **four ten-minute games** and answered **11,996 of 11,996 turns**. It reached 3,537 points in Off Line and 9,102 in Blarglike. In Cavebots the resource counter confirmed ten paid builds, and the longest observed battle lasted 599 seconds. Across its Asteroid Capitalist lives it earned $10,540 in game currency and finished with $540 on screen. The Mac ran its own games and produced these pictures. [Mac turns, game files and original pictures](mac-public.tar.xz) · [Per-game results](mac.json)

![Four Mac practice screens showing the race, maze, cave and flight games](four-screens.jpg)

## One error the gateway accepted

I gave a separate copy of the selected player one error on its first maze decision. Both notebooks saw the same opening picture. The selected notebook pressed Space. The SDK caught the exception in the test copy and sent a legal skip. Both games returned **29 replies with zero refused or dropped controls**. The player log recorded one callback error in the test copy. It reached its first point a turn later, at 3.8 seconds. [Two original game reports and pictures](callback/) · [Reproduce the two readings](callback_check.py)

![Both maze players at 3.6 seconds, with the printed scores of one and zero](callback/two-replies.png)

The Mac practice runner also flagged the test player’s callback error and exited after writing its original files. An earlier calibration notebook waited at the title screen for all 29 turns and the practice runner rejected that run for lack of a visible maze score. The paired test above used the selected player and a copy that resumed its ordinary play after the one error. The player logs retain the SDK lines with local directory names shortened. [Test notebook builder](fixture.py) · [Audited turns and pictured scores](callback/verified.json)

I then ran the same test copy through the stock Linux 30-second race. The game counted all 149 replies and reported zero action errors, refusals or drops. The participant log recorded the one deliberate exception. [Separate Linux run](linux-callback/) · [Verified result](fallback-race.json)

Run `python ../submission_output.py submission.parquet --registry games.json --participant-log participant/process.log` on the gateway output. The report checks each game against the independent registry and counts the error headers the stock player server prints. Incomplete reports print their evidence and return a nonzero exit status. Use `python callback_check.py` with Pillow and Polars for the two short games.

## Reproduce the checks

From this directory, use a Python environment with Pillow, NumPy and Polars. These commands read the retained game files.

```sh
python stock_check.py             # Check the Linux competition and dataset saves and the four games
python stock_check.py --earlier   # Check the earlier 30-second runs against the ten-minute registry
python stock_check.py --installed # Check both installations and compare the native CLI report
python companion.py               # Read the separate Mac run and its score pictures
python fallback_race.py           # Count the test player's exception in the stock 30-second race
```

To run the stock organizer again on a Linux guest with its published game data, SDK environment and Playwright browsers, supply a fresh output directory. The original command without `--public-roster` runs the short race.

```sh
python ../rehearse.py --public-roster NOTEBOOK PUBLIC_DATA VENV PLAYWRIGHT_BROWSERS NEW_OUTPUT
```

Use `--game` and `--minutes` to choose one public game and duration. For example, `--game cavebots --minutes 0.5` runs both saves followed by a 30-second Cavebots episode with the stock organizer. Adding `--gateway-disk-temp` gives the gateway a fresh private temporary directory on its output disk. The player keeps its own temporary filesystem. [Matched Cavebots trials](render-time/cave-worker/)
