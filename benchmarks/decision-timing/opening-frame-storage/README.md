# Sixty pictures, fifty files

The contest runner saved 60 JPEGs from the first twelve seconds of each maze. Ten were exact repeats. The new `--link-opening-frames` option kept all 60 frame names and used **18.48% less space** on both Mac and Linux. That fell short of the registered 20% target. [Protocol](https://github.com/lucronn/sdcp/issues/56) · [Measurements](results.json)

| Opening | Allocated before | Allocated after | Pictures kept | Distinct JPEGs |
| --- | ---: | ---: | ---: | ---: |
| Maze, Mac | 24,158,208 B | 19,693,568 B | 60 | 50 |
| Maze, Linux VPS | 24,154,112 B | 19,689,472 B | 60 | 50 |
| Racing, Mac | 577,536 B | 532,480 B | 60 | 59 |
| Racing, Linux VPS | 569,344 B | 528,384 B | 60 | 59 |

The installed notebook played the same 15-second maze and race with ordinary and linked storage on each machine. All eight games delivered all 74 scheduled replies. Within each host's pair, every decision picture and requested move matched. The displayed scores also matched at 4 in the maze and 84 in racing. The organizer supplied no raw score for either game. [Mac organizer files and original JPEGs](mac.tar.xz) · [Linux organizer files and original JPEGs](linux.tar.xz)

## Using the option

```sh
python practice_notebook.py runs/verified-notebooks/current.ipynb runs/linked-opening \
  --official /path/to/generalist-gaming-agent.zip --games blarglike,off_line \
  --minutes .25 --practice-date 2026-07-23 --hash-frames --link-opening-frames
```

After play, the recorder checks each opening file against the JPEG hash it recorded at delivery. It compares candidate duplicates byte for byte before replacing one directory entry with a hard link. Reads from `opening/00004.jpg` still return the delivered JPEG. An in-place edit to a linked file affects its other names. Replace the file by rename when editing one frame independently. Ordinary recordings retain separate writable files. A filesystem that declines hard links keeps the original copies. [Recorder](practice_opening_storage.py) · [Mac integration](mac-runner.patch) · [Linux integration](linux-runner.patch)

The setting reduces the space a completed recording occupies. The runner writes the usual files during the game. It measures allocated file blocks once per inode and records that total in `opening_storage` for each attempt.

After the eight registered games, I added coverage for the second error code macOS can return when a filesystem declines a link. The installed version then completed another six-second maze on each host. All 29 JPEGs per host matched the delivery logs. The full runner suites passed 382 tests on Mac and 317 on the older Linux checkout. [Compatibility change](portable-links.patch) · [Mac run](mac-final.tar.xz) · [Linux run](linux-final.tar.xz) · [Suite results](suites.json)

## Historical recordings

I exercised the recorder on temporary copies of 194 older opening folders, then read every frame back and checked it against the original. Across 10,927 frame names, 1,137 repeats shared a file. The copies used **390.6 MiB less disk**. Each folder was processed separately and the originals stayed in place. Some folders replay the same board or belong to the same study. [Folder measurements](survey-results.json) · [Repeat the survey on the named recordings](survey.py)

## Reproduce the checks

```sh
python -m pip install polars
python -m unittest discover
python check.py > checked.json
diff -u results.json checked.json
```

The public archives include all opening JPEG bytes from the eight main games, the organizer's Parquet outputs on both hosts, the original turn logs and the file identities sampled on each host. The six-second runs used pictures already in those archives, so each final bundle refers to the original bytes by hash. The hosted checks also recreate the opening directories on a fresh filesystem and exercise the recorder there. [Independent verifier](check.py) · [Failure and retry cases](test_practice_opening_storage.py) · [Source digests](builds.json)
