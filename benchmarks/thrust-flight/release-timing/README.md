# The sixth gate

On the October course I let go of the climb key **0.4 seconds earlier** on the approach to gate six. The plane got 28 pixels lower. In the last picture, its center was still 34 pixels above the opening. Both pilots hit the same gate at **31.2 seconds**. [Watch the side-by-side replay](https://lucronn.github.io/sdcp/#milestone-the-sixth-gate)

| Course | Current pilot | Earlier release | First Game Over, current / trial |
| --- | ---: | ---: | --- |
| September | 8 | 8 | still flying at cutoff / still flying at cutoff |
| October | 5 | 5 | 31.2 s / 31.2 s |
| November | 8 | 8 | still flying at cutoff / still flying at cutoff |

Each number counts gates passed in a single flight. The referee requires three original pictures of the same gate showing the approach, the passage and the clearance. Every flight answered all 224 turns in 45 game seconds. The organizer recorded a score of zero for each practice flight. [All gate witnesses and control differences](results.json) · [Public game and license](../README.md)

The trial let go when the plane was climbing under thrust and a 0.7-second projection put it above the target. The release used 0.3 seconds. Both used the last two pictured positions. Everything else in the notebook stayed the same. October’s first change came at 3.6 seconds on the same picture. Before the sixth gate, the current pilot let go at 26.6 seconds and the trial at 26.2 seconds. In the 800 × 600 pictures at 31.15 seconds, their centers were 62 and 34 pixels above the opening. The independent reader measures the blue fuselage and cyan pillar in half-sized pictures and reports the distances in original screen pixels. [Exact code change](early-release.patch) · [Camera measurements](measure.py)

The trial needed a sixth gate on October and eight each on the other two courses, with both control flights still alive. October stopped at five. I kept the released notebook. The fresh courses and four-game regression were conditional on the first three passing. The trial source passed all 535 existing tests with the notebook’s native helpers built. [Frozen plan](registration.md) · [Notebook hashes](protocol.json) · [Test output](trial-tests.txt) · [Registered comparison](https://github.com/lucronn/sdcp/issues/113)

## Reproduce the comparison

The original three flights are in the [previous evidence release](https://github.com/lucronn/sdcp/releases/tag/thrust-flight-evidence). The three new flights have a separate [camera archive](https://github.com/lucronn/sdcp/releases/tag/thrust-release-timing) with their organizer files, every delivered control and every original picture. The check downloads both archives and the pinned source, rebuilds both notebooks and recomputes the comparison. From the publishing checkout with patch, Zstandard and Python 3.12 available, run

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/thrust-flight/release-timing/check_release.py /tmp/release-timing-check
```

[Archive size and checksum](archive.json) · [Video chapter times](film.json)
