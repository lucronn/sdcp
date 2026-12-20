# Choosing a different practice board

The falling-block runner played seed `1417771198` on three different calendar dates. The date sets the browser clock. For games that use the organizer's seeded randomness, the game ID and seed salt determine the board.

The ordinary practice command now accepts `--practice-seed-salt`. It passes the value to the local organizer gateway for that run and records the chosen salt beside the numeric seed in `practice.json`. The same option works on a full circuit. Omitting it preserves the existing seed configuration. [Runner change and regression test](practice-seed.patch)

```sh
python practice_notebook.py candidate.ipynb output \
  --official /path/to/practice-kit --game field_turns --minutes 0.1 \
  --practice-date 2026-12-26 --practice-seed-salt sdcp-practice-cli-b \
  --hash-frames --reuse-tool-catalog
```

The check runs the same installed contestant three times on each host, keeping the game, date and controls fixed. It uses one salt twice and a second salt once, compares every delivered decision picture, and checks the organizer's seed, Parquet row and input counts. [Verification code](check_seeds.py)

On each host, repeating salt A reproduced all 29 decision pictures. Salt B first changed frame 4 on Mac and 4 on Linux. The two organizer seeds were 3510122808 and 1827821046. The regular runner passed 375 tests on the Mac checkout and 310 on the older editable Linux checkout. [Six games and their picture checks](results.json) · [Runner source digests](runner-builds.json)
