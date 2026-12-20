# The first racing move on the VPS

An earlier Off Line race took 508 ms to answer its first request. In a fresh game, the selected notebook saw the same title screen, pressed Space and got another turn at frame 16. Frames 8 and 12 had already passed. The gateway measured **462 ms** for the reply. [Original race and timing investigation](https://github.com/lucronn/sdcp/issues/22#issuecomment-7880811126) · [Fresh race](diagnostic.tar.xz) · [First picture](race-opening.jpg)

The extra probe measured **453 ms** inside that fresh decision. Reading the track took 301 ms, including 109 ms in Pillow's image-opening call. Classifying the track took 153 ms, including 151 ms building the color tables. These are nested times. The calling thread used **22 ms** of CPU and spent **40 ms** runnable and waiting for a CPU. Five major faults occurred. The available counters leave **391 ms** unattributed. They cannot tell how long any individual fault took. [Stage clocks and Linux counters](diagnostic-opening.json) · [Opening action and following receipt](trace.json)

I checked the wait counter in a separate process on the same VM. A 207 ms sleep used less than 1 ms of CPU and runnable wait combined. With two busy processes pinned to one CPU, the observed thread used 187 ms of CPU and waited 215 ms to run. [Calibration observations](calibration.json) · [Calibration code](calibrate.py)

## What changed in the contestant

The trial prepares Pillow's image readers, the optional native JPEG reader and the color tables in the normal contestant constructor. It uses no game input during construction. The previous Pillow-only experiment saved first-move CPU on both hosts and missed its ordinary-game delivery target. This trial also prepares the native code and the tables measured above. [One constructor change and ordinary builder](build.py) · [Previous experiment](../../../contest-image-start/) · [Thresholds posted before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7880895705)

I also ran the recorded title in fresh Mac interpreters with the built native readers and with only Pillow available. Both players pressed Space in both configurations. Before the trial's first picture, the native configuration had cached the JPEG reader, the classifier and its tables. With Pillow alone, all three optional caches stayed empty. [Original checks and source hashes](optional-readers.json) · [Reproduce the dependency check](optional_readers.py)

## From the first picture to the first reply

I ran two pairs of six-second races on each host and reversed their order for the second pair. Both notebooks pressed Space on the same first picture within each host. All eight races scored 32 points. On the VPS, the first reply took 78 and 65 ms with the selected notebook, then 20 and 15 ms in the corresponding trials. Both trials got the next scheduled turn. [Eight original races and their paired measurements](results.json)

| Median of the two starts | Mac selected | Mac trial | VPS selected | VPS trial |
| --- | ---: | ---: | ---: | ---: |
| First reply | 13.4 ms | 5.8 ms | 71.3 ms | 17.6 ms |
| CPU on the decision thread | 9.0 ms | 2.2 ms | 14.7 ms | 3.6 ms |
| Launch to listener, plus first reply | 1.36 s | 0.97 s | 6.59 s | 11.68 s |

![Time for each first reply and startup in the paired VPS races](paired-starts.png)

The last row adds the time until the notebook could accept a request and the time it took to answer its first one. It excludes the wait for the opening picture. The VPS trial exceeded its registered limit of 7.35 s. The median time before the notebook wrote its first contestant source file rose from 5.32 to 10.44 s, before the new constructor could execute. These two pairs leave the cause of the longer startup unresolved. I kept the existing notebook on both hosts. [Linux file timestamps](linux-startup-files.json) · [Selection on both hosts](selection.json)

In a separate instrumented VPS game, the trial received the same title JPEG as the original 453 ms decision. Opening the JPEG took 0.20 ms and looking up the color tables took 0.006 ms. The whole decision took 14 ms and frame 8 arrived. [Original trace](trace.json) · [Trial trace](trial-trace.json)

The trial answered all 596 turns across the four public games on each host, with zero control errors. Each game matched or exceeded its reference outcome. The full contestant tests passed on Mac (361 tests) and Linux (350). [Mac game archive](mac/ordinary.tar.xz) · [Linux game archive](linux/ordinary.tar.xz) · [Mac tests](mac-suite.txt) · [Linux tests](linux-suite.txt)

The follow-up measured launch all the way to the first confirmed Space input in 16 fresh races. Separate browser traces counted and timed the 300 frames the organizer runs before delivering the first picture. [Actual launch-to-acknowledgement timings](practice-start/)

## The one-minute control

The four-game result triggered a separate minute of Cavebots on the VPS. The trial answered all 299 scheduled turns. It paid for two buildings and the battle remained visible for 59 seconds. Together the two Linux runs delivered **895 of 895 turns** with zero dropped, refused or erroneous actions. Host disk cleanup overlapped part of this final minute. The paired race timings and four-game runs had already finished. The minute measured delivery and had no bearing on the startup rule. [Follow-up agreed before the minute](https://github.com/lucronn/sdcp/issues/22#issuecomment-7881009033) · [Verified turns](delivery.json) · [Organizer archive](march-cave-minute.tar.xz)

## Reproducing the measurements

From this directory, `python records.py` and `python records.py --trial` join each diagnostic to its picture, Space action and following receipt. `python compare.py` reconstructs the paired openings and public-game outcomes. `python delivery.py` checks each turn of the one-minute follow-up, and `python retention.py` verifies the selected notebook from both registries. These commands use Python 3.12+, NumPy, Pillow and Polars. `python plot.py` redraws the paired timings with Matplotlib. The diagnostics used the ordinary practice entry point in an isolated copy with the probe enabled. The paired races used the unmodified practice runner on both hosts. [Scripts used for the VPS probe and their hashes](measured-source.tar.xz)
