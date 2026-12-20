# Which orange pixels change a racing decision?

At 16.2 seconds in an Off Line recording, the racer was about to steer right. I hid the orange spray touching the car and replayed the decision. The move stayed the same. Hiding the single orange square just up the road moved the right turn from the fourth frame to the first, **0.15 seconds earlier**. Both experiments used the same picture and the same already-queued keys.

![Recorded race and enlarged collision area, with the obstacle that changed the right turn marked in blue](collision.png)

The trial checked whether orange near the car had moved with the track. Two other road landmarks had to agree on the displacement. It kept orange where the earlier view was blocked or the motion was ambiguous. Across 449 recorded decisions it filtered **1,319 pixels** in 20 pictures. I checked every position the car could reach in those 20 plans. All **165,108** position-and-time checks gave the same collision answer. [Trial code](orange.patch) · [Exhaustive picture check](geometry.json).

I also hid one visible upstream obstacle at a time and ran the installed player again. Across 423 pictures, 64 of 1,056 edits changed a steering request, on 57 different pictures. The illustration shows one of these cases. A square can appear in several successive pictures. These are offline steering comparisons. [All changed requests and coordinates](upstream-control.json).

## Fresh races

| 90-second organizer practice | Installed | Motion filter | Decisions, installed / trial |
| --- | ---: | ---: | ---: |
| Mac | 527 | 527 | 449 / 449 |
| Linux VM | 524 | 526 | 448 / 449 |

The two Mac races matched on every decision picture and request. The Linux installed run missed the 0.4-second update and showed its first racing picture one update later. Its 448 pictures and requests matched the trial’s first 448 in order. Both showed 524 on the last matched picture. The trial had one more picture, showing 526. Replaying each Linux recording with the other notebook reproduced every request.

Both players finished eight freshly generated courses with **6,536 points** each. Both recorded 282 obstacle contacts and 122 pickups. The registered selection required a combined gain of at least three displayed points and clean delivery in every race. I kept the installed player on Mac and Linux. The organizer supplied a null practice score in all four runs. The table uses counters read from the recorded pictures. [Original races](races.tar.xz) · [Course logs](courses/) · [Registration and result](https://github.com/lucronn/sdcp/issues/60).

## Reproduce the result

Run these commands here with Python, a C compiler, NumPy, Pillow and Polars. The verifier rebuilds both frozen players, reads the scores from the actual pictures, checks the geometry against the earlier public recording and replays the course logs.

```sh
python check_trial.py > /tmp/orange-motion.json
diff -u results.json /tmp/orange-motion.json
```

Add `--sdk /path/to/organizer` to repeat the original control requests and the upstream-obstacle comparison. Add `--exact-fixture-jpegs` to compare all 3,600 generated JPEGs with their recorded hashes using a matching imaging stack. Use `--figure` to regenerate the illustration. Each host passed all 382 project tests. [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt) · [Notebook identities](builds.json) · [Full results](results.json).
