# What does waiting for the highlight to fade cost?

On a memory board the player already has two pieces of evidence that a click worked. The organizer acknowledges the input, then the requested pad changes on camera. The previous notebook waited for the pad to return to its resting color before asking for the next one. The revision can request a different, visibly resting pad while the first one is still lit. Repeating the same pad still requires its light to go out. A conflicting pad, missing frame, or bad input receipt stops the player. [Source change](response.patch) · [Four new regression tests](test_visible_response.py) · [Frozen cases and target](registration.md)

| Fresh 120-second game, same result on Mac and Ubuntu | Previous | Revised |
| --- | ---: | ---: |
| Easy completed rounds | 14 | 14 |
| Hard completed rounds | 17 | 19 |
| Hard correct clicks in completed rounds | 153 | 190 |
| Median interval between different pads on Hard | 600 ms | 400 ms |
| Time between first and last requests on the same 12-pad Hard sequence | 6.6 s | 5.4 s |

In Easy the previous player saw eight cues in Level 15 before time expired. The revision entered all fifteen clicks. Neither recording shows Level 16. The target required a gain in *both* modes. This is an experimental practice notebook. [Watch both original Hard cameras](../../../media/practice-demos/visible-click-response/same-two-minutes.mp4) · [Every photographed cue, accepted click and next level](mac.json) · [Original recordings and frozen notebooks](https://github.com/lucronn/sdcp/releases/tag/visible-click-response)

The two Ubuntu workers independently rebuilt the pinned notebooks and ran them against the same fresh game. Each recording delivered 2,396 consecutive camera frames and all 599 decisions. The number of verified rounds, number of clicks and median interval above reproduced on Ubuntu. [Ubuntu camera audit](ubuntu.json) · [Hosted organizer runs](https://github.com/lucronn/sdcp/actions/runs/51669311499)

On the previously measured November Hard board the Mac rematch went from 17 to 20 completed rounds and from 153 to 210 confirmed clicks. The revised player requested a different pad 174 times while the previous response remained visible. [All five matched pairs](summary.json) · [Original archive sizes and checksums](archives.json)

## Can the desktop watcher see the same response?

I replayed every click from a completed round of the four fresh Mac runs through SDCP’s ordinary desktop watcher and host verifier. For each click I requested a 9 × 9 area at the actual click coordinates. The watcher reported the first pixel change on the same frame as the independent game camera audit **553 of 553 times**. A separate pad stayed quiet in **64 of 64** control checks. The guest returned a one-cell change report and **zero image bytes**. This is playback through the production guest and host on Mac. The contest notebooks themselves received organizer JPEGs. [All desktop receipts and controls](desktop-mac.json) · [Reproduce the comparison](desktop_evidence.py)

## Reproduce

Download the source archive from the [parent release](https://github.com/lucronn/sdcp/releases/tag/four-sampled-colors). Run `python package.py ORIGINAL_SOURCE.tar.gz ORGANIZER_KIT OUTPUT` in the organizer Python environment to rebuild the revision and run its installed tests. The release passed 846 tests with six compiled helpers. [Package identities](package.json) · [Installed test output](installed-tests.txt)

For an individual comparison, extract its two recordings into one directory and run `python audit_runs.py RECORDINGS may-hard`. The independent scorer verifies frame continuity and input receipts, reads the original camera pixels and requires the following level heading before crediting a round. Timestamps are game frames at 20 Hz. The film aligns the first clicks in Level 12, then shows both games on the same two-minute clock. [Audit implementation](audit_runs.py) · [Film renderer](film.py)

Download the five `.tar.xz` release assets into one directory and run `python verify.py ARCHIVES` to reproduce every published score and click interval. To reproduce the separate desktop comparison, extract both fresh Mac archives into one directory. Using the desktop project's Python environment, run `python desktop_evidence.py SDCP_CHECKOUT RECORDINGS mac.json desktop-replay.json --cases may-easy may-hard` and compare the output with `desktop-mac.json`.
