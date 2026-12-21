# Testing the downloaded contest notebook

I downloaded the notebook from GitHub, started it on a Mac through Kaggle’s inference server and replayed the two recorded Linux puzzles through that same server. It returned the same coordinates for all **79 clicks** and stopped on both solved boards. All **81 of 81 replies** matched. The organizer reported zero callback errors. [Download this notebook](https://github.com/lucronn/sdcp/releases/download/browser-digit-reference/sdcp-contest.ipynb) · [Download its source](https://github.com/lucronn/sdcp/releases/download/browser-digit-reference/practice-source.tar.gz) · [Games and films](../)

The server executed all 18 notebook cells and loaded six native helpers. The organizer’s client sent the original pictures, game times and previous-action receipts with its normal eleven tools. The capture did not log held keys or pointer positions. I reconstructed that field from the empty starting state and the original instant clicks. The participant saw the organizer’s public game description and controls. The game identifier and the independent board labels stayed outside its input.

The original live moves and scores were measured in the Debian browser. This later check replays those observations across the SDK on macOS. The two stable and two tagged downloads agreed with the recorded source and notebook identities. Rebuilding the downloaded source produced the same notebook. [Download verification](release.json) · [Relay result](relay.json) · [3×3 replies](3x3.jsonl) · [4×4 replies](4x4.jsonl)

From the public repository root, verify the recorded SDK responses and the tagged download.

```sh
study=benchmarks/numbered-tiles/portable-digits/browser-regular
python "$study/delivery/check_delivery.py" "$study" --fetch-release
```

To repeat the real SDK calls, use the original organizer ZIP and Python with the organizer dependencies and IPython. Supply the two tagged downloads to the same command used for the measured run. The last argument must be a fresh output directory. The first local launcher attempt stopped on a missing practice helper before loading the participant or sending observations. The measured run included that helper.

```sh
python "$study/delivery/relay_check.py" generalist-gaming-agent.zip sdcp-contest.ipynb practice-source.tar.gz "$study" new-relay-output
```
