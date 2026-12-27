# The notebook Kaggle sent back

I selected [first-shift-wait](selection.json) after the player cleared **29 rows** on three fresh boards. The previous selection cleared 21. A single extra Left used to send the piece past its target. Waiting one turn fixed it on all three boards. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-32733473fec20768) · [See the original games](README.md) · [Checks I set before the save](https://github.com/lucronn/sdcp/blob/139149aba41417e3fed5ef0f56b54bb98dd6fc5c/benchmarks/falling-blocks/first-shift/qualification.md)

## Did the saved copy play the same way?

I saved version 1 privately on Kaggle with CPU, Internet off and the competition files attached. The service reformatted the notebook. I rebuilt the 953,618 bytes it returned from the public download and compared all 31 cells in order. I checked the same version again after a status request timed out. The seven native libraries compiled. The ordinary save produced a single placeholder row. [Upload format](serialization.json) · [Kaggle result](hosted.json)

The old release checker read the 24 Python files written as plain text. Five others arrive compressed. I added a check for all 29 files. Changing any of the five in a test copy made the check fail. [File and game checks](verify_player.py) · [Delivery report](delivery.json)

| Recordings | Matching decisions from Kaggle’s copy |
| --- | ---: |
| Racing and starter games | 15,442 / 15,442 |
| Mixed games | 3,338 / 3,338 |
| Game instructions | 1,124 / 1,124 |
| Four falling-block boards | 3,596 / 3,596 |
| **Total** | **23,500 / 23,500** |

I replayed the first 19,904 requests through the organizer’s prediction interface using both the upload format and the returned notebook. For each falling-block game I fed the recorded pictures, controls, timing and command receipts to the full player. I compared its decisions to the ones it made during that game. [Prior requests](regression.json) · [Four board recordings](controls.json) · [Replay checker](check_delivery.py)

## Fresh starter games

I ran the four starter games for 30 seconds apiece on each host. On Mac I used the notebook downloaded from Kaggle. On Ubuntu I used the public download. Each player matched the previous selection’s scores on the same host.

| Host | Matching pictures | Matching commands | Following acknowledgments | Input timeouts |
| --- | ---: | ---: | ---: | ---: |
| Mac | 596 | 596 | 592 | 0 |
| Ubuntu | 596 | 596 | 592 | 0 |

Each game ends before the last command gets a following picture. I also checked the fresh Ubuntu control against its retained run. The first control download returned HTTP 503 before play. The retry on the same revision matched all 596 earlier decisions. Both Ubuntu save layouts used all 31 cells and verified seven libraries. [Mac scores and clocks](entry.json) · [Mac archive](mac-entry-archive.json) · [Ubuntu results](ubuntu.json) · [Ubuntu archives](ubuntu-records.json)

The release package passed 1,067 tests. The separate development build passed 1,028 tests before the change, then 1,056 in staging and 1,056 after installation. Only the falling-block cell changed in that build. The installed development player also matched all 3,596 recorded board decisions. [Development identities](development.json)

## Selected download and submission rehearsal

I checked that the [selected download](https://github.com/lucronn/sdcp/releases/download/first-shift-wait/sdcp-contest.ipynb) and the local practice entry contain the same 1,092,461 bytes. I fetched Kaggle version 1 again. The official client prepared a request for `submission.parquet` from that version. I intercepted the request locally, so the rehearsal used zero ranked submissions. [Rehearsal](handoff.json) · [Client check](../../submission-output/first-ranked-entry/qualify.py) · [Issue 335](https://github.com/lucronn/sdcp/issues/335)

## Reproduce the checks

Use the [practice environment and archives](README.md#replay-the-measurements) and run these commands from this directory. The circuit check downloads and verifies the original records when the files are absent locally.

```sh
python -B check_circuits.py --check
python -B check_linux.py --check
```

For each notebook copy, run the [three replay commands](README.md#replay-the-measurements) with its own results folder. Use the SHA-256 of that copy in the `notebook` field of the setup check’s package file. Pass `--receipt serialization.json` to `regression.py` for the [upload](../../submission-output/kaggle-save/check_upload.py) and `--receipt hosted.json` for the [returned notebook](../../maze-reserves/visible-charge/last-point/kaggle/records.py). Use the participant directory from the returned notebook’s practice run.

```sh
python -B check_delivery.py "$RELEASE" "$RETURNED" "$PARTICIPANT" "$READER" "$KIT" "$UPLOAD_RESULTS" "$RETURNED_RESULTS" --check
```
