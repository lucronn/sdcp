# One screen reader across games and text editors

I changed how SDCP measures edges in a screen region. The previous native reader checked image boundaries for every pixel of a 3×3 neighborhood. The revision handles the outside columns once per scanline. Inside the image it can read the same nine samples at fixed offsets. The code uses no information about paddles, text or which application drew the pixels. Only the native-helper cell changed in the 27-cell contest notebook. [Read the C change](outline.patch) · [Rebuild the notebook](build.py)

Both versions produced **1,047 identical outlines** in the three game recordings and the eight field recordings from Mousepad and GNOME Text Editor. Each also matched an independent full-image Pillow filter. On each host both players made the same 447 moves as the original recordings. Boundary tests included 1-pixel-wide fields, partial tiles, threshold changes and repeat images. [See the same captured pixels in both readers](../../../../media/practice-demos/shared-outline-rows/one-reader-two-screens.mp4) · [Original game archives](../../pointer/acknowledged/mac/) · [Original editor crops](../../../../site/word-history/readings.json)

![Measured reader and whole-player CPU reductions](same-inputs.png)

| Recorded workload | Reader CPU on Mac, before → after | Reader CPU on Ubuntu, before → after | Whole player CPU saved, Mac / Ubuntu |
| --- | ---: | ---: | ---: |
| Keyboard Breakout, 149 turns | 11.81 → 6.91 ms | 11.49 → 6.37 ms | 5.8% / 2.7% |
| Keyboard Pong, 149 turns | 10.34 → 6.71 ms | 10.07 → 6.32 ms | −0.3% / 2.8% |
| Mouse Breakout, 149 turns | 9.68 → 6.05 ms | 10.38 → 6.19 ms | 4.0% / 2.3% |
| Two text editors, 165 field reads | 0.97 → 0.82 ms | 1.37 → 1.18 ms | — |

Each time is the median CPU consumed across the **entire recording** in seven alternating runs. The reader measurement includes Python-to-native conversion, full output image creation and the native scan. The whole-player measurement includes JPEG decoding and game decisions. The editor rows time recorded crops. They do not measure a live edit arriving over a network. [Every Mac sample](mac.json) · [Every Ubuntu sample](ubuntu.json)

I registered a 15% reader saving in every workload on both hosts. The games cleared that target. The two editors saved 15.3% on Mac and **14.0% on Ubuntu**. The revision is available as an experimental notebook. Both hosts rebuilt the same notebook and passed all 866 installed tests. The initial Ubuntu job stopped before timing because the JPEG build headers were missing. The completed worker includes them. [Criteria](registration.md) · [Executable experiment and source](https://github.com/lucronn/sdcp/releases/tag/shared-outline-rows) · [Rebuild receipt](package.json) · [First worker](https://github.com/lucronn/sdcp/actions/runs/51699752422) · [Completed Ubuntu worker](https://github.com/lucronn/sdcp/actions/runs/51699875338)

I then started a new 30-second game of Breakout and a new 30-second game of Pong through each packaged notebook on Mac. Both pairs matched all 149 moves and all 596 delivered pictures. [Complete paired cameras and game outcomes](mac-fresh.json) · [Raw game archives](https://github.com/lucronn/sdcp/releases/download/shared-outline-rows/mac-courts.tar.gz)

I also compiled the desktop project’s own compositor source, opened the library through its normal desktop loader and replayed the 165 editor crops. It reproduced the same 165 reference outlines and the same 35,810 recalculated positions. [Desktop receipt](desktop-loader.json) · [Desktop entry check](desktop_entry.py) · [Release asset sizes and hashes](archives.json)

## Reproduce

Install the organizer dependencies and the libjpeg development headers, then run `python hosted.py NEW_DIRECTORY` from this folder. It fetches the pinned notebook and 102-file organizer kit, builds both native libraries with the same C compiler flags, runs the candidate's installed test suite and replays identical inputs through both readers. It records every timing even when the target is missed. To regenerate the chart from the published scorecards, run `python figure.py` with Matplotlib installed. [Runner and timing code](compare.py) · [Ubuntu environment](../../../../.github/workflows/shared-outline-rows.yml) · [Issue 225](https://github.com/lucronn/sdcp/issues/225)
