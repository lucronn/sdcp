# Opening cost of the released maze player

The selected release used **35–44% less decision CPU** through its first arrow in four live comparisons. Both releases made that move at **3.2 game seconds**. Every picture and control matched across each 30-second pair. July scored 20, September scored 36, and all **1,192 scheduled decisions** arrived. [Mac game records](mac-live.json) · [Linux game records](linux-live.json)

![Original July game board and CPU used in four live release comparisons](opening-cost.png)

| Host and board | Live CPU, previous → selected | Five-replay median, previous → selected | Full-game median round trip, previous → selected |
| --- | ---: | ---: | ---: |
| Mac, July | 129 → 84 ms | 113 → 72 ms | 9.1 → 7.6 ms |
| Mac, September | 131 → 84 ms | 109 → 63 ms | 9.2 → 7.3 ms |
| Linux VM, July | 291 → 164 ms | 271 → 143 ms | 26.6 → 23.5 ms |
| Linux VM, September | 292 → 178 ms | 252 → 134 ms | 25.4 → 18.8 ms |

On the Linux VM the selected notebook spent 93.9 wall seconds playing July's 30 game seconds and 85.0 playing September's. Both runs used the llvmpipe software renderer. The first-arrow CPU column measures only the work inside the agent. [Gateway clocks and renderer](linux-live.json)

With the installed notebook held fixed, switching on its board filter lowered Linux replay CPU from **267 to 149 ms** in July and **252 to 133 ms** in September. All 45 normalized boards on each host matched an independent full resize byte for byte. [Linux filter control](linux-filter.json) · [Mac filter control](mac-filter.json)

## What the player reads

The game sends a JPEG on each scheduled turn. Both releases read the scene when the picture changes. The selected reader compares the source pixels for each part of the resized board and reuses the output where those inputs match. The maze player still receives a complete 720 × 480 RGB board. [Board filter and earlier pixel-level measurements](../../maze-bank-stairs/nearby-flower/exact-reader/)

The filter control runs the **same selected notebook** twice. One worker loads the regular board filter. The other keeps the native JPEG decoder and takes the notebook's existing fallback for the board resize. Both use the same game pictures, planner, acknowledgement history and available controls. Separate untimed runs hash each normalized board returned inside the actual callbacks. The public check decodes each original JPEG and resizes the entire board with Pillow to verify both outputs independently. Timed workers collect CPU and omit the board-hashing instrumentation. [Control experiment](filter_control.py) · [Mac board and timing receipts](mac-filter.json.gz) · [Linux board and timing receipts](linux-filter.json.gz)

## How to read the clocks

Each live result comes from one first-attempt 30-second profiled organizer practice per release and board on that host. The series reverses the order by board and by host. The first arrow uses the game's clock. CPU through that arrow adds the participant thread's work across the opening decisions. Relay time covers a round trip for one decision. The gateway records its own loading and playing time. [Mac game results](mac-live.json) · [Linux game results](linux-live.json) · [Original score pictures, game records and Parquet rows](games/)

Each recorded-input comparison uses five alternating pairs. Every worker runs in a fresh process against the same original JPEGs, controls and game descriptions. The worker checks the fingerprint of the notebook that served the game and the source of its agent and JPEG reader. The verifier joins every measured control to the original frame and JPEG and checks the game acknowledgements. Reported replay CPU values are medians of five whole-opening totals. [Mac replay](mac-replay.json) · [Linux replay](linux-replay.json) · [Input images](../opening-pictures.tar.gz)

The earlier score-strip experiment required its trial to skip scene measurements during part of the title. Both released notebooks take those measurements. The historical experiment keeps its original eligibility check. This comparison checks which frames actually requested scene work in both releases. [Historical score-strip study](../)

## Reproduce the results

From this directory, run the following with Python, Pillow, NumPy and Polars. These commands read the public receipts and pictured scoreboards.

```sh
python test_opening_cost.py
for host in mac linux
do
  python opening_cost.py replay "$host"
  python opening_cost.py live "$host"
  python filter_control.py check "$host"
done
```

For fresh measurements, supply the participant project containing `practice_notebook.py`, the organizer dataset directory, and the two notebooks named in [the release identity](identity.json). Set `host` to `mac` or `linux` and use absolute paths for `project`, `dataset`, `previous`, `selected` and a new `work` directory. The recorded-input worker uses the same native runtime that served each July game.

```sh
study=$(pwd)
python ../practice.py "$host" "$project" "$dataset" "$previous" "$selected" "$work" \
  "$study/../../maze-title-screen/pack.py" "$study/identity.json"

prior_runtime="$work/$host-july-parent/notebook"
selected_runtime="$work/$host-july-candidate/notebook"
catalog="$study/../../maze-exact-reuse/selected-notebook/opening-fields.json"

python ../replay.py "$host" "$prior_runtime" "$selected_runtime" "$dataset" \
  "$catalog" "$work/$host-pairs.json.gz" "$study/identity.json"
python filter_control.py measure "$host" "$selected_runtime" "$dataset" \
  "$catalog" "$work/$host-filter.json.gz"
```
