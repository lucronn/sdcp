# The same maze in two Linux displays

On x86-64, the same 30-second maze took **72 seconds headless and 51 seconds in a virtual display**. Running them in reverse order gave the same 29% saving. On ARM64 both modes took about 58 seconds. [Watch the synchronized replay](https://lucronn.github.io/sdcp/#milestone-the-same-maze-in-two-linux-displays)

| Linux host | Pair | Headless | Virtual display | Matching controls | Identical camera pictures | Visible best, headless / window |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| x86-64 | 1 | 72.1 s | 51.0 s | 149 / 149 | 2 / 596 | 20 / 20 |
| x86-64 | 2 | 71.5 s | 50.7 s | 149 / 149 | 2 / 596 | 20 / 20 |
| ARM64 | 1 | 57.3 s | 57.9 s | 149 / 149 | 2 / 596 | 20 / 20 |
| ARM64 | 2 | 57.7 s | 58.0 s | 149 / 149 | 2 / 596 | 20 / 20 |

All eight games drew 600 frames and reached a visible score of 20. Each pair made the same 149 moves. Neither host met the 40-second target for a ten-minute run. The ordinary practice command repeated the x86-64 result on a fresh worker, taking **48.7 seconds** in a window versus **71.5** headless. [Download the updated runner](https://github.com/lucronn/sdcp/releases/download/maze-display-evidence/windowed-practice-source.tar.gz)

The headless runs used Chromium’s headless shell. The windowed runs used the regular Chromium binary on a fresh Xvfb virtual display. Both came from the same Playwright release. Each host ran headless, windowed, windowed, headless. Each game got a fresh browser and a fresh participant, the same Blarglike seed, and the same released notebook. The organizer’s episode clock excludes loading. The film aligns each first decision picture at zero and advances both sides using their measured real-time request timestamps.

| Host | Mode | Chromium | Renderer reported by the organizer |
| --- | --- | --- | --- |
| x86-64 | Headless | 148.0.7778.96 | ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver-5.0.0) |
| x86-64 | Virtual display | 148.0.7778.96 | ANGLE (Mesa, llvmpipe (LLVM 20.1.2 256 bits), OpenGL 4.5 (Core Profile) Mesa 25.2.8-0ubuntu0.24.04.5) |
| ARM64 | Headless | 148.0.7778.0 | ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (LLVM 10.0.0) (0x0000C0DE)), SwiftShader driver-5.0.0) |
| ARM64 | Virtual display | 148.0.7778.0 | ANGLE (Mesa, llvmpipe (LLVM 20.1.2 128 bits), OpenGL 4.5 (Core Profile) Mesa 25.2.8-0ubuntu0.24.04.5) |

Only two of 596 delivered pictures in each pair matched byte for byte. After decoding the JPEGs, 0.28% of the pixels differed by at least 16 levels in any color channel. The visible maze counters agreed on all 134 decision pictures where both could be read. [Pixel counts and HUD readings](pictures.json)

A short pair needed 600 drawn frames in each game, 149 clean decisions, identical controls and held states, and the same observed best score. The verifier checks every original camera JPEG. The table reports how many of the 596 pictures delivered to each notebook matched byte for byte. A ten-minute confirmation required at least 10% shorter episodes in both orders and both windowed runs at or under 40 real seconds. These host settings belong to the public practice runner. [Registered criteria](https://github.com/lucronn/sdcp/issues/94#issuecomment-7936790539) · [Full results](results.json) · [Native jobs](https://github.com/lucronn/sdcp/actions/runs/50970591047)

The organizer supplied no raw score and saved 0.0 for each of the ten runs. The visible 20 points came from the maze’s printed floor and nutrients counters.

## Run the practice command in a window

The regular practice command uses the headless shell by default. I added the optional `--headed` switch for a Chromium window. On a fresh native x86-64 host, the two ordinary commands took **71.5 seconds headless and 48.7 seconds in Xvfb**. Both drew all 600 frames, made the same 149 moves and showed 20 points. The selected notebook rebuilds byte for byte from the updated practice source. [Two ordinary command receipts](practice/records/results.json) · [Hosted command test](https://github.com/lucronn/sdcp/actions/runs/50971807451) · [Source package and notebook hashes](practice/package.json)

Download and unpack the [updated runner](https://github.com/lucronn/sdcp/releases/download/maze-display-evidence/windowed-practice-source.tar.gz). Install the [pinned Python environment](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), both Playwright Chromium binaries, Xvfb and xauth. Run from the unpacked directory with the competition ZIP and a fresh output directory.

```sh
python -m playwright install chromium
python build_submission.py sdcp-contest.ipynb
xvfb-run -a python practice_notebook.py sdcp-contest.ipynb ./maze-practice --official /path/to/generalist-gaming-agent.zip --game blarglike --minutes .5 --practice-date 2026-07-23 --practice-seed-salt maze-clock-a --headed
```

## Reproduce the measurements

The evidence release has the original organizer JSON, Parquet score rows, every delivered camera picture, the notebook callback clocks and each requested control on both machines. The verifier downloads both archives and the parent source and notebook, rebuilds the notebook, checks the pictures and reconstructs the comparisons.

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/maze-control-clock/display/verify_release.py /tmp/maze-display-check
```

[Original archive downloads](https://github.com/lucronn/sdcp/releases/tag/maze-display-evidence) · [File sizes and checksums](archives.json) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/thrust-flight-evidence) · [Ten-minute Linux rehearsal](../../submission-output/public-roster/hosted-linux/) · [Earlier fixed-control experiment](../)
