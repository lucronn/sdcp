# Reading the edge of a moving log

At 57.4 seconds on an archived Frogger course, the frog covers the end of its log. The single-picture reader masks 18 columns. It sees the open bay and part of the log but cannot tell how much log remains under the frog. Four earlier pictures show the same log displaced by 5, 10, 15 and 20 columns. Aligning them against the exposed parts of the current picture recovers evidence of support in **16 columns** and leaves **two unknown**. A column here is one pixel in the participant's half-size horizontal strip. [Compare the original pictures](hidden-log.png) · [Inspect the positions](strip-june.json) · [Read the observation code](strips/reader.py)

The reader uses foreground and background marks that the ordinary camera reader already measures. For each earlier picture, it searches for a displacement that fits the still-visible marks. It rejects close ties, checks adjacent pixels and requires two distinct capture times to agree before reporting a hidden sample. Its output is a set of supported classifications and unknowns.

On an Apple M4, packing and aligning the five already measured strips from this observation took **0.124 ms of CPU** at the median and **0.279 ms** at the 95th percentile over 200 repeats. Camera delivery and image decoding happen before this measurement. [All 200 samples](timing.json) · [Timing code](strips/timing.py)

On the same recorded observation the original player jumped up. The new jump planner also kept the original jump when it had only the current picture. Given the 16 recovered columns, it would have stepped left. That last comparison replays an old decision. The resulting landing remains unmeasured. [Recheck the individual decision](history.py) · [Original input and both alternatives](history.json)

## Two independent tests

The live player experiment compares the selected contest-practice notebook to a revision that checks the frog's whole width. If the edges would clip the opening, it looks for a supported wait or sideways step and reevaluates at the next turn. It uses only the current visible strip and the measured speed and contact time. The separate hidden-strip reader is tested offline against withheld markings. Both frozen live notebooks used the single-picture support reader. [Jump-planner change](player.patch) · [Notebook identities](participants.json) · [Registered game comparison](registration.md) · [Registered observation test](strip-registration.md)

The first 512 camera pictures matched on June. At 25.6 seconds the released player jumped and its revision waited. Both games delivered all 449 scheduled decisions. The two live players finished with **two and five frogs home** respectively. Their final native pictures show **Game Over** and **You Win!**. The standard ending reader uses Linux font samples and returned “unrecognized lettering” for the Mac banners. Occupied bays are measured independently in consecutive game pictures. [See the two native endings](june-endings.png) · [Both original score and control records](june.json)

| 90-second practice course | Released | Revised | First different input |
| --- | ---: | ---: | --- |
| June, known | 2 | 5 | At 25.6 s the release jumped up and the revision waited |
| January, fresh | 0 | 2 | At 12.2 s the release jumped up and the revision waited |
| February, fresh | 1 | 1 | All 449 inputs and all 1,796 pictures matched |
| March, fresh | 1 | 4 | At 24.2 s the release jumped up and the revision moved left |

The new jump planner met the registered transfer criterion. Both players received all 449 scheduled turns and 1,796 original pictures in every game, with identical pictures through each first changed input. The organizer supplies no numeric score for this outside practice game. The counts above use the visible bays in consecutive camera pictures. [Watch the comparison](../../../../media/practice-demos/hidden-log/previous-pictures.mp4) · [See all eight original endings](outcomes.png) · [Game-by-game logs and camera digests](results.json)

On Ubuntu the earlier and revised notebooks each played the four published organizer games independently for 30 seconds. They matched all **596 controls, 596 camera hashes and four pictured scores**. The revised notebook passed 797 tests in the hosted package and both save layouts. The source package with the newer practice runner passed 802 tests on Mac. These runs qualify the downloadable practice candidate. Ranked performance remains unmeasured. [Ubuntu comparison](ubuntu-stock.json) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51612320533) · [Raw Linux receipts](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/ubuntu-stock-receipts.tar.zst)

The revised player is now the selected practice download. The Mac pair also matched all 596 controls and camera hashes. [See the first different landing and both release checks](selection/)

### How much of the hidden edge was right?

On three fresh courses, I covered 18 consecutive readings in each of **1,372 visible patches**. The original readings were kept for scoring. Across all 24,696 samples the history reader reported 24,106, got all 24,106 right and left 590 unknown. Of the **255 patches that actually contained an edge**, it reported **4,079 of 4,590 samples** correctly and left 511 unknown. The old rule missed all 2,234 foreground samples in those edge patches. The new reader recovered 1,978 of them. These are foreground and background labels already extracted from the pictures. [All three courses and coverage](strips.json) · [Every concealed reference and both answers](strips.windows.json.gz) · [Independent recount](verify.py)

## Does the same reader follow scrolling print?

I used the same strip reader on archived document lookups in a Linux desktop, this time looking vertically at scrolling print. Across **8,262 masked windows** in the plain-text and large-print recordings, just **one** yielded two same-direction measurements of motion. The reader reported ink in five of its 18 samples. The original had ink in two of those five. The other 13 stayed unknown. This missed the registered desktop transfer threshold. [Both recordings and original task](../../../desktop-demos/document-lookups/) · [Desktop results and the wrong readings](desktop.json) · [Every masked desktop window](desktop.windows.json.gz) · [Original registration](desktop-registration.md)

Run `python strips/desktop.py ../../../desktop-demos/document-lookups desktop.json` with FFmpeg installed to repeat this check on the two public videos. The reference is the thresholded ink in the decoded recordings. The comparison used the identical strip reconstruction code that reads the pictured log.

## Reproduce the river recordings

Use Python 3.12 and the organizer Python dependencies. Install Playwright's headless Chromium. Run `python run_panel.py NEW_DIRECTORY ORGANIZER_KIT` from this directory. The script verifies the release archive, both rebuilt notebooks, the organizer implementation and the upstream game's archive before play. Each course uses a fresh game process per participant. Run `python score.py NEW_DIRECTORY NEW_DIRECTORY/source results.json` to recount the occupied bays and check input and camera prefixes.

The evidence release contains the tested notebook and all eight compressed original cameras. Each camera contains its organizer receipts and original JPEGs. The packer restored every archive and compared every file with the capture before publication. Use `pack.py --unpack CAMERA.tar.zst NEW_DIRECTORY` from the camera tools to restore one run. [Download the exact cameras and trial notebook](https://github.com/lucronn/sdcp/releases/tag/hidden-log-evidence) · [Camera archive tools](../../../unfamiliar-paddle/camera-storage/)

Run `python strips/measure.py NEW_DIRECTORY/source NEW_DIRECTORY strips.json` to repeat the withheld-window study. Run `python strips/test_reader.py` to check uncertainty, conflicting observations, both displacement signs and the concealed reference. The historic inspection uses the archived June trial from the previous width experiment. [Previous original cameras](https://github.com/lucronn/sdcp/releases/tag/measured-bay-width) · [Updated notebook's 802 installed tests](installed-suite.txt)
