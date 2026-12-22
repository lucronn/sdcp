# Another gate after Game Over

Both pilots cleared five gates and crashed at the sixth. The previous pilot stayed on Game Over. The trial waited for the retry prompt to stay readable, pressed Space and cleared a gate on its second flight. I released the delayed retry. [Watch the side-by-side](https://lucronn.github.io/sdcp/#replay-ce6c127f905e912b) · [The gate on the second flight](https://lucronn.github.io/sdcp/#replay-ce6c127f905e912b?t=16.7)

| Course | Previous gates by flight | Trial gates by flight | Identical pictures through first loss or finish |
| --- | --- | --- | ---: |
| September | 8 | 8 | 896 / 896 |
| October | 5 | 5, then 1 | 624 / 624 |
| November | 8 | 8 | 896 / 896 |
| December | 8 | 8 | 896 / 896 |

The table counts photographed gate passages within each individual life. On the October course the organizer acknowledged the later Space press 2.25 seconds after the crash. The score reset from 77 to 0, then rose to 28. The plane cleared its next gate at 44.30 seconds. The earlier retry had landed 0.25 seconds after impact, leaving 268 pictures of Game Over.

On the September, November and December courses, the trial repeated all 224 controls and all 896 pictures from each original run. The three additional pairs were played one game at a time using the registered notebooks and seeds. [Paired course scorecards](results.json) · [Registration](https://github.com/lucronn/sdcp/issues/119) · [Earlier controlled comparison](../)

The packaged notebook repeated all 224 October controls and 896 original pictures. On the four stock games, it matched all 596 control decisions and decision pictures and all four pictured scores. The source archive and the installed player each passed 540 tests. [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/sdcp-contest.ipynb) · [Rebuild from source](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/practice-source.tar.gz) · [Packaged repeat](repeat.json) · [Stock games](stock.json)

[September complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/september-flight.mp4) · [November complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/november-flight.mp4) · [December complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/december-flight.mp4) · [Both original October runs](../) · [All new qualification records, JPEGs, inputs and Parquet](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/retry-qualification-flights.tar.zst) · [Archive checksum](archive.json)

On the October course the organizer recorded a 95th-percentile reply time of **7.11 ms** for the previous pilot and **21 ms** for the trial through the crash. The organizer scheduled one reply every 200 ms. These are measured relay times on this Mac. The scorecards include the median, 95th percentile and slowest response on each course.

These are runs of the external Sky Runner game through the organizer’s public practice gateway. Its saved normalized scores were 0.0 and the organizer supplied no raw game scores. The gates and displayed scores come from the camera. [External game and license](../../#what-the-player-sees)

## Reproduce the qualification

The verifier reads the downloaded notebooks and original camera archives. Run it in the public checkout with FFmpeg, Zstandard, patch and Python 3.12 installed.

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with numpy==2.5.5 --with polars==2.2.0 python benchmarks/thrust-flight/retry-keys/qualification/verify_qualified.py /tmp/delayed-flight-retry
```
