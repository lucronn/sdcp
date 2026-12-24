# Keeping the original game camera

The two original ten-minute Frogger archives totaled 1,082.8 MB. The new archives total **31.5 MB**. Both restored every one of the **23,992** original JPEGs plus the two games' receipts. Ordering the untouched JPEGs in time and giving Zstandard the same long history still used 888.1 MB. On the Mac the optional native encoder spent about 62 seconds per game packing and checking each transform, then about 45 seconds independently restoring the archive. Both native jobs ran concurrently. [Archive sizes, raw byte counts and hashes](storage.json) · [Download both games](https://github.com/lucronn/sdcp/releases/tag/exact-game-cameras)

In the 20-second film the left side shows the original camera. The right shows which areas the block comparison marked for refresh. Dark pixels can be copied from the previous picture. Across 398 pairs on Mac and Linux, the comparison could reuse **80%** of the picture on average. I separately decoded every full image and checked every RGB pixel. **Zero** changed pixels fell outside the marked areas. This is a recording and replay measurement. [Watch the original pictures and refresh regions](../../../media/practice-demos/exact-game-cameras/what-changed.mp4) · [Every tested frame](changed-blocks.json) · [Block comparison](changed_blocks.py)

The practice recorder used to hold all original JPEGs until the game ended. A single writer now drains at most two batches while the next turns play. The manifest still names the original files. Replaying a ten-minute camera into fresh processes used 1,020 MB with the earlier recorder and 39–41 MB with the revision. All 11,996 JPEGs and all 2,999 manifest entries matched. These memory measurements cover the recorder process. [Four full runs in alternating order](recorder.json)

For downloadable archives, SDCP gives each group of JPEG blocks a restart boundary before compressing pictures in time order. An unchanged group of blocks can then produce the same bytes in adjacent pictures even when a different part of the screen changes. The archive keeps this representation only when reversing it reproduces the original file byte for byte. Other JPEGs go into the archive untouched. Unpacking checks the digest of every JPEG and reconciles every picture with the original manifest. Notebook and opening-frame duplicates are excluded as in the earlier hosted archives.

## Rebuild the picture in Chrome

The [interactive two-second replay](https://lucronn.github.io/sdcp/camera-replay/#frame-4952) sends one opening picture and the JPEG blocks that changed in each of the next 40 frames. Your browser assembles the current JPEG, decodes it and verifies its RGB against the original. The right side highlights the areas that need refreshing. The player fetched **1.86 MB of camera data**. The 41 original JPEGs total **3.11 MB**. The first approach sent differences between decoded RGB spans and used **12.78 MB**. Both figures for the working player exclude the HTML, JavaScript, fonts and frame index. On desktop Chrome all 41 displayed canvases matched the original RGB and the player fetched each update once. Mobile Chrome passed forward and reverse stepping. [Original camera hashes and three payload sizes](../../../site/camera-replay/camera.json) · [Browser checks](browser-check.json) · [Export the same clip](export_replay.py)

Switch the decoder between “Whole picture” and “Changed rows and their neighbors”. Both receive the same bytes. The whole-picture path decodes **760 rows** per update. The selective path builds a shorter JPEG containing the affected rows and the neighbors needed for accurate color. It decoded **533 rows on average** and copied the marked pixels into the previous picture. Both modes reproduced all 41 original RGB hashes. Across six counterbalanced Chrome runs, median local time to assemble, decode and copy an update fell from **5.0 ms to 3.1 ms**. This interval excludes fetching, hashing and painting the two demonstration canvases. [Every timing and row count](browser-row-timing.json) · [Run the measurement](check_replay.py)

## Reproduce

The same block reader and browser decoder also handled the first 41 native frames from a brick-breaker and a four-in-a-row game. All 41 brick-breaker pictures were distinct. They went from **436.9 kB to 28.7 kB**, and the browser decoded an average **75 of 600 rows** per update. The board's first 41 pictures were identical. One original JPEG already stores that opening in **59.3 kB**. The update format used **56.2 kB** and decoded zero rows after the opening. All 123 independently checked canvases across the three games matched the original RGB. [Try the moving ball](https://lucronn.github.io/sdcp/camera-replay/?game=paddle#frame-20) · [Try the still board](https://lucronn.github.io/sdcp/camera-replay/?game=columns#frame-20) · [Brick-breaker source study](../README.md) · [Board source study](../../four-in-a-row/)

To export either opening, run `python3 export_replay.py path/to/native/game destination --first 1`. The original Mac games were the December 19 `court_a` baseline A and the March 2 `columns-mar02` transfer control. The row decoder and encoder receive the native frame dimensions. The game selector only chooses a recording.

Install Python 3.11 or later, Zstandard and the libjpeg-turbo command-line tools. Unpack the portable download into a new directory with the command below. The usual pictures, camera manifest and organizer receipts appear under `restored/cameras/`.

```sh
python3 pack.py --unpack mac-live.camera.tar.zst restored
```

Create a verified camera archive with `python3 pack.py --restart path/to/game game.camera.tar.zst`. Hosts with a C compiler, pkg-config and libjpeg-turbo 3 development headers may add `--native` to perform the same transform in process. Omit `--restart` for the chronological control, which stores the unmodified JPEGs in a standard tar archive. Run `python3 -m unittest -v test_storage` here to check a mixed camera and interrupted output.

[Advance registration](registration.md) · [Recorder](../play.py) · [Archive and restore](pack.py)
