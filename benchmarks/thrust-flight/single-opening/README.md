# Ten pixels below the rim

October’s sixth gate appeared near the bottom of the screen while the plane was crossing the fifth. I tried keeping the plane closer to the middle of the screen whenever only one opening was visible. The release aimed through the middle of that opening. The trial aimed higher at gate one and crashed there. The release cleared five gates. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-1a41cbab1e6e9c7e) · [See the last picture before impact](https://lucronn.github.io/sdcp/#replay-1a41cbab1e6e9c7e?t=9.8)

| October flight | Gates cleared | First Game Over | Highest printed score seen twice | Scheduled replies |
| --- | ---: | ---: | ---: | ---: |
| Released pilot | 5 | 31.20 s | 77 | 224 / 224 |
| Field-center trial | 0 | 10.95 s | 26 | 224 / 224 |

Both players saw the same picture at **6.8 seconds**. The trial aimed 42 screen pixels higher and pressed W to climb. The released pilot left W up. At **10.90 seconds**, the trial’s center was 10 pixels below the upper rim. The released plane had 24 pixels of clearance at the same instant. One camera frame later the trial showed Game Over. The scorer measures the visible fuselage center and pillar separately. The game awards points while the plane is flying, so even a flight with zero cleared gates can have a printed score. The organizer supplied no raw score and saved 0.0 for both practice runs. [Target heights and first replies](targets.json) · [Camera witnesses and scores](results.json)

The released notebook repeated all 224 controls and 896 pictures from its [earlier October flight](../). Each new run used a separate browser, saw 896 camera pictures at 20 Hz and reached the 45-second limit. The trial needed six gates to earn the next four course comparisons. I kept the released notebook. [Decision](selection.json) · [Registered test](https://github.com/lucronn/sdcp/issues/117) · [Exact code and test change](field-center.patch) · [536 source tests](trial-tests.txt)

Both pilots finished on a screen that said “Press Space to retry.” The trial had 170 more decisions after Game Over and sent zero Space requests. The released player had 69 and also sent zero. [Last seconds of the full trial](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-trial-flight.mp4#t=40)

[Full released flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-released-flight.mp4) · [Full trial flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-trial-flight.mp4) · [Original JPEGs, controls, organizer JSON and Parquet](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-flights.tar.zst) · [Archive checksum](archive.json) · [Video checksums and decoded samples](recordings.json)

## Reproduce the two flights

The release contains the frozen [trial notebook](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/field-center-trial.ipynb). Its parent and practice source are in the [selected contest release](https://github.com/lucronn/sdcp/releases/tag/serial-cave-mining). The public check downloads both notebooks, rebuilds each from source, reads every original picture, and verifies samples from the full-speed movies. With FFmpeg, Zstandard, patch and Python 3.12 installed, run this in the public checkout.

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with numpy==2.5.5 --with polars==2.2.0 python benchmarks/thrust-flight/single-opening/check_release.py /tmp/single-opening-flight
```

Sky Runner by Abolfazl Arzandi was played as an external game through the contest’s public practice gateway. [Game and license](../#what-the-player-sees) · [Frozen inputs](protocol.json) · [Reproduction workflow](https://github.com/lucronn/sdcp/actions/workflows/thrust-flight.yml)
