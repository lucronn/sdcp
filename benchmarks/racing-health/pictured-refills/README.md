# The scoreboard was steering the racer

At 12.8 seconds on road F, the earlier trial classified pieces of a blue **67** as health refills. Mac counted 92 blue digit pixels. Linux counted 71. With the same car position and health, one turned left a frame earlier. Filtering those pixels from the two recorded decisions made both drivers turn **right**, on the same frame. Both retained all 57 blue pixels in the actual refill beside the car. [Two decisions and original picture hashes](score-pictures.json) · [Replay the change](score_picture.py)

The new entrant starts from the released notebook. In the number strip at the top left, it looks for a solid five-by-five blue interior and keeps the observed blue around it. The score strokes are too thin. A square can extend across the strip boundary. The rest of the road keeps its original reading. All 708 current tests and three new regression tests passed on the installed notebook. [Exact code](planner.patch) · [Installed tests](installed-tests.txt)

## Real refills beside the counter

I used three consecutive pictures below the counter to measure a moving blue square, then followed its position back to the height of the digits. Eight recordings supplied 193 observations. In 188 the original picture contained at least 16 blue pixels in the expected five-by-five center. The reader kept **4,609 of 4,609** measured pixels. No observed center fell inside the number strip. In a separate controlled check I placed the observed square pixels over the first digit in copies of those same pictures. All 4,609 center pixels survived there too. [Sightings, coordinates and hashes](crossings.json) · [Independent motion check](crossings.py)

## Race comparison

Five Linux pairs were registered before play, including two unused roads. The archive preserves the first attempts. Points are the best score pictured during a single life. [Course order and selection criteria](registration.md) · [Linux race jobs](https://github.com/lucronn/sdcp/actions/runs/51267526933)
