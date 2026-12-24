# Faster decisions from the same camera

On the fourth Frogger course, a full turn took **3.94 ms of CPU before and 2.38 ms after** on average. Both players made the same 449 moves. This came from two changes. The player learned the frog and lane colors once, then counted matching pixels directly. When planning a route across traffic, it checked reachable moves together using the lane edges and speeds already measured from the pictures. The old player checked those gaps repeatedly as it explored each route. [What the player sees in a real game](../../../../../../media/practice-demos/learned-color-ranges/pictures-to-lanes.mp4) · [Vision change](../columns.patch) · [Road planner change](road.patch)

![CPU per complete decision before and after, for each recorded course on each host](decision-cpu.png)

| Complete decision CPU saved | January | February | March | September, separate camera |
| --- | ---: | ---: | ---: | ---: |
| Mac, Apple M4 | 32.01% | 34.20% | 34.43% | 39.68% |
| Ubuntu, x86-64 | 18.74% | 29.49% | 21.48% | — |

For each comparison the old and new player processed the same original JPEGs in fresh processes. Run order alternated across four pairs. Timing starts inside the participant before choosing the move and stops when it returns. The audit reproduced **1,347 actions, 2,694 board readings and 495,095 individual road margins** on both hosts across the first three courses. The 95th-percentile decision time fell on all six course/host combinations. The fourth camera was registered and timed separately on Mac. [Mac timings](mac-timing.json) · [Original Ubuntu artifact](ubuntu.zip) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51624924634) · [Road margin audit](mac-margins.json) · [Fourth camera timings](september-timing.json)

The two earlier color-only versions missed the 15% target on one or more courses. Their results remain published. [Both earlier implementations and measurements](../) · [Combined test conditions](registration.md) · [Fourth-camera registration](september-registration.md) · [Practice selection criteria](selection-registration.md)

## One fresh live game

The independent runs saw all **1,796 identical pictures** and made all **449 identical moves**. Both got one frog home at **45.2 seconds**. Median time from the organizer starting the request to receiving the reply went from **8.02 to 7.02 ms**. The 95th percentile moved from **11.92 to 11.39 ms**. The first reply took 33.83 ms before and 34.44 ms after. Neither player missed a turn. These are wall times from one pair of live games. The chart above measures participant CPU in alternating replays. [Original live result](live.json) · [Live gateway timings](live-relay.json) · [Original candidate camera](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/september-road.camera.tar.zst) · [Original control camera](https://github.com/lucronn/sdcp/releases/download/learned-rgb-columns/september-release.camera.tar.zst)

The development workspace now uses the same vision and route code. Its existing suite with the new tests passed **826 tests** and its normal player reproduced all **1,347 recorded moves**. [Workspace replay](workspace-replay.json)

## Selected for contest practice

The original and revised downloads each played the four standard 30-second games through the organizer. On Mac and again on Ubuntu, **all 596 controls, all 596 pictures and all four practice outcomes matched**. The Ubuntu candidate verified the 102 organizer files, rebuilt the public notebook and executed all 26 cells in each of the two save layouts. Each compiled six native helpers and wrote the expected placeholder Parquet. I selected this notebook for practice after the live and stock checks passed. [Mac results](stock.json) · [Ubuntu results and saves](ubuntu-stock.json) · [Hosted stock run](https://github.com/lucronn/sdcp/actions/runs/51625803426)

For the original receipts, extract the [Mac archive](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/mac-stock.zip) or [Ubuntu archive](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/ubuntu-stock.zip). Run `python ../check_play.py stock PREVIOUS CANDIDATE --road --check` on the two extracted directories. Add `--ubuntu` for the Ubuntu archive. The live September camera compares against the previous release and is scored by `../check_play.py live PREVIOUS_CAMERA CANDIDATE_CAMERA --source SOURCE --road --check`.

## What the ordinary download ran

A new Mac workspace and the existing workspace installed identical public bytes. The normal workspace link repeated all **149 moves** and camera hashes in a **168-point** race. On a fresh Ubuntu worker the public link started one participant and it answered **596/596 turns** in four games with zero callback errors. [Workspace selection](registry.json) · [Mac race](entry.json) · [Original Mac receipt](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/mac-entry.zip) · [Ubuntu report](ubuntu-entry.json) · [Original Ubuntu files](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/ubuntu-entry.zip)

## Download and reproduce

[Download the tested notebook and matching source](https://github.com/lucronn/sdcp/releases/tag/camera-road-margins). The clean package rebuilt the same tested notebook, compiled six native helpers and passed 807 tests. The original scalar planner is still available when the native helper is missing. [Package checks](package.json) · [Installed tests](installed-tests.txt) · [Fallback and fractional-speed tests](test_road_margins.py)

From the parent directory, run `python hosted.py NEW_DIRECTORY --road` with the established practice environment and libjpeg-turbo. It downloads the three original cameras, rebuilds both notebooks, checks each computed margin against the scalar method and times ordinary participant calls. To rebuild just the distributable, use `python package.py ORIGINAL_SOURCE.tar.gz ORGANIZER_KIT NEW_DIRECTORY --road`. [Hosted checks](../hosted.py) · [Independent margin check](audit_margins.py)
