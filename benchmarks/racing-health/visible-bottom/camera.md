# The row that changed the turn

At 3.20 seconds the Mac waited and Ubuntu moved up. Both cars had 16 points. Both pictures showed the blue part of the car ending on row 210. On the Mac the detector put the center of the damaged car one row lower. The box that measures health picked up an extra row of blue. [Mac picture](../stripe-followup/scores/mac-64.jpg) · [Ubuntu picture](../stripe-followup/scores/ubuntu-64.jpg)

## One decision, sixteen variations

I replayed the first 15 controls from the selected notebook. Then I changed the colors of three pixels in the next picture, trying all eight combinations in each direction. The selected driver moved up eight times and waited eight times. The new reader kept the same steering coordinates and chose up all sixteen times. [All measurements](swaps.json) · [Replay](swaps.py)

| Picture at frame 64 | Center row | Filled pixels before | Filled pixels after | Before | After |
| --- | ---: | ---: | ---: | --- | --- |
| Ubuntu | 203 | 70 | 70 | Up | Up |
| Mac | 204 | 78 | 67 | Wait | Up |

The normal 11 × 13 sample leaves one colored row below it. The new code checks whether the lower two rows of that sample are solid, the next two rows are clear, and at least nine of eleven pixels on the replacement row show the dark cap. If the bottom edge sits one row too high, the reader moves the health sample up by one. It keeps the car's detected position for routing. [Reader change](planner.patch) · [Incomplete and ambiguous pictures](test_racing_fill_row.py) · [1,016 installed tests](installed-tests.txt)

## Checking the original pictures

I replayed six earlier ten-minute recordings. The selected notebook reproduced **17,994 controls**. Both readers found the same 17,649 positions and missed the same 325 detections. The trial moved the sample 146 times and changed 21 replies when each notebook carried its own state between decisions. Both players received the same fixed sequence of recorded pictures. [All six comparisons](outline-results.json) · [Replay and full-size measurements](outline_audit.py)

One row of the 256-pixel board spans two rows of the original 640-pixel JPEG. I checked the lower boundary there, requiring at least 16 of 22 vertical scans to agree on the first clear row. Of the 146 shifted samples, 34 landed exactly on that edge, **103 were halfway between the two estimates**, and nine had too little evidence. The stricter check for a full 32-pixel square accepted just six cases. All six supported the trial. [Earlier full-square check](../pictured-car-center/outline.py)

I restored the selected driver's history before each of those 146 decisions. Changing just that reading altered 19 replies, including 17 at the halfway positions. Counting half a row at those positions restored seven original moves, kept ten changed moves and introduced zero other changes. The registered races use the full-row version. [Half-row experiment](midpoint.json) · [Restore each prior state](midpoint.py)

Both notebooks also agreed on 1,192 recorded requests across eight games. Running the four public starters separately reproduced all 596 commands from the combined replay. [Eight games](mixed.json) · [Original Mac camera](https://github.com/lucronn/sdcp/releases/tag/mixed-camera-replay)

## Repeat the measurements

Use Python 3.12 and the [public organizer kit](../../submission-output/public-roster/hosted-linux/inputs.json). The [selected archive](https://github.com/lucronn/sdcp/releases/download/faint-piece-colors/practice-source.tar.gz) is the input to the trial build. Set SELECTED to its extracted directory with the native helpers built, and KIT to the organizer kit. Run these commands from this directory.

```sh
python3 -B build.py "$SELECTED_ARCHIVE" "$KIT" build
python3 -B swaps.py "$SELECTED" build/installed "$KIT"
python3 -B outline_audit.py "$SELECTED" build/installed "$KIT"
python3 -B midpoint.py "$SELECTED" build/installed "$KIT"
```

With CAMERA pointing to the extracted [eight-game recording](../../mixed-practice-roster/complete-camera/), RELEASE to the selected notebook and READER to the [patched practice source](../stripe-followup/finish.md#reproduce-the-check), run the mixed comparison in a new output directory.

```sh
python3 -B ../stripe-followup/mixed.py "$CAMERA" "$RELEASE" build/sdcp-contest.ipynb "$KIT" "$READER" mixed-output --trial-package .
```

The build checks the parent hash, creates a source archive, rebuilds the notebook from that archive and runs the installed tests. The picture checks download the paired recordings referenced in each earlier study and verify their hashes. [Candidate and recordings](https://github.com/lucronn/sdcp/releases/tag/visible-racing-bottom) · [Pinned build](package.json) · [Selection criteria](protocol.md)
