# Two requests with the same maze picture

The player saw the identical 465,439-byte JPEG and chose the left arrow twice. Building the first request took **0.687 ms**. Building the next took **1,454.437 ms**, and eight decision slots passed. The gateway thread used 195.569 ms of CPU during the second build. The original recording retained the foreground picture and clocks. The remaining request fields are unknown. [Original run](../) · [Verified pair](results.json)

![The original maze image and both request preparation times](same-picture.png)

I ran the corrected July 23 notebook again and saved complete requests for the slowest build on each machine and its preceding turn. I also saved both historical frame numbers when the Mac reached them. Every saved request matched the organizer's serializer byte for byte. I rebuilt each complete message 21 times outside the game. [Mac evidence](mac.tar.gz) · [VPS evidence](linux.tar.gz) · [Protocol](protocol.md)

| Diagnostic | Delivered turns | Median live build | Slowest live build | Same request, median replay |
| --- | ---: | ---: | ---: | ---: |
| Mac, six game minutes | 1,799 / 1,799 | 0.271 ms | 3.530 ms | 0.196 ms |
| VPS, one game minute | 299 / 299 | 0.737 ms | 16.594 ms | 0.528 ms |

The slowest Mac build spent 2.890 ms inside the frame-strip writer, with 0.111 ms on the gateway thread's CPU there. The VPS spent 0.932 ms inside that writer and 15.457 ms in the rest of the builder after excluding the catalog and both strips. The process recorded 455 minor page faults during the VPS build and zero major faults. Neither peak overlapped a gateway-thread garbage collection. The resource counters cover the whole process. [Per-turn intervals and counters](results.json)

At the historical frame numbers the new Mac run showed different pictures and chose different controls. It completed every scheduled turn. The cause of the original 1.45-second stall remains open. [Registration on issue 22](https://github.com/lucronn/sdcp/issues/22#issuecomment-7882086654)

The capture wrapper times the installed builder and holds its preceding and slowest messages. It serializes the saved samples after play. The timing probe and retained messages can affect live allocation. Run `python check.py` here with Polars to rejoin the archived clocks, organizer receipts and request hashes. With the organizer kit and project available, `replay.py PROJECT KIT EXTRACTED_RUN` also rebuilds the original wire bytes. [Capture](capture.py) · [Independent replay](replay.py) · [Verifier](check.py)

The same trace contained 611 consecutive repeats of the foreground picture. Reusing that reading in the practice observer cut visual-reading CPU time by 13.4% on Mac and 13.8% on the VPS. [Installed change and live checks](repeated-pictures/)
