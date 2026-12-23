# A passage beside a near wall

On the selected player's May camera, a wall filled the middle of the screen at 10.2 seconds. To its left, open floor covered 13 of the 41 sampled columns. The navigator marked that direction closed. At 15 seconds the same situation occurred at a different estimated position. The selected notebook timed out on this maze.

The trial takes a short sideways look toward a single broad opening beside a centered wall. To take a second sideways step, the first must have been acknowledged and released, and the open floor must overlap the previous view and advance toward the middle. Two steps are the limit. Normal forward planning resumes only when the central walking area is visibly clear. Forward progress still requires a later camera observation.

## Registered games

Run the frozen notebook on the same two native Ubuntu ten-minute courses as the selected May timeout and July finish. Compare the original openings, first different controls, both complete decision histories, sideways looks and the floor visible after each. Count progress from subsequent photographed movement. Count a finish only from an approach to green and the original completion card. Record missing decisions, errors, organizer scores and any controls after the result. Keep each first attempt.

For selection, require a new finish in May, preserve the July finish, and check the three original winning courses and normal contest packaging and stock games. [Selected May game](../opening-bounds/may-opening-clocks.json) · [Selected July game](../repeated-corridor/selected-july-clock.json) · [Notebook identities](builds.json) · [Player change and tests](reader.patch)

## What the released camera showed

The released notebook reproduced all 2,999 May controls. Two of its 24 closed directions met the new condition. The visible opening covered 193 of the 600 original camera columns at 10.2 seconds and 209 columns at 15.0 seconds. The middle remained blocked in both pictures. [All 24 original decisions](original-closures.json) · [How the pixels are measured](closed_views.py)

The trial kept all 2,999 recorded moves on each of December, April and July. Its first different choice came at 10.2 seconds on May and 14.2 seconds on February. I registered a separate complete native February run before inspecting a live outcome to check the earlier 3:23.300 finish. [Five full decision replays](earlier.json) · [February registration](https://github.com/lucronn/sdcp/issues/144#issuecomment-7979524701)

## First live results

The selected player timed out on May. At 10.2 seconds the new player stepped left for three frames. The edge of the open floor moved 158 pixels across the original camera. The input had been released, the middle was clear, and the next forward step made the distant wall grow by at least five pixels in all five central columns. The game printed **4:18.900** on the completion card. Both games received all 2,999 decisions. [Clocks, inputs and photographed movement](outcomes.json) · [Synchronized video](may-passage.mp4)

July kept the **3:28.550** finish with all 11,996 original pictures and 2,999 controls matching. February finished **4:03.050**, compared with **3:23.300** for the release. The game prints its milliseconds as integers. The last February pictures read 4:02:950, 4:03:0 and 4:03:50. The referee now accepts that format. [Photographed clock rollover](february-clock.json) · [Original games and frozen notebook](https://github.com/lucronn/sdcp/releases/tag/maze-side-passage)

With the pinned practice environment installed, run `python restore.py CACHE May --reader PATH_TO_READER` from this directory. On macOS, compile the supplied reader using `swiftc ../read_card.swift -o /tmp/read-maze-card`. A cross-platform reader is also included. It uses tesserocr 2.13.0 and the checksum-checked English model from tesseract-ocr/tessdata_fast revision 87416418. Set `TESSDATA_PREFIX` to the directory containing eng.traineddata. [Release and candidate camera measurement](inspect_game.py) · [Independent finish verification](verify_score.py)

## Five previously tested courses

December finished in **4:23.300** and April in **1:52.150**. Both matched the release on every one of their 2,999 controls and 11,996 supplied pictures. The known-course finish count rose from four to five. The native verifier checks every route field exactly on Ubuntu. For a portable replay, only three floating-point fit diagnostics use relative tolerance of 1e-14. In December both notebooks produced the same fitted width on each host, 0.946627454957544 on Mac and 0.9466274549575445 on Ubuntu. [Five paired games](outcomes.json)

## Checks outside the maze

Both notebooks made the same 149 moves and received the same 149 decision pictures in each of the four standard games on Ubuntu. The candidate passed all 701 installed tests and wrote the expected submission in both supported directory layouts. On the earlier game recordings it reproduced every move across 2,991 Frogger turns and 2,093 Minesweeper turns. [Stock games and both saves](stock-qualification.json) · [Installed source and earlier recordings](source-checks.json) · [Original stock records](https://github.com/lucronn/sdcp/releases/download/maze-side-passage/stock-compatibility.tar.zst)

## First attempts on the unopened September course

Both players started with the same picture. Compared with each of the five earlier courses, September's opening wall was at least eight pixels away from its former position in 62 to 126 of the 600 columns. At 17.4 seconds the previous player turned left and the new one stepped sideways for three frames. Both reached green. The game printed **1:43.650** for the previous player and **1:41.850** for the revision, a **1.80-second gain**. Both delivered 2,999 decisions and stopped moving on the result screen. [Registration before play](https://github.com/lucronn/sdcp/issues/144#issuecomment-7979899170) · [Both first attempts](september.json) · [Opening playfields](september-openings.json)

## Selected notebook

The former notebook finished five of these six courses. The new one finished all six. Both September first attempts and the five candidate games were restored on fresh Ubuntu workers. Each reproduced all 2,999 decisions, the complete native route and the original finish clock. [Selected build](https://github.com/lucronn/sdcp/releases/tag/five-first-person-maze-finishes) · [Independent Linux replays](verification.json) · [Release qualification](selected.json)

The downloaded release rebuilt to the same notebook byte for byte and passed all 701 packaged tests. The working checkout passed those same 701 and two additional local flight-picture tests.
