## Context

Four previous x86 and ARM maze pairs removed over 97% of decision CPU and saved at most 0.4 seconds playing for 30 game seconds. A live partner can already receive identical requests. Later revisions still need another browser run.

## Design

When requested, the existing bounded evidence worker writes the organizer protobuf in deterministic binary form, with per-turn byte length, request digest and current picture digest. Compress each episode in order without materializing a game in RAM. Keep the existing turn log and action record. Bind file identity and expected turn count to the original receipt. A valid multi-game run must start at the original first episode and keep the notebook process alive through transitions. A retry with missing participant history cannot be replayed. Check captured frames, camera receipts and request identity before forwarding. The first disagreement has a frame, source photograph and both actions. Never feed the actor later requests after a difference or failure. Completion means agreement on the recorded requests only. The public organizer supplies the only live scores and timeouts. The submission stays unchanged. No desktop input.

## Test

Use the currently selected disc-opening notebook and the earlier pictured-disc-endgames notebook. Capture a 30-second public Blarglike run and the dashed four-in-a-row practice fixture. Compare a fresh ordinary run with capture enabled and disabled on the same seed. Require all 149 moves and pictures per opening, no missed turns, and the exact independently observed first differing board decision on the older build. Repeat the maze replay in two fresh notebook processes. Measure the complete commands from launch through shutdown. Require both replays to take at least 50% less time than an independent ordinary live run. Keep recording overhead, disk bytes, retries and every timing separately. A replay cannot qualify the ten-minute organizer gate.
