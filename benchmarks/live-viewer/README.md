# Is the agent playing live?

In Freedoom Phase 2, the VM accepted an arrow-key press and then delivered a new game picture. An early forward step changed 95% of the sampled room pixels. A turn changed 39%. In a separate check of the public viewer, Chrome received three different views of that same part of the room in 1.62 seconds. [Watch an 11-second recording](../../media/freedoom-live-excerpt.mp4)

The demo used movement and turns in a single-player level with monsters disabled. The input check sampled a 144 × 112 patch above the HUD before and after each movement. Every fourth pixel was compared, and a change counted if any RGB channel moved by at least 18. Fourteen of the first 31 movements changed at least 4% of that patch. A wall can absorb a perfectly good key press. [Guest movement measurements](vm-input.json) · [Browser measurements](live-vm.json)

## Competition practice viewer

The organizer’s harness writes frames while the agent plays Asteroid Capitalist. The viewer checks the JPEG against the checksum supplied for that turn. Two increasing frame and turn numbers from the same session earn the live label. The game clock can advance while the picture stays the same. When four seconds pass without new evidence, the last picture stays on screen and the label changes.

In a Chrome test, the viewer kept the last valid image when a newer JPEG occupied the same slot. With the next status request held open for five seconds, the live label expired after 4.00 seconds. The test also covers opening a stopped run, restarting the publisher, older recordings and the transition to replay. [Browser test results](browser-check.json)

A fresh one-minute Asteroid Capitalist practice run completed 299 decisions with zero action errors. The organizer reported 1,196 frames seen. Eight original JPEGs from that run are included here with their source frame numbers and checksums. [Organizer observations](organizer-run.json)

With Python, Pillow, Playwright and Google Chrome installed, run both checks from the repository root.

```sh
python benchmarks/live-viewer/verify_receipts.py
python benchmarks/live-viewer/check_spectator.py benchmarks/live-viewer/viewer.html
```
