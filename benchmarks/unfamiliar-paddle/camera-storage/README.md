# Keeping the original game camera

The practice recorder used to hold all original JPEGs until the game ended. A single writer now drains at most two batches while the next turns play. The manifest still names the original files. Replaying a ten-minute camera into fresh processes used 1,020 MB with the earlier recorder and 39–41 MB with the revision. All 11,996 JPEGs and all 2,999 manifest entries matched. These memory measurements cover the recorder process. [Four full runs in alternating order](recorder.json)

For downloadable archives, SDCP gives each group of JPEG blocks a restart boundary before compressing pictures in time order. An unchanged group of blocks can then produce the same bytes in adjacent pictures even when a different part of the screen changes. The archive keeps this representation only when reversing it reproduces the original file byte for byte. Other JPEGs go into the archive untouched. Unpacking checks the digest of every JPEG and reconciles every picture with the original manifest. Notebook and opening-frame duplicates are excluded as in the earlier hosted archives.

## Reproduce

Install Python 3.11 or later, Zstandard and the libjpeg-turbo command-line tools. Unpack the portable download into a new directory with the command below. The usual pictures, camera manifest and organizer receipts appear under `restored/cameras/`.

```sh
python3 pack.py --unpack mac-live.camera.tar.zst restored
```

Create a verified camera archive with `python3 pack.py --restart path/to/game game.camera.tar.zst`. Hosts with a C compiler, pkg-config and libjpeg-turbo 3 development headers may add `--native` to perform the same transform in process. Omit `--restart` for the chronological control, which stores the unmodified JPEGs in a standard tar archive. Run `python3 -m unittest -v test_storage` here to check a mixed camera and interrupted output.

[Advance registration](registration.md) · [Recorder](../play.py) · [Archive and restore](pack.py)
