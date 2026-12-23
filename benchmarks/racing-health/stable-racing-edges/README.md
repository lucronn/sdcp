# Which pixels count as a racing obstacle?

On road 601194, two native cameras showed detached orange marks in slightly different places. The previous notebook steered left in one race and up in the other. Five blue pixels changed another decision ten seconds later. Both cars finished at 672. [Original steering comparison](../shorter-sideways-driver/#why-the-eighth-race-steered-differently) · [Development issue](https://github.com/lucronn/sdcp/issues/178)

The experimental notebook keeps a pixel in the planner's obstacle and refill maps if it belongs to a solid three-by-three square. This removes narrow specks and preserves rectangles at least three pixels wide and high. The camera still measures the car, health and scrolling in the ordinary way. The filter sees only the measured color maps. [Participant change](planner.patch) · [Notebook identities](builds.json)

First compare the old and new decisions on the two independent edge changes and on nine original recordings covering eight familiar courses. Measure the full decision on identical pictures in alternating baseline and trial order. If either independent edge decision agrees across both recordings, drive all eight roads head-to-head on Ubuntu against the previous two-tick notebook. A pair needs 599 replies per driver, 2,396 received pictures, accepted steering and a full two-minute clock. Keep every original and allow one repeat for an incomplete pair. Compare pictured best-life scores, crashes and CPU separately. The existing release criteria still apply.

The three-by-three rule made the same choice on both cameras at 13.00 and 23.80 seconds. Both notebooks still receive the same original queued controls during this offline comparison. The candidate passed 765 installed tests and built six native helpers. [Paired pictures and plans](edge-probes.json) · [Source package](package.json)

## Isolating the first new crash on road 242189

With both maps filtered, a previously clean 654-point race crashed at 20.40 seconds with 104 points and reached 547 on its next life. Both cameras and all earlier controls agreed when the first different reply arrived at 14.60 seconds. On that picture, filtering obstacles alone reproduced the new steering. Filtering refills alone kept the original steering. On the earlier 672-point recordings, filtering obstacles alone resolved the 13.00-second decision. Filtering refills alone resolved the 23.80-second decision. [All four settings on identical inputs](separate-maps.json)

Freeze two separate notebooks, one filtering obstacles and one filtering refills. Compare each against a new two-tick control in a two-minute native race on 242189. Keep all four original drives. An incomplete pair gets one repeat. Measure the first different control, first crash, score on that life and best full-race score before attributing a race outcome to either map. [Obstacle-only notebook](obstacles/builds.json) · [Refill-only notebook](refills/builds.json)

On road 242189, the car with both filters crashed at **104 points**. Filtering obstacles alone reproduced every move through that crash. Both cars reached 547 after restarting. Filtering only refills finished cleanly at **655**, one point ahead of the unfiltered car. [Watch all four conditions](which-filter.mp4#t=0.1) · [Independent native comparisons](split-results.json) · [Next test on the seven remaining roads](https://github.com/lucronn/sdcp/issues/179)

| Filter | First life | Best life | Crashes |
| --- | ---: | ---: | ---: |
| No filter | 654 | 654 | 0 |
| Obstacles only | 104 | 547 | 1 |
| Refills only | 655 | 655 | 0 |
| Both | 104 | 547 | 1 |

The obstacle filter first steered differently from its control at 14.60 seconds and matched the combined filter’s first 204 steering decisions. The refill filter first steered differently from its control at 22.40 seconds and matched the combined filter’s first 72 steering decisions. Both fresh unfiltered cars finished with 654 points and 0 crashes. Both individual notebooks passed the same 765 tests. Read the first life separately from the highest life after a restart. [Raw archive checksums](split-archives.json) · [Crash scorecards](split-scorecards.png)

To rebuild and replay both single-map experiments, run the following after the main archive verifier.

```sh
python split_results.py /path/to/new-assets /tmp/solid-verified/rebuilt-players /path/to/kit /tmp --check
```

## Eight fresh drives on the familiar roads

Across eight two-minute practice races, the earlier experimental driver scored **5,286 points with zero crashes**. The filtered driver scored **4,878 with two crashes**, losing on seven roads and tying on one. Each road counts the best score on a single life. I kept the existing contest download. [Watch the 36-second replay](edge-filter.mp4#t=0.1)

| Road | Two-tick score | Filtered score | Two-tick crashes | Filtered crashes |
| --- | ---: | ---: | ---: | ---: |
| 242189 | 654 | 547 | 0 | 1 |
| 736006 | 651 | 650 | 0 | 0 |
| 165184 | 668 | 663 | 0 | 0 |
| 230145 | 664 | 664 | 0 | 0 |
| 341528 | 674 | 652 | 0 | 0 |
| 680897 | 655 | 644 | 0 | 0 |
| 820648 | 648 | 390 | 0 | 1 |
| 601194 | 672 | 668 | 0 | 0 |

The registered single repeat was used on 820648. Each original and repeat is archived. Both drivers received 2,396 pictures and made 599 decisions on each complete race. The practice gateway returned no raw score and saved zero. The scores above come from the on-screen digits and result cards. [Every measured drive](native.json) · [Original archives](archives.json) · [Pictured crash scores](scorecards.png)

## Timing and camera stability

Both 672-point recordings used the same JPEG dimensions, chroma subsampling and quantization tables. On the original inputs, the two-tick notebook disagreed with itself on five of 599 decisions. The new notebook disagreed on three. Those three observations include the keys the original drivers had already scheduled.

On the nine recordings, the filter changed **178 of 5,391 replies**, including replies on all seven other roads. The median decision CPU on the Mac went from **0.846 to 0.887 milliseconds**. Total decision CPU changed by +4.0%. Four paired passes alternated which notebook ran first. Each timer covered the full decision after the observation was restored. [Decisions and timings](replay.json) · [Individual time samples](https://github.com/lucronn/sdcp/releases/tag/racing-stable-edges)

## Reproduce

Download the [experimental notebook, raw game recordings and timing samples](https://github.com/lucronn/sdcp/releases/tag/racing-stable-edges). Use the organizer practice Python environment, zstd, a C compiler, the pinned organizer kit and a new output directory. From this directory:

```sh
python verify_native.py /path/to/new-assets /path/to/kit /tmp/solid-verified
python replay.py check-samples /path/to/new-assets/replay-samples.json.gz
```

For the original camera comparison, download the eight route archives from the [two-tick release](https://github.com/lucronn/sdcp/releases/tag/racing-shorter-sideways) and held8.tar.zst from the [earlier camera driver](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up). The next command restores the nine camera recordings. The full profile writes new timing samples for the host running it.

```sh
python restore_cameras.py /path/to/two-tick-assets /path/to/earlier-assets /tmp/solid-cameras
python edge_probe.py /tmp/solid-cameras /tmp/solid-verified/rebuilt-players/release /tmp/solid-verified/rebuilt-players/trial /path/to/kit --check
python replay.py profile /tmp/solid-cameras /tmp/solid-verified/rebuilt-players/release /tmp/solid-verified/rebuilt-players/trial /path/to/kit /tmp/solid-profile
```

To check the first turn with each filter switched on separately, unpack the two native drives for road 242189 and replay all four camera histories.

```sh
mkdir -p /tmp/solid-pair/held1
tar --zstd -xf /path/to/new-assets/held1.tar.zst -C /tmp/solid-pair/held1
python separate_maps.py /tmp/solid-cameras /tmp/solid-pair/held1 /tmp/solid-verified/rebuilt-players/trial /path/to/kit --check
```
