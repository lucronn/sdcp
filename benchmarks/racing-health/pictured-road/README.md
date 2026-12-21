# Driving the same race after the instructions change

My contest player knew what to do with “green line.” “Marked stripe” was apparently a different line. I gave it a second way to recognize the race. It checks the written goal and keys, then looks for either the tan start screen and its blue prompt, or a thin stripe and a car on the road. [Watch the 30-second side-by-side](reading-the-road.mp4) · [Player change](agent.py.patch) · [Experiment record](https://github.com/lucronn/sdcp/issues/79)

| Anonymous practice condition | Original player, best visible score | Revised player, best visible score |
| --- | ---: | ---: |
| “Keep your car on the marked stripe,” 640 × 640 | [5](A-installed/peak.jpg) | [169](A-trial/peak.jpg) |
| “Your vehicle follows the lane,” 800 × 720 | [0, still on the start screen](B-installed/peak.jpg) | [171](B-trial/peak.jpg) |

The two players got the same JPEGs at the opening of each pair, then the game responded to their controls. Both revised runs were still going at 30 seconds. The original player finished ten short races in the first condition. In the second it skipped every decision. All 596 camera frames showed the same opening card with **Score 0**. The practice recorder left that run’s race score unavailable because it never started. The independent picture check records the visible zero separately. [Four scorecards and receipt values](results.json)

I checked what kept the original player at the menu. I swapped the controls sentence, the objective and the opening picture independently. Each notebook made eight first decisions. With “Press Space to start or restart” the original player pressed Space on both pictures and both objectives. With “Spacebar begins another run” it skipped all four. The revised player pressed Space on all eight. These are replays of the first decision. [Original replies](opening-installed.json) · [Revised replies](opening-trial.json) · [Replay code](opening.py)

## What the test covered

This was local organizer practice on my Mac. The SDK withheld the registry name, title and genre from every contestant packet. The rendered menu still says “OFF LINE.” The new route measures the shapes of the heading and prompt without reading the title. On the road it requires a stripe and a compact car in the current picture. The public game uses a fixed course. Both practice dates produced seed 3987577535. The comparison tests wording and viewport transfer within that one game. [Registry changes and dates](cases.json) · [Frozen criteria](registration.md) · [Official archive preparation](prepare.py)

The gateway recorded all 149 decisions and 596 game frames per run, with zero refused or dropped replies. Two original input programs were replaced in the first condition. A separate score reader cropped the visible field by its background color, read every decision picture and confirmed all four peaks. Across the four runs it agreed with the recorder on 589 of 596 decision pictures. On each of the other seven pictures one reader left the number unknown. No picture produced two different numbers. The organizer returned a normalized zero in each run. The numbers above are from the game screen. [Reader and packet checks](results.py) · [Scorecards](results.json)

I also gave the recognizer both driving briefs over 32 real pictures from card matching, a warehouse puzzle, 2048 and falling blocks. It declined racing controls in all 64 combinations. I took eight pictures per game at evenly spaced positions in its sequence of distinct decision pictures. [Sampled frames and source hashes](other-games.json) · [Original JPEGs](other-games.tar.gz) · [Recognition check](negative_controls.py)

## Notebook selection

I selected this notebook on my Mac. On the four regular public games it matched the previous player on all **596 decision pictures, 596 controls and four measured results**. All 448 contestant tests passed. I then ran the installed notebook on the wider anonymous race. It scored 171 again, with all 596 game frames and 149 decisions identical to the frozen trial. [Four-game comparison](public-games.json) · [Mac selection receipt](selection.json) · [Test result](mac-tests.txt) · [Installed replay check](selected-check.json) · [Original installed game](selected-check/game.tar.gz) · [Download notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-racing-road)

## Reproduce the comparison

Each archive contains the original gateway result, submitted row, decisions and JPEG history. The replay follows the second condition at normal speed. [First wording, original](A-installed/game.tar.gz) · [First wording, revised](A-trial/game.tar.gz) · [Second wording, original](B-installed/game.tar.gz) · [Second wording, revised](B-trial/game.tar.gz) · [Film source](film.py)

From this directory, `python3 results.py --check` re-reads the game scores using NumPy, Pillow and Polars. To reproduce the notebook, run `python3 rebuild.py previous.ipynb trial.ipynb` with the selected warehouse notebook as the input. The builder verifies both notebook hashes. The negative-picture and first-decision checks use the organizer SDK and an extracted contestant. [Previous notebook](https://github.com/lucronn/sdcp/releases/download/warehouse-walking-distance/sdcp-contest.ipynb) · [Source identities](identity.json) · [Rebuilder](rebuild.py)
