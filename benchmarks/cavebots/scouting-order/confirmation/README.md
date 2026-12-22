# One game at a time in the mine

The released player missed two turns when two maps ran concurrently in the earlier comparison. I gave each player the Mac to itself, ran August in reverse player order, and then played both on a previously untested July map. The notebooks and organizer files were frozen before play. [Registered thresholds](https://github.com/lucronn/sdcp/issues/116) · [First comparison](../#the-ten-minute-games) · [Start and finish times](schedule.jsonl)

In ten minutes on August’s map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 72 and bought 3. On July’s map the trial dug 19 blocks to the release’s 16. Each bought 3 buildings. The four new games answered every scheduled turn. I released the scouting change. [Watch the side-by-side](https://lucronn.github.io/sdcp/#replay-6b04616037943898) · [Check the two earlier gaps on the new clock](https://lucronn.github.io/sdcp/#replay-6b04616037943898?t=13) · [See the final counts](https://lucronn.github.io/sdcp/#replay-6b04616037943898?t=29.5)

| Map and player | Blocks dug | Paid buildings | Longest continuous battle shown | Scheduled replies | Camera pictures |
| --- | ---: | ---: | ---: | ---: | ---: |
| August released | 72 | 3 | 599.0 s | 2,999 / 2,999 | 11,996 |
| August trial | 94 | 10 | 599.0 s | 2,999 / 2,999 | 11,996 |
| July released | 16 | 3 | 89.0 s | 449 / 449 | 1,796 |
| July trial | 19 | 3 | 89.0 s | 449 / 449 | 1,796 |

The two players stayed in battle for the same time on each map (599 seconds in August and 89 in July). I also rechecked the earlier November game. Both players dug 104 blocks and paid for 15 buildings. Cavebots measures survival. The organizer supplied no raw score and wrote zero in all four practice score rows. Digs and purchases are visible progress measures. [Scores and delivery by frame](results.json) · [Selection](selection.json)

Each pair saw the same opening picture. The new August openings matched the earlier run. The July opening showed 8 stable rocks of a different type from August and 12 from November. I counted a purchase only when the on-screen balance fell by the posted price.

The packaged notebook repeated all 449 controls and 1,796 original camera pictures in the August 90-second game. In each of the other three stock games, all 149 controls and decision pictures matched, and the scores were identical. Both the packaged and installed source passed 536 tests. [Packaged repeat](repeat.json) · [Four stock games](stock.json) · [Source test log](packaged-tests.txt)

Full-speed recordings at 20 frames per second. [August released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-august-released.mp4) · [August trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-august-trial.mp4) · [July released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-july-released.mp4) · [July trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-july-trial.mp4)

Original camera JPEGs, controls, input acknowledgments, organizer JSON and Parquet. [August released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/aug-released.tar.zst) · [August trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/aug-trial.tar.zst) · [July released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/july-released.tar.zst) · [July trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/july-trial.tar.zst) · [Archive sizes and checksums](archives.json) · [Video checksums and decoded samples](recordings.json)

[Notebook tested here](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/sdcp-contest.ipynb) · [Matching practice source](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/practice-source.tar.gz) · [Current selected notebook](https://github.com/lucronn/sdcp/releases/latest/download/sdcp-contest.ipynb)

## Reproduce the comparison

With FFmpeg, Zstandard, patch and Python 3.12 installed, run the following in the public checkout. The verifier downloads the two frozen notebooks and source packets, rebuilds each notebook, checks the archived games and decodes samples of every full recording. [Hosted replay job](https://github.com/lucronn/sdcp/actions/workflows/serial-mining.yml)

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/cavebots/scouting-order/confirmation/check_release.py /tmp/serial-cave-mining
```
