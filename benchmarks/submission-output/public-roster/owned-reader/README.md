# Four games through the organizer's gateway

The same saved notebook ran on an Apple Silicon Mac and an x86 Linux desktop VM. The Mac used the public organizer's default schedule of ten minutes per game. Linux used the same organizer and requested thirty seconds per game. The Linux release command also executed the notebook in both supported save layouts. [Registered test and thresholds](https://github.com/lucronn/sdcp/issues/63) · [Selected player](../../../racing-health/color-planes/owned/candidate.ipynb)

## Results

The Mac played **40 game minutes in 41m 29s** and missed one scheduled reply, in Blarglike. The Linux guest played **two game minutes in 6m 19s**. Each run started one participant and finished without a wall cap, callback exception, refused control, dropped control or automatic game retry.

| Game | Mac replies / scheduled | Linux replies / scheduled |
| --- | ---: | ---: |
| Off Line | 2,999 / 2,999 | 149 / 149 |
| Blarglike | 2,998 / 2,999 | 149 / 149 |
| Cavebots | 2,999 / 2,999 | 149 / 149 |
| Asteroid Capitalist | 2,999 / 2,999 | 149 / 149 |

The Mac applied 5,597 non-skip controls. Linux applied 302. The organizer recorded a null raw score and wrote 0.0 for every named game. Both Linux save layouts wrote the expected single zero placeholder. The full ten-minute-per-game Linux test is still open. [Recomputed results](results.json) · [Mac gateway details](mac/gateway/gga_run_details.json) · [Linux gateway details and saves](linux/) · [Open Linux test](https://github.com/lucronn/sdcp/issues/49)

## Reproduce the checks

From this directory, run the following in a Python environment with Polars. The checker reads the original Parquet files, gateway details, server logs and notebook. It verifies which games ran and how many scheduled turns received an accepted reply. A deliberate skip counts as a reply. The results list those separately from other accepted controls.

```sh
python verify.py
```

To play on Mac, use the Python environment for the [practice runner](../../../racing-health/visible-cap/runner.tar.xz), including its installed Playwright Chromium. Extract the runner archive, then provide the selected notebook, the official competition ZIP and a new output directory. The participant binds a loopback port and shares it with the stock gateway through the SDK's local testing interface.

```sh
python rehearse_local_stock.py path/to/current.ipynb path/to/generalist-gaming-agent.zip new-mac-run \
  --practice-runner path/to/runner/practice_notebook.py
```

On Linux, run the following from the submission-output directory with the organizer dataset unpacked. The gateway gets the game assets. The notebook gets the participant SDK in its isolated working directory. Omit the duration flag and use `--public-roster` to request the full organizer schedule.

```sh
python rehearse.py --roster-minutes 0.5 path/to/current.ipynb path/to/official \
  path/to/venv path/to/playwright-browsers new-linux-run
```
