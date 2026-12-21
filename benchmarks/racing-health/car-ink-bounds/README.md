# Finding the car from the ink already on screen

The released Off Line player blurred the lower 32,768 pixels of its car mask on each turn. The median area containing all the relevant ink was 2,651 pixels in a 224-picture Mac race and 2,724 in a separate 448-picture Linux race, including the six pixels needed on each side for the existing filter. The candidate cuts the filter to that rectangle. It keeps the original screen coordinates and fallback for an ambiguous car.

The experiment compares readings, full controls and decision-thread CPU on both 449-turn stock practice recordings from the earlier refill study. It measures each complete race in nine pairs of fresh processes on one hosted Linux CPU. Both notebooks are rebuilt and use their own native image readers. Timing excludes loading saved pictures. [Registered criteria](registration.md) · [Two original race recordings](../next-refill/races.tar.xz) · [Player change](reader.patch) · [Experiment](https://github.com/lucronn/sdcp/issues/96)

## First hosted Linux result

| Original practice recording | Car reading, released → trial | All decisions, released → trial | Whole-player saving | Historical controls reproduced |
| --- | ---: | ---: | ---: | ---: |
| Recorded on Mac | 103.32 → 43.14 ms | 1,003.23 → 937.74 ms | 6.53% | 449 / 449 |
| Recorded on Linux | 102.99 → 42.97 ms | 1,196.31 → 1,105.96 ms | 7.55% | 449 / 449 |

Both rows were timed on the same hosted Linux machine. The table gives median thread CPU summed over a complete 449-turn replay, with nine paired runs per recording. The position, health and missing-car readings agreed every time. The car reader won all nine pairs on each recording. The whole player won seven pairs on the first and six on the second. Both rows passed the registered timing cutoffs. Two fresh one-minute organizer races decide whether the candidate can replace the practice release. [First hosted measurement](https://github.com/lucronn/sdcp/actions/runs/50872246070) · [Individual readings, controls and CPU times](linux-first.json)

The comparison shows 60 successive original pictures from the Linux recording at the five decisions per second delivered by the game. Both panels show the same track. The blue and green rectangles mark the exact regions passed to the blur filter. The white ring marks the reported car center. The clip spans game time 7.2 through 19.0 seconds. [Play the comparison](car-search.mp4) · [Original JPEGs and rectangles by frame](film-frames.json) · [Render the clip](render_search.py)

Run `python racing_trial.py verify linux-first.json` to recalculate both rows from the original evidence. The timing file's SHA-256 is `a0a7bfd36dd9029f9b0895ec92488556ab9f33a6cff1420dbd099eccc9cc3a3a`.

## Fresh organizer races

On course A the released player reached **351** visible points and the smaller car search reached **351**. On course B they reached **349** and **349**. I selected the smaller car search for the practice notebook. [Four scorecards and original evidence](fresh-races/)
