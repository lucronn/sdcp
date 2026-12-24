# Two ten-minute maze runs added 1.79 MB to an existing recording

Saved on its own, the new pair takes **510.3 MB**. The recorder found 4,710 of 4,714 picture files in an earlier recording and saved the 4 new ones alongside both turn logs. Keeping the earlier 511.2 MB archive brought the additional storage to **1.79 MB**. I rebuilt the standalone recording and checked every picture and both players’ original records. On a machine starting from scratch, the base and the small file together take 513.0 MB. [Exact byte counts](native/first/january/storage.json) · [Native Mac receipt](native/first/january/host.json)

The recorder hashes each JPEG that actually arrives. It can reconstruct an old picture only when the new bytes match the earlier picture’s digest and length. New pictures are saved in full. The notebooks receive the normal game observations. [Capture](local_capture.py) · [Reconstruction and verification](local_recording.py)

Download the [earlier recording](https://github.com/lucronn/sdcp/releases/download/maze-current-deadline/mac-local-january-flower-pair.tar.zst) and [compact first attempt](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/mac-first-camera-delta.tar.zst) into the same directory. From this study directory, run the following with Python 3.12, zstd, libjpeg and the [practice dependencies](../../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Set the first two paths to your downloads.

```sh
base=/path/to/mac-local-january-flower-pair.tar.zst
delta=/path/to/mac-first-camera-delta.tar.zst
python local_recording.py verify /tmp/maze-restore "$delta" "$base" 2cf44e36f028ce0aa16400bceb42aa6c6a55274c848cf481cf861b89807b1d18 --attempt first
```

Compare the resulting `/tmp/maze-restore/evidence/first-january.tar.zst` with the [standalone download](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/first-january.tar.zst). Its SHA-256 is `c35b943f645e7a677b399e2832ea352eb177fe93a8b56cd83c67336f33b5d64f`. The saved scorecard preserves the original game clock, including the two turns the current player missed. [First January scorecard](native/first/january/scores.json)
