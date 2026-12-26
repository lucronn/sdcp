# Two complete replays in less space

On the 100-second Mac test, the second player's recording was 38.7 MB. With the first recording already available, **4.3 MB** reconstructed the entire second file. Keeping both cameras took **47.2 MB**, down from **81.5 MB**. You can see the two players choose different moves, then watch the reconstructed recording beside the original. [Watch the 16-second comparison](https://lucronn.github.io/sdcp/#replay-377d93ccbe684ea8)

The contest archive packer uses the selected player's seekable recording as a Zstandard reference file. It decodes the proposed difference and checks the original length and SHA-256 before publishing it. Identical streams share one file. The packer counts the extra bytes in both index files before deciding whether a difference saves space. If the full trial is smaller or ties, it keeps the full trial. The restore command verifies the inputs, writes a temporary file, checks every reconstructed byte against the original digest and renames it into place. Subsequent frame lookups use the original seek table. [Packer and restore code](../../../pictured-landings/qualification/camera_delta.py) · [Failure and cache tests](test_compact.py)

| Original game pair | Full camera files | Compact cameras and index | Cold restore | Verified cache hit |
| --- | ---: | ---: | ---: | ---: |
| [Mac · 100 s · Nov 20](mac-short.json) | 81.5 MB | 47.2 MB | 0.06 s | 0.03 s |
| [Mac · 200 s · Nov 18](mac-walk.json) | 198.1 MB | 142.7 MB | 0.13 s | 0.09 s |
| [Ubuntu · 240 s · Nov 20](ubuntu-short.json) | 192.2 MB | 140.5 MB | 0.73 s | 0.19 s |
| [Ubuntu · 240 s · Nov 19](ubuntu-walk.json) | 244.3 MB | 147.7 MB | 1.16 s | 0.17 s |

I froze the writer and the checks after the Mac tests. On the two independent Ubuntu workers, the cameras and compact indexes totaled **288.2 MB**, down from **436.5 MB**. Including the identical game receipts, the corresponding totals were **308.7 MB** and **457.0 MB**. Each restore timer started after the files were on disk. All eight notebooks reproduced their original scores and **7,792 decisions**. Early, middle and final indexed lookups returned the original JPEG bytes in all eight recordings. [Registered thresholds](registration.md) · [All checks](results.json) · [Independent Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/51953548250)

The first local integration run stopped when the Mac ran out of scratch space. I checked an older 510.9 MB cached archive against its GitHub release, removed that local duplicate, and repeated the test on the same recorded games.

The ordinary paired-game packer now chooses the compact form by default. The November 18 and 20 Mac pairs and November 19 and 20 Ubuntu pairs use it when restored from the publishing checkout. The complete originals remain on their previous releases. The saving applies to the stored or transferred archive. An audit materializes the full trial file in its local working cache. [Published difference files and indexes](https://github.com/lucronn/sdcp/releases/tag/contest-paired-cameras) · [Implementation and measurements](https://github.com/lucronn/sdcp/issues/267)

## Reproduce a download

Use Python 3.12, GitHub CLI, Zstandard with reference-file support, a C compiler and libjpeg. From the public repository, these commands fetch the November 20 Mac pair and replay its two notebooks. Give each replay a fresh work directory. To force the original full downloads, add `--index benchmarks/maze-reserves/short-crossing/archives.json`.

```sh
python3 -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python3 benchmarks/maze-reserves/short-crossing/restore.py mac diagnostic /tmp/camera-assets /tmp/camera-replay
```

The archive command accepts the verified directory produced by the paired practice runner, a pair label and a new output directory. Set `--release` to the release that will contain the new files. It writes a download index with the difference, reference and reconstructed camera identities. Use `--full` to produce the earlier full-file archive.

```sh
python3 benchmarks/maze-reserves/short-crossing/archives.py /path/to/evidence/pair mac-diagnostic /tmp/paired-release --release YOUR_RELEASE_TAG
```
