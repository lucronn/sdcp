# Four games with one notebook

One notebook played **40 game minutes** across four games on the Mac. The organizer applied **11,996 of 11,996 scheduled replies**. Every scheduled turn received a reply. Passed the criteria registered before launch. [Registered criteria](https://github.com/lucronn/sdcp/issues/88) · [Notebook release](https://github.com/lucronn/sdcp/releases/tag/maze-last-return)

| Game | Game seconds | Replies / scheduled | Missed | Deliberate skips | Raw score | Score file |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off Line | 600 | 2,999 / 2,999 | 0 | 2,422 | unavailable | 0.0 |
| Blarglike | 600 | 2,999 / 2,999 | 0 | 1,253 | unavailable | 0.0 |
| Cavebots | 600 | 2,999 / 2,999 | 0 | 2,723 | unavailable | 0.0 |
| Asteroid Capitalist | 600 | 2,999 / 2,999 | 0 | 0 | unavailable | 0.0 |

5,598 replies sent controls and 6,398 deliberately skipped a turn. The participant loaded once. The gateway recorded zero callback exceptions, rejected or dropped inputs, action errors, wall cutoffs and automatic game retries. The gateway took 41.1 wall-clock minutes.

The public kit returned no raw score in any game and wrote four zeroes to its score file. [Original score file](mac/gateway/submission.parquet) · [Gateway details](mac/gateway/gga_run_details.json) · [All counts](results.json)

## Reproduce the result

From this directory, use Python 3.12 or later with Polars installed. The verifier rebuilds the released notebook, checks the player and organizer identities, then reads the participant log, gateway logs and each Parquet row.

```sh
python verify_release.py > /tmp/sdcp-stock-release.json
diff -u results.json /tmp/sdcp-stock-release.json
```

[Released source](../../../maze-last-return/practice-source.tar.gz) · [Organizer launcher](../owned-reader/rehearse_local_stock.py) · [Earlier stock run](../owned-reader/)
