# What the zero in a practice score means

The car reached **167 points** on the racing screen. Its score file said **0.0**. The public game kit leaves out the score readers. Its gateway records a missing reading as zero. The practice report now preserves the zero and says whether the gateway had a reading. [Original race picture](records/mac-practice/race-peak.jpg) · [Race receipt](records/mac-practice/practice.json) · [Organizer’s public kit](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

| Where the file came from | What was in it | What happened |
| --- | --- | --- |
| Ordinary notebook save on Linux | `placeholder`, 0.0 | The agent loaded. Saving wrote the file Kaggle looks for when a version is selected. Both supported data layouts worked. |
| Public Linux gateway | `off_line`, 0.0 | The agent made 149 decisions in 30 game seconds with zero dropped or refused actions. The game returned no score reading. |
| Four earlier public games | Four named zeroes | All four games ran and made 596 decisions in total. Each game returned no score reading. |

I ran all 11 code cells of the selected notebook in separate Linux working directories. The participant had the public API packages. The gateway had the public game assets and its own headless browser. They shared an isolated loopback network. The stock gateway finished the race with all six native helpers available and again with the notebook’s Python fallback. This checked the two code paths locally. A leaderboard score still requires a hosted Kaggle rerun. [Stock gateway receipt](records/gateway/gga_run_details.json) · [Notebook identity and helper list](records/participant/entry.json) · [Archived four-game receipt](records/previous-circuit/gga_run_details.json)

Run the following commands with Python and Polars from this directory. The first checks all published files. The second interprets an individual file using its sibling gateway details, when available.

```sh
python check.py
python submission_output.py records/mac-practice/submission.parquet
python -m unittest discover -s . -p test_submission_output.py
```

A named row by itself has an unverified reading. A completed game that returned a numeric zero has a measured reading. The tests exercise that case alongside unavailable readings, errors and contradictory files. The original Parquet files are kept byte for byte. [Computed results](results.json) · [Linux rehearsal script](rehearse.py) · [Issue #16](https://github.com/lucronn/sdcp/issues/16)
