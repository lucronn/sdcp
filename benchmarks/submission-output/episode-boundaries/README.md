# Does the player carry mistakes into the next game?

The contest starts one player and keeps it alive across 32 games. I replayed 32 short practice episodes in that setup, then reversed their order. Each episode got the same pictures, input receipts, queued controls and times as a fresh copy of the same privately saved notebook. On Mac and on Ubuntu every action matched the fresh copy. The cameras cover eight titles, with repeated episodes and some different control layouts. [Frozen schedule](schedule.json) · [Registered checks](registration.md) · [Organizer protocol](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

| Test on each host | Requests | Same action as a fresh copy | Same action as the original live recording |
| --- | ---: | ---: | ---: |
| Registered order | 6,418 | 6,418 | 6,239 |
| Reverse order | 6,418 | 6,418 | 6,239 |

All 64 opening actions matched the fresh copy. An older version provided a test of the comparison itself. At 2.4 seconds on the wrong-label Pong court the older player requested W and the released one requested Up. They differed on 169 of the 299 decisions. [Mac results](mac.json) · [Ubuntu results](ubuntu.json) · [Native Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51698276182)

The original live recordings used a stronger experimental Simon reader. On its pictures the release skipped 149 of 149 decisions in both modes. The original player clicked 28 times on Easy and 41 times on Hard. Repeating those cameras in the 32-episode sequence accounts for all 179 differences from live play in either order. The participant kept its behavior across restarts. Its menu reader was missing. [Memory integration and fresh games](https://github.com/lucronn/sdcp/issues/224)

## Reproduce

Download the ledger archives beside this page. Extract each into a separate directory and run `python verify_ledgers.py DIRECTORY`. It recomputes the numbers above from every request identity, live action and actual participant reply. [Mac ledgers](ledgers-mac.tar.gz) · [Ubuntu ledgers](ledgers-ubuntu.tar.gz) · [Archive hashes](archives.json)

For a full server replay on Linux, install the [pinned environment](../public-roster/owned-reader/arm-linux/requirements.txt) plus libjpeg development headers and a C compiler. Run `python public_run.py NEW_DIRECTORY` from this directory. It verifies the 102-file public kit, rebuilds the pinned release and checks that its compact notebook bytes match the actual copy returned by Kaggle. It then restores the original public game archives, starts the notebook servers and compares every original request and response. Existing public game archives can be supplied with `--assets DIRECTORY`. [Linux workflow](../../../.github/workflows/contest-episode-boundaries.yml) · [Camera reader and boundary test](rehearse.py)

The account owner can also use a verified hosted save to prepare the real code-entry request. Run `prepare_entry.py UPLOAD VERIFIED_SAVE NEW_PLAN.json` using the Kaggle CLI Python package 2.2.6, PyArrow and Polars. The upload and save directories come from the [private-save verification](../kaggle-save/). The command checks the currently selected release and the recorded Parquet file, then writes the serialized notebook/version submission fields and CLI arguments locally. Kaggle scores an entry only when its submission command is actually sent.
