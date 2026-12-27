# Notebook comparison

The miner already knows the displayed smelter price. In one game the stone counter fell from 58 to 54 and the completed smelter was visible. The parent waited out its 1.6-second purchase timer. This trial keeps the original hover and reads the completed building at an ordinary decision. A broken receipt or changed pointer cancels that option. [Entered criteria](protocol.md) · [Participant change](agent.patch)

The pictured August inspection produced a new move at 441.8 seconds in the trial. The parent returned skip. On the November purchase both continued on the same decision. Ten changed input or picture sequences left the site unresolved. These checks start with the already-pending inspection and use the actual before/after camera and receipts. The full organizer games start at game launch. [Recorded checks](checks.json) · [Notebook digest](package.json) · [Live organizer run](https://github.com/lucronn/sdcp/actions/runs/52054530564)

On the first Ubuntu November pair, the notebooks made **299 identical decisions** on **299 identical decision pictures**. Both bought three buildings, excavated 15 blocks and had 59 seconds of continuous battle. The post-game suite found one packaging error. The source test rebuilt a notebook using the previous source builder, which omitted the new heading module. The played notebook contained the module. The corrected source builder is required to reproduce the played notebook byte for byte before testing it. [Complete game results](november-first.json) · [First Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52054530564/job/160953105101)

The fixed source package regenerated the exact played notebook on the Mac, compiled seven native helpers and passed all **994 inherited tests**. [Source and notebook digests](mac-build.json) · [Source packager](package_source.py)

On Ubuntu the August parent reached **319.6 of 450 game seconds** before the organizer's wall-clock cutoff. Software rendering averaged 0.50× real time. That run ended before the disputed purchase and the trial did not start on that runner. [Organizer timing and platform](ubuntu-august-incomplete.json)

Ubuntu then rebuilt the exact played notebook and passed all **994 tests**. A second independent 60-second game per notebook again produced **299 identical moves and pictures** within the pair. Each miner had three paid buildings, 15 excavations and 59 seconds of continuous battle. [Repeated games](november-ubuntu.json) · [Ubuntu build, games and suite](https://github.com/lucronn/sdcp/actions/runs/52055342882)

## The miner’s next click

Both notebooks ordered the same smelter at 441.40 seconds on the registered August course. Both saw the completed building by 441.80. The trial clicked its next target immediately. The parent waited until 443.00 for its purchase timer to expire. The trial moved **1.20 seconds earlier**, six decision intervals. The first different picture arrived at 442.20 seconds. Each game included all 2,249 decisions and 2,248 prior-action receipts. At the end of 450 game seconds the trial had excavated 83 blocks and the parent 81. Both had ten purchases with exact stone payments and 449 seconds of continuous battle. Both organizer practice rows were 0.0 with no raw score. [Live comparison](august-mac.json) · [Frames used in the film](august-film.json) · [Watch the decisions](https://lucronn.github.io/sdcp/#replay-283d7d1332900cb4)

## Four public starter games

On a fresh 30-second run of each public starter game, the new miner and the selected notebook made **596 identical decisions** when given the same game observations. All **592** previous inputs were acknowledged. This covers racing, maze navigation, mining and flight. [Four games and the comparison results](public-starters.json)

## Reproduce

Use the public repository, the organizer dependencies and the [pinned full-price notebook](../../generator-line/). `source` is the installed full-price source with its compiled helpers. The original calibration photograph and frozen heading reader are in the parent directory.

```sh
study=benchmarks/cavebots/completed-smelter
python "$study/participant/build.py" "$parent_notebook" "$source" "$study/calibration.jpg" "$out/book"
python "$study/participant/native.py" "$out/august" august
python "$study/participant/evaluate.py" "$out/august/games" "$source" august
python "$study/participant/native.py" "$out/november" november
python "$study/participant/evaluate.py" "$out/november/games" "$source" november
```

### Check the original games

The [experimental release](https://github.com/lucronn/sdcp/releases/tag/pictured-smelter) includes both original August games, both November pairs from Ubuntu, and the four starter games. The compressed games include the recorded controls, camera evidence and organizer output. The [asset manifest](archives.json) lists the size and SHA-256 of every download. The [selected contestant](https://github.com/lucronn/sdcp/releases/tag/nearby-cave-dig) has its own release.

From the public checkout, use Python 3.12 with the [organizer dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Zstandard and the compiled full-price source used above. The following commands restore and independently score the August games. The last comparison checks the entire result, including the pictures at the first difference.

```sh
study=benchmarks/cavebots/completed-smelter
restore=benchmarks/cavebots/first-visible-offer/opening/receipts.py
out=$(mktemp -d)
gh release download pictured-smelter --repo lucronn/sdcp -D "$out"
for role in parent trial; do
  python "$restore" restore "$out/mac-august-$role.tar.zst" "$out/august"
done
python "$study/participant/evaluate.py" "$out/august" "$source" august > "$out/august.json"
cmp "$out/august.json" "$study/participant/august-mac.json"
mkdir "$out/starters"
tar -xzf "$out/public-starter-records.tar.gz" -C "$out/starters"
python "$study/participant/starters_check.py" --verify "$out/starters" > "$out/starters.json"
cmp "$out/starters.json" "$study/participant/public-starters.json"
```
