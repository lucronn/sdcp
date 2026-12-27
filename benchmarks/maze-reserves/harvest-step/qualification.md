# One step sooner in the contest notebook

I selected the [earlier step](selection.json) after it won one of four new practice mazes and tied the other three. On December 5 the player had time for nine more keys. The score rose from **1,519 to 1,650**. [Watch the original comparison](https://lucronn.github.io/sdcp/#replay-4710f9dcf6322846) · [Four new boards](fresh-boards.md) · [Checks I set in advance](https://github.com/lucronn/sdcp/blob/0d137c387c8bcb874c753f315ad4bfe625f98f12/benchmarks/maze-reserves/harvest-step/qualification.md)

## What came back from Kaggle

I saved private version 1 on CPU with Internet disabled and only the competition files attached. Kaggle reformatted the notebook. I compared all 31 cells in order, rebuilt the downloaded bytes from the public notebook and verified the seven compiled libraries. The ordinary save produced one placeholder row. [Upload](serialization.json) · [Private run receipt](hosted.json) · [Cell check](../../submission-output/kaggle-save/check_hosted.py)

I replayed the recorded pictures on my Mac. The earlier step changes eight replies in one old maze. I checked all eight against the commands I recorded **before** the upload.

| Copy tested | Practice requests | Commands matching the candidate |
| --- | ---: | ---: |
| Upload format | 3,338 | 3,338 |
| Download from Kaggle, original games | 19,904 | 19,904 |
| Download from Kaggle, four fresh mazes | 4,796 | 4,796 |

For the four new mazes I used the pictures from the new notebook’s own runs. All **78** times it moved early, the next pictures confirmed the pickup and landing. [Original commands](controls.json) · [Upload check](preflight.json) · [Replay results](delivery.json) · [Verification code](check_delivery.py)

## Four starter games

I ran each game for 30 seconds, keeping the same notebook process through all four. I compared Kaggle's downloaded copies on Mac and rebuilt both releases on Ubuntu. I also checked the new Ubuntu run of the previous release against the one I had on file.

| Host | Matching pictures | Matching commands | Following acknowledgments | Input timeouts |
| --- | ---: | ---: | ---: | ---: |
| Mac | 596 | 596 | 592 | 0 |
| Ubuntu | 596 | 596 | 592 | 0 |

The last reply in each game has no following picture. Scores matched the previous release on each host. I verified 102 organizer files. Both Ubuntu data layouts ran all 31 cells, compiled seven libraries and produced one placeholder row each. [Ubuntu candidate](https://github.com/lucronn/sdcp/actions/runs/52107573690) · [Ubuntu comparison](https://github.com/lucronn/sdcp/actions/runs/52107571771) · [Scores and reply times](entry.json)

## Check the result

Use the [practice environment](README.md#reproduce-the-practice-results). From this directory run

```sh
python -B check_entry.py cache > verified-entry.json
diff -u entry.json verified-entry.json
```

The [checker](check_entry.py) reads local zip files if present and downloads the others. It verifies each archive's size and SHA-256 digest, then checks the original game logs, image hashes, actions, following acknowledgments, scores and save outputs. [Mac](mac-entry-archive.json) · [Ubuntu](ubuntu-earlier-step.json) · [Ubuntu control](ubuntu-previous-entry.json) · [Previous release](../../ring-stacking/brief/README.md)

The frozen package passed **1,039 tests**. I applied the same change to the separate development build. It passed **1,020 tests** before the change and **1,028** in staging and again after installation. [Package](package.json) · [Development builds](development.json) · [Eight new tests](test_harvest_step.py)

I checked the [selected download](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step) against the saved version again. I intercepted the official client request locally before transmission. [Rehearsal](handoff.json) · [Issue 323](https://github.com/lucronn/sdcp/issues/323)
