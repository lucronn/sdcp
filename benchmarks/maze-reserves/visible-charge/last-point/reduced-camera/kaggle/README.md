# Replaying the image reader built by Kaggle

Kaggle built six libraries in private version 1 of the [selected notebook](../../../../../../README.md). The [version receipt](hosted.json) records the returned notebook, settings and the ordinary one-row save output. The [binary manifest](readers.json) identifies the exact six files. Their [41 KB download](https://github.com/lucronn/sdcp/releases/download/maze-camera-one-square/kaggle-v1-native-readers.tar.gz) contains only libraries compiled from the public notebook.

The comparison uses the 200-second November 12 recording from [the original reader experiment](../). The frozen checks require all 999 issued moves and visual states to match the original Ubuntu run, 94 individually recovered square images to match down to the byte, and 58 full-size RGB reads. At frame 876, the expected square contains the stairs. [Watch the original encounter](../../../../../../media/practice-demos/maze-camera-resolution/one-square.mp4) · [Issue 269](https://github.com/lucronn/sdcp/issues/269)

## Reproduce on Linux x86-64

Use Python 3.12 with the public practice requirements, zstd and libjpeg.so.8. From the repository root, run the following commands in a fresh environment.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/replay_native.py /tmp/kaggle-reader-game /tmp/kaggle-reader-assets
```

The script reconstructs the exact notebook returned by Kaggle from publicly released bytes, extracts its 25 Python modules, and installs the six downloaded binaries. It checks the original picture hashes and feeds the pictures through the ordinary contest player. After replay it checks the JPEG library actually mapped in that Python process, then tests whether all six shared libraries load. The output directory contains the per-frame states, individual tile digests and a result file. Timings from the instrumented replay do not measure speed.

The account holder can use `check_hosted.py --retain-notebook --retain-helpers` on the exact private version, then run `collect.py PACKAGE HOSTED EXPORT` to compare the notebook, saved Parquet and the binary archive with the published receipts.
