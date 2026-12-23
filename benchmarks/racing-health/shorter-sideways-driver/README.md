# A two-tick limit on the camera driver's sideways turn

The one- and two-tick probes were frozen on two previously clean courses. Two ticks earned 1,325 combined best-life points and finished both courses cleanly. One tick earned 1,222 and crashed once. The portable notebook limits consecutive lateral motion in either direction to two ticks per four-tick reply. A pause, a vertical move or a reversal starts a new run. The earlier one-second route still identifies the escape opportunity. The capped reply can have a shorter projected clearance. [Measured timing probes](../shorter-sideways-turns/) · [Participant change](planner.patch)

Before playing the eight courses again, replay this notebook on the two new two-tick recordings and the other six earlier camera-driver recordings. For any recording where all 599 replies agree, register the complete sequence of decisions and game pictures and its expected outcome. Compare each registration to an independent native drive by this same notebook. Every course gets a fresh selected-driver control. Retain all original attempts and allow one repeat of an incomplete clock. [Registered references](expected-paths.json) · [Frozen notebooks](builds.json) · [Development issue](https://github.com/lucronn/sdcp/issues/177)

The frozen notebook replayed all 4,792 replies on the eight reference paths. Those paths end with **5,286 combined best-life points and zero crashes**. The native comparison tests whether all 19,168 game pictures actually arrive in the registered order.

## Eight independent Ubuntu races

I used earlier recordings to predict the scores on eight familiar roads. I published the predictions, then let the camera-only driver race. It hit all eight. Seven runs also matched every steering decision and game picture. On road 601194, the very first picture differed. The car made five different decisions, the first at 13 seconds, and still finished at 672. [Watch the synchronized cameras](eight-road-replay.mp4#t=0.1) · [Timestamped registration](https://github.com/lucronn/sdcp/issues/177#issuecomment-8012846366)

Across eight two-minute races, the current contest driver scored **4,747 points and crashed twice**. The earlier experiment scored **5,272**. Shortening its turn from 0.15 to 0.10 seconds raised that to **5,286**, with **zero crashes** in both experiments. Each total adds the best life on each road. The new driver still scored below the current one on three clean roads, by 14 points on one, four on another and one on the third. I kept the current contest notebook.

Across all eight roads, **4,787 of 4,792 steering decisions** and **16,772 of 19,168 JPEG frames** matched the registrations exactly. On road 601194, the first decoded image differed at 36,680 of 409,600 pixels. All five differing decisions came before the registered escape at 62.2 seconds. The cause of the opening image difference is unverified. [Count the matching pictures and decisions](route-matches.json) · [Investigate the five different steering decisions](https://github.com/lucronn/sdcp/issues/178)

| Road | Expected | Actual | Current | Current → trial crashes | Replies and pictures matched |
| --- | ---: | ---: | ---: | ---: | --- |
| 242189 | 654 | 654 | 654 | 0 → 0 | Yes |
| 736006 | 651 | 651 | 665 | 0 → 0 | Yes |
| 165184 | 668 | 668 | 645 | 0 → 0 | Yes |
| 230145 | 664 | 664 | 665 | 0 → 0 | Yes |
| 341528 | 674 | 674 | 678 | 0 → 0 | Yes |
| 680897 | 655 | 655 | 378 | 1 → 0 | Yes |
| 820648 | 648 | 648 | 391 | 1 → 0 | Yes |
| 601194 | 672 | 672 | 671 | 0 → 0 | No |

All eight original paired clocks were complete. Each complete drive received 2,396 pictures and sent 599 replies. Digests cover the ordered frame numbers and JPEG identities and the complete sequence of acknowledged steering requests. The participant receives the ordinary organizer camera and sends steering commands. The expected scores and reference hashes are used by the offline verifier. The organizer reported a null practice score and saved zero. These scores are read from the screen. [Native measurements](results.json) · [Scorecards](scorecards.png) · [Archive checksums](archives.json)

The rebuildable notebook passed 763 installed tests and compiled six native helpers. In four stock Mac openings, 596 of 596 controls and 596 of 596 decision pictures matched the selected driver. [Mac openings](mac-openings.json) · [Native Linux practices](https://github.com/lucronn/sdcp/actions/runs/51462919848)

## Why the eighth race steered differently

I replayed the same rebuilt notebook on both sets of recorded game pictures. It reproduced all 599 original replies on each. Then I exchanged one measured input at a time between the two route calculations and checked whether each side produced the other side’s steering. This follow-up uses the completed recordings.

| Game time | What reproduced the change in both directions |
| --- | --- |
| 13.00 s | The obstacle outlines differed at 13 pixels. Exchanging those outlines switched the first move between left and up. The car position, health and estimated road speed agreed. |
| 13.20 s | The keys already scheduled by the previous reply. |
| 13.60 s | The measured car position and refill map together. The cars were now 24 pixels apart vertically. |
| 23.80 s | Five pixels in the refill map. Exchanging that map switched the choice between waiting and steering right. |
| 24.00 s | The keys already scheduled by the previous reply. |

Both cars finished at 672. These comparisons identify which planner inputs changed a decision. The source of the differences in the original rendered pictures is still open. [Measurements for each exchange](edge-sensitivity.json) · [Replay and comparison code](edge_sensitivity.py) · [Ongoing camera work](https://github.com/lucronn/sdcp/issues/178)

## Reproduce

Download the [raw archives and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-shorter-sideways). In the public organizer practice Python environment, with zstd, a C compiler and the pinned organizer kit, run the following from this directory. Use a new output directory.

```sh
python panel.py restore /path/to/release-assets /path/to/organizer-kit /tmp/shorter-driver-verified
```

To reconstruct the pre-race expectations, put the assets from the [previous camera notebook](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up) in a separate folder. Use the rebuilt trial source and an existing empty scratch directory.

```sh
python expected_paths.py /path/to/release-assets /path/to/earlier-assets /tmp/shorter-driver-verified/rebuilt-players/trial /path/to/organizer-kit /path/to/scratch --check
python compare_routes.py /path/to/release-assets /path/to/earlier-assets /path/to/scratch --check
python edge_sensitivity.py /path/to/release-assets /path/to/earlier-assets /tmp/shorter-driver-verified/rebuilt-players/trial /path/to/organizer-kit /path/to/scratch --check
```
