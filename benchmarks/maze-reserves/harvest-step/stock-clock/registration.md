# Does the full rehearsal use all seven libraries?

The selected [notebook](../selection.json) includes a C++17 search helper for the sliding puzzle. The [notebook Kaggle returned](../hosted.json) built it. The earlier full Linux rehearsal requested only a C compiler and expected six libraries. The notebook can fall back to Python when compilation fails.

I added the C++ compiler to the Debian image. Before the workers start, I verify the download and read the required libraries from the notebook’s build cell. Both save layouts and the player must report exactly that list. Each player binary must have the right architecture. The two older archive pairs still reproduce their original results. I also tested the new check with seven files required and only six present. It rejected those records on both architectures. [Expected files](inputs.json) · [Build inputs](../../../submission-output/public-roster/hosted-linux/resolve_release.py) · [Verifier](../../../submission-output/public-roster/hosted-linux/check.py)

## First run on each host

- Use the selected player once on x86-64 and once on ARM64. Use the default public gateway, order and budgets. Verify the same 102 competition files, including 62 game assets, and the two one-row placeholder saves.
- Require 600 game seconds, 12,000 rendered frames and at least 99% of 2,999 scheduled replies applied per game. Require zero callback errors, refusals, drops, replacements, timeouts, restarts, retries or wall cutoffs. Keep the first games, including failures. Treat a failure before play as setup.
- Report replies due before each game stopped, slots after it stopped, and the organizer and participant CPU usage on each host. Compare against the [last pair](../../../moving-lanes/transfer/departure-window/selection/stock-clock/README.md). These use different machines.
- Publish original receipts, raw score availability and Parquet rows. A clean infrastructure job can still contain shortened games. [Issue 94](https://github.com/lucronn/sdcp/issues/94)
