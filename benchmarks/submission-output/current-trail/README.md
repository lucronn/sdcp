# Running the selected notebook with Kaggle's public gateway

I ran the notebook selected on Mac and Linux through the organizer's ordinary save and rerun paths. Each save executed 13 cells, compiled six native helpers and wrote the required placeholder. I used a fresh Linux working directory for each of the two documented input layouts. [Competition mount](save-competition/entry.json) · [Dataset mount](save-dataset/entry.json)

The same notebook then ran a 30-second race against the stock gateway in a separate process. The gateway recorded 147 replies, zero refusals, zero dropped inputs and zero action errors. The game supplied no score reading. Its public Parquet row contains the organizer's default zero. This was a local run with external networking disabled. [Gateway result](gateway/result.json) · [Original game record](gateway/gga_run_details.json) · [Parquet row](gateway/submission.parquet)

Run `python check_entry.py` with Polars to reconcile the three entry receipts with the selected notebook and both file formats. The same Linux rehearsal script produced all of them. [Rehearsal script](../rehearse.py) · [Selected notebook identity](../../growing-trail/long-games/identity.json) · [Organizer data](https://www.kaggle.com/competitions/generalist-gaming-agent/data)
