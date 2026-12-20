# The first racing move on the VPS

An earlier Off Line race took 508 ms to answer its first request. In a fresh game, the selected notebook saw the same title screen, pressed Space and got another turn at frame 16. Frames 8 and 12 had already passed. The gateway measured **462 ms** for the reply. [Original race and timing investigation](https://github.com/lucronn/sdcp/issues/22#issuecomment-7880811126) · [Fresh race](diagnostic.tar.xz) · [First picture](race-opening.jpg)

The extra probe measured **453 ms** inside that fresh decision. Reading the track took 301 ms, including 109 ms in Pillow's image-opening call. Classifying the track took 153 ms, including 151 ms building the color tables. These are nested times. The calling thread used **22 ms** of CPU and spent **40 ms** runnable and waiting for a CPU. Five major faults occurred. The available counters leave **391 ms** unattributed. They cannot tell how long any individual fault took. [Stage clocks and Linux counters](diagnostic-opening.json) · [Opening action and following receipt](trace.json)

I checked the wait counter in a separate process on the same VM. A 207 ms sleep used less than 1 ms of CPU and runnable wait combined. With two busy processes pinned to one CPU, the observed thread used 187 ms of CPU and waited 215 ms to run. [Calibration observations](calibration.json) · [Calibration code](calibrate.py)

## What changed in the contestant

The trial prepares Pillow's image readers, the optional native JPEG reader and the color tables in the normal contestant constructor. It uses no game input during construction. The previous Pillow-only experiment saved first-move CPU on both hosts and missed its ordinary-game delivery target. This trial also prepares the native code and the tables measured above. [One constructor change and ordinary builder](build.py) · [Previous experiment](../../../contest-image-start/) · [Thresholds posted before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7880895705)
