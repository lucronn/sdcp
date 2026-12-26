# Keep an actor the camera already confirmed

On the May 21 opening the ordinary tracker had correctly located the bird in two successive pictures. The first-flap revision switched tracking modes when a cloud hid its outline on the third. On April 30 and May 9 the same check had corrected a genuine mistake. Comparing the material at the start and on the action receipt distinguishes those cases even when a cloud and bird share a horizontal position. [Source](flap_flight.py) · [Frozen test conditions](protocol.md)

On the exact organizer requests from the five Mac courses and one Ubuntu course, this notebook produced **894 of 894** reference inputs. The comparison used the six-gate May 21 camera, the ten-gate April 30 Mac camera, the seven-gate April 30 Ubuntu camera, and the three-, four- and ten-gate originals from the other dates. These are fixed-camera replays. [Per-course request fingerprints and counts](replays.json) · [973 installed tests](installed-tests.txt)

On May 21 the first-flap player sent an extra flap at **1.20 seconds**. The revised notebook waited and reached **6 gates** in the live game, up from **1**. All 596 pictures from its new run matched the previous six-gate recording. On April 30, the cloud was 28 thumbnail pixels to the left of the matching patch, and the new notebook retained the ten-gate flight. On May 9 the cloud and bird had almost the same horizontal position but were **58 pixels apart vertically** when the notebook sent the start key. [Opening measurements](opening-readings.json) · [Watch the full May 21 comparison](../../../../../../media/practice-demos/painted-flight/the-bird-was-in-the-right-place.mp4)

| Live Mac course | First-flap notebook | Checks both sightings |
| --- | ---: | ---: |
| May 21 | 1 | 6 |
| April 30 | 10 | 10 |
| May 9 | 3 | 3 |

All six games delivered 149 decisions and 596 pictures. The new May 9 and April 30 flights repeated every input and picture from the first-flap player, while May 21 repeated the six-gate run from the preceding notebook. On older recordings this revision also matched the selected player's 2,386 flight decisions and 1,192 mixed-game decisions. [Score changes](mac-results.json) · [Live camera and input comparison](continuity.json) · [Earlier organizer requests](regressions.json)

| Ubuntu 24.04 practice course | First-flap notebook | Checks both sightings |
| --- | ---: | ---: |
| May 21 | 0 | 6 |
| June 7, unopened | 10 | 10 |
| June 18, unopened | 7 | 8 |

All six Linux games also delivered every decision. On June 18 the players received identical pictures until they timed a flap differently at **16.20 seconds**. The revision reached its eighth gate at **23.20 seconds**. After the loss, Space returned the game to its title screen. The last **72 pictures** match the pictured opening title, with at least 98.38% overlap of the title ink in each picture. The participant stayed there through the end of the episode. [Linux score, input receipts and request hashes](ubuntu-results.json) · [Three original pictures of that ending](return-to-title.jpg) · [Ubuntu organizer run](https://github.com/lucronn/sdcp/actions/runs/52023870854)

Kaggle completed a private CPU build. Its downloaded notebook reproduced **596 of 596 pictures and inputs** from the four public starter openings. The installed participant passed **973 tests on both Mac and Ubuntu**. This notebook is the selected contest-practice release. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/corroborated-flight-opening/sdcp-contest.ipynb) · [Kaggle build](kaggle/hosted.json) · [Starter-game comparisons](kaggle/starters.json) · [Qualification](qualification.json)

## Reproduce the scores

The release includes the source package and two original camera archives. Rebuild with `python build.py FIRST_FLAP_SOURCE ORGANIZER_KIT OUTPUT`. To recount an archive, run `python cameras.py ARCHIVE PLATFORM ORIGINAL_MAC ORIGINAL_UBUNTU ORGANIZER_KIT` with `mac` or `ubuntu` as the platform. The original directories contain the extracted painted-flight reference cameras. The recount verifies the organizer requests, then checks the printed counters. [Release files and cameras](https://github.com/lucronn/sdcp/releases/tag/corroborated-flight-opening) · [File digests](archives.json) · [Prior reference cameras](https://github.com/lucronn/sdcp/releases/tag/painted-flight-practice)
