# Qualifying the first scored notebook entry

Kaggle completed version **1** of the selected notebook, returned **27 code cells**, and compiled **7 native helpers**. The authenticated check downloaded the version again and verified it against the public release. The official Kaggle client serialized a notebook submission naming that version and its hosted output file. The submission endpoint was intercepted before sending. [Account-redacted handoff](handoff.json) · [Selected release](https://github.com/lucronn/sdcp/releases/tag/fifteen-kaggle-package) · [Competition](https://www.kaggle.com/competitions/generalist-gaming-agent)

## Ten-minute practice

The notebook downloaded from Kaggle played one ten-minute session per public game. The four games ran concurrently in Chromium on an Apple M4 with a fixed practice date. The player delivered **11,996 decisions** and missed zero scheduled decision intervals. The gateway recorded zero callback errors, rejected actions, dropped inputs or input timeouts. For each of the 11,992 decisions with a following observation, that observation confirmed delivery.

| Game | Time played | Decisions | 95th-percentile local reply | Pictured practice result |
|---|---:|---:|---:|---|
| Off Line | 600 s | 2,999 | 20.0 ms | 3,531 points |
| Blarglike | 600 s | 2,999 | 29.0 ms | 4,266 points |
| Cavebots | 600 s | 2,999 | 15.6 ms | At least 599 seconds |
| Asteroid Capitalist | 600 s | 2,999 | 15.6 ms | 10,550 dollars |

Off Line and Blarglike show their highest confirmed on-screen scores. Cavebots displayed the battle HUD continuously from 0.8 to 599.8 seconds. Asteroid Capitalist earned the reported total across five lives. The audit checked the game pictures supporting those readings, including the final balance between two decisions. The public gateway has no score reader for these games and wrote 0.0 into all four output files. An official score requires Kaggle to rerun the notebook on its evaluation games. [Practice scorecard](practice.json) · [Game pictures, decisions and gateway outputs](records/)

All 596 opening pictures and their controls matched the archived 30-second trials. Seven files downloaded from Kaggle, including the registry, inference server, gateway and scoring rules, matched the copies used in practice. All 102 local files matched their recorded hashes. Kaggle's asset manifest also confirmed all 62 game assets. [Organizer hashes](organizer.json)

## Reproduce

Run these commands in this directory with Python 3.12. The first two checks use public records and need no Kaggle credentials.

```sh
uv run --no-project --with kaggle==2.2.6 --with pyarrow --with polars python -m unittest test_qualify
gh release download fifteen-kaggle-package -R lucronn/sdcp -p mac-returned-stock.tar.gz
uv run --no-project --with pyarrow python practice_report.py records mac-returned-stock.tar.gz --check practice.json
```

For the live handoff, use the staging directory that contains the selected notebook and its private kernel-metadata.json. The command checks the signed-in account, the current selected release, versioned notebook, output, and available submission allowance. Adding `--print-command` displays the account-specific CLI invocation for manual review.

```sh
uv run --no-project --with kaggle==2.2.6 --with pyarrow --with polars python qualify.py /path/to/private/bundle
uv run --no-project --with kaggle==2.2.6 python organizer.py /path/to/public/kit
```

To repeat play, unpack the selected release's practice-source.tar.gz into an observer directory and apply the [observer differences](observer.patch.gz) there with `gzip -dc /path/to/observer.patch.gz | patch -p1`. The [54 source hashes](observer.json) identify the practice collector. The player comes from Kaggle's downloaded returned.ipynb, which can also be reconstructed by the [previous release checker](../kaggle-save/packed-native/reproduce.py). Run the observer's practice_notebook.py once per game using `returned.ipynb OUTPUT --official KIT --game GAME --minutes 10 --practice-date 2026-07-23 --reuse-tool-catalog --hash-frames`. [Tracked verification](https://github.com/lucronn/sdcp/issues/285)
