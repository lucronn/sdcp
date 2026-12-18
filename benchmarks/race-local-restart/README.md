# Restarting a race while GPT is busy

On course A, GPT’s first reply took **67.2 seconds**. The race lasted 60 seconds. The car reached the finish at 8.25 seconds and stayed there. With the local restart enabled, it got back on the road eight times on that course. Both versions peaked at 46 points.

| Six one-minute races | GPT restart | Local restart + GPT | Competition notebook |
| --- | ---: | ---: | ---: |
| Course A peak | 46 | 46 | 346 |
| Course B peak | 63 | 46 | 346 |
| Mean finish-to-road wait, capped at 4 s | 3.36 s | 0.37 s | No finishes |
| Finishes that returned to the road | 2 of 4 | 17 of 17 | No finishes |
| Model calls during play | 17 | 30 | 0 |
| Accepted inputs other than skip | 8 | 31 | 124 |

The course B peak fell from 63 to 46, so the local restart stays experimental. The offline notebook scored 346 on each course and remains the competition version.

[Watch both courses at game speed](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/restarting-a-race.mp4) · [All action receipts and card intervals](live-results.json) · [Original recordings](races)

## What happened at the finish

The game registered a held Space on all 17 local restarts. Nine GPT requests were outstanding when their attempts ended. The driver discarded five replies on the score card and two after the new road appeared. Two more returned after the game clock expired. None reached a new attempt. Every discarded steering command came from an attempt that had already ended.

Observed median finish-to-road waits were 2.73 s for GPT restart and 0.40 s for local restart. An unfinished attempt with at least four seconds of follow-up contributes four seconds to the capped mean. Every observed finish had enough follow-up for that calculation. The hosted lanes made 17 and 30 calls. Model latency varied between these independent runs.

The offline runs shared 873 of 1,200 exact pictures and 298 of 299 choices. The seed change gave this notebook two very similar drives.

Each race had 1,200 original 640 × 640 pictures. Each lane logged all 598 participant callbacks across the two courses. The native check reconstructed 615 decisions with the exact notebook source, including every offline callback and every local restart. The public Linux check replays the hosted policies and verifies the controls, pictures and scores in all three lanes. Repeating the notebook decision check requires the identified competition notebook. One launch stopped at a directory-identity check before the game opened. Resolving the two macOS path aliases fixed it. All six scored races ran once in their declared order. [Schedule](schedule.jsonl) · [Launch record](launch-check.json) · [Native check](native-check.json) · [Notebook identity](notebook-identity.json)

Each hosted driver used `gpt-6.2-sol` with low reasoning, the same driving instructions and the same measurements of the original pixels. The notebook ran locally. These are practice results from the organizer’s game.

## Checking the earlier races

The starting screen and the finish screen both say “press space to start.” The candidate first has to see a road. It can then ask the notebook's local racing policy for a restart when two consecutive delivered pictures show the same score-card layout. Any model reply still pending belongs to the attempt that just ended.

Across **14,400 original frames from twelve races**, the reader found **40 of 40 finishes**. It raised no restart signal in **6,854 driving frames** or **96 opening frames**. Four of those races kept the complete strips actually delivered to the participant. All 17 finishes in those runs had a confirmed pair in a delivered packet. The other eight kept the original underlying frames and the current observation but did not record the delivered strip.

On the 85-point card, the first finish picture was frame 474. Frame 475 confirmed the layout. The participant received those pixels in its frame 476 callback, 0.10 game-seconds after the finish first appeared. [Archived frame and packet counts](archive-results.json) · [What the code checks](restart.py) · [Frozen live comparison](https://github.com/lucronn/sdcp/issues/11#issuecomment-7833629782)

With Pillow installed, run `python3 benchmarks/race-local-restart/archive_check.py` to recheck the archived recordings and `python3 benchmarks/race-local-restart/test_restart.py` to exercise delayed steering, delayed Space, missing pictures and an explicitly refused restart.

To recheck the six new runs, use `python3 benchmarks/race-local-restart/verify_live.py`. With ffmpeg and ffprobe installed, `python3 benchmarks/race-local-restart/verify_film.py` also compares all 7,200 depicted boards with their source frames.
