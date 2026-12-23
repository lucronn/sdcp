# Two pixels moved the car

At 12.6 seconds on road F the car filled rows **164 through 179** on both cameras. Two pixels inside the Linux car fell outside a color threshold. The released driver placed its center at row **171** on Linux and **172** on Mac. Its health estimate also changed. Exchanging just the vertical coordinate reversed the steering on both pictures. Exchanging health, obstacles, pickups, the scoring stripe or speed individually had no effect. [Watch the 21-second comparison](pictured-car-center.mp4#t=4.5) · [Actual readings and single-variable replays](release-reading.json)

I changed the reader to find the top and bottom of the visible square. It checks five columns through the car, requires a continuous 16-row band with real background above and below, and keeps its previous estimate where there is no clear edge. Both cameras now give row **172**, the same health estimate and the same four commands. [New readings](trial-reading.json) · [Reader change](planner.patch) · [Reproduce the diagnosis](diagnose.py)

## An independent check on archived pictures

I checked the original 640-pixel camera pictures with a separate reader. It measures each edge on eleven parallel lines and requires eight to agree. The candidate sees a downsampled 256-pixel board and uses five columns. Of 5,013 distinct pictures from the previous seven Linux pairs, 3,615 showed enough of the outline to check the vertical coordinate. The old reader missed by one row **67** times. The trial missed **36**. It corrected 31 readings and made none worse among the checked pictures. [Counts, including the stricter 216-picture subset](outline.json) · [Independent native-resolution reader](outline.py)

All three new tests and the 706 existing tests passed with the frozen trial. The first draft had allowed a refinement to cross the top of the car reader's lower-half panel. I fixed it before any Linux game began. [Test output](installed-tests.txt) · [Edge fixtures](test_center.py) · [Registered selection criteria and run order](registration.md)

## Seven paired races

Both notebooks play the same Linux courses, including two previously unused seeds. The first attempts record the participant's camera, controls and visible scores. [Capture job](https://github.com/lucronn/sdcp/actions/runs/51264518249) · [Tracking issue](https://github.com/lucronn/sdcp/issues/153)
