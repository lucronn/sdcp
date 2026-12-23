# Memory for a ten-minute Frogger replay

The replay used to hold 877,744,341 bytes of source JPEGs until the game ended. The participant only gets four recent pictures per turn. An eight-picture cache serves the newest picture twice when it appears as both the main image and the last member of the recent sequence. Each evicted picture is hash-checked again if requested later.

The July recording contains 11,964 distinct pictures. Keeping only the eight most recent pictures in memory cut the Mac verifier’s median peak from **818 MB to 75 MB**. It reproduced all 2,991 moves in each of four fresh processes. The median replay took 21.2 seconds before and 20.9 seconds after. A deliberately truncated JPEG failed verification. [Raw measurements and corruption check](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/mac.json) · [Full July camera](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-packed-onward-july.tar.zst)

Peak memory is the peak RSS of the whole replay process in decimal megabytes. Wall time includes reading the original recording, importing the player and running its decisions. Each implementation ran once first and once second. [Original limits](registration.md) · [Source of the tested reader](../../multiple-frogs/replay.py)

Run `python check.py SELECTED_SOURCE ORGANIZER_KIT FULL_PACKED_ONWARD_JULY` with the pinned practice environment to reproduce the comparison. The verifier checks the original script against its archived digest and alters only a temporary copy for the corruption test.

On fresh Ubuntu the same verifier went from **953 MB to 140 MB**. Median replay time went from 29.7 to 29.2 seconds. The same 2,991 controls and the same damaged-picture rejection reproduced on both hosts. [Ubuntu measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/ubuntu.json) · [Native verification](https://github.com/lucronn/sdcp/actions/runs/51245227741)

A separate real-camera check revisited the first JPEG after eight distinct pictures had displaced it. Changing one byte on its second read made the replay reject the picture. [Eviction check](test_eviction.py)
