# The four-game clock on two Linux machines

I ran the released notebook through four ten-minute games on each of two Linux machines. **1 of four games** met every timing and input requirement on x86-64 and **1 of four** on ARM64.

x86-64 applied 8,616 of the 11,996 scheduled replies. ARM64 applied 9,456 of the 11,996 scheduled replies.

| Linux machine | Game | Game seconds / 600 | Replies / 2,999 | Pictures / 12,000 | Real seconds per game minute |
| --- | --- | ---: | ---: | ---: | ---: |
| x86-64 | Off Line | 600 | 2,999 | 12,000 | 60.0 |
| x86-64 | Blarglike | 342 | 1,708 | 6,839 | 138.8 |
| x86-64 | Cavebots | 376.85 | 1,883 | 7,537 | 126.0 |
| x86-64 | Asteroid Capitalist | 405.45 | 2,026 | 8,109 | 117.4 |
| ARM64 | Off Line | 600 | 2,999 | 12,000 | 60.0 |
| ARM64 | Blarglike | 420.65 | 2,102 | 8,412 | 113.3 |
| ARM64 | Cavebots | 469.3 | 2,345 | 9,385 | 101.3 |
| ARM64 | Asteroid Capitalist | 402.25 | 2,010 | 8,045 | 118.4 |

The organizer returned no game score in any of the eight runs and wrote 0.0 in every output row. The table measures delivery and timing.

Every game needed 600 seconds of game time, all 12,000 pictures and at least 99% of its 2,999 replies. The test also required clean input delivery, no game retry and one healthy participant. Each machine ran both normal notebook saves and wrote the expected placeholder in both.

## Run details

- **x86-64 · Blarglike**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.
- **x86-64 · Cavebots**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.
- **x86-64 · Asteroid Capitalist**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.
- **ARM64 · Blarglike**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.
- **ARM64 · Cavebots**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.
- **ARM64 · Asteroid Capitalist**. Duration differs from registry. wall cap reached or unverified. fewer than 99% of scheduled decisions have an applied reply. organizer did not draw every scheduled frame.

![Real time per game minute for the earlier and current runs](clocks.png)

The chart uses the organizer’s episode time, excluding loading. The earlier six-core Debian guest ended Asteroid Capitalist at 578.7 game seconds. The host and notebook both changed between studies, so the chart compares those specific runs. [Earlier host, clocks and CPU samples](../../../racing-health/car-ink-bounds/stock-linux/)

## Reproduce the scorecards

Use Python 3.12 with Polars 2.2.0 from this directory. The checker verifies each original archive, reads the organizer’s Parquet and per-game JSON, and compares the reconstructed measurements with the hosted and published scorecards.

```sh
python verify_archives.py
```

[x86-64 scorecard](x86_64/summary.json) · [x86-64 originals](x86_64/originals.tar.gz) · [ARM64 scorecard](aarch64/summary.json) · [ARM64 originals](aarch64/originals.tar.gz) · [Archive checksums](archives.json)

[Test registered before play](https://github.com/lucronn/sdcp/issues/94#issuecomment-7929963608) · [Original hosted run](https://github.com/lucronn/sdcp/actions/runs/50923478221) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/moving-card-prints)
