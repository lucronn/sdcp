# How far off is the first pointer position?

SDCP follows red ships in Asteroid Capitalist. It shrinks a 1,600-pixel picture to 200 pixels. Moving one pixel in that view means eight on the game screen. The pilot measures motion over a tenth of a second and can project it more than half a second ahead. Rounding the position twice can send the pointer quite a way off course.

The [trial](candidate.json) uses the brightness of 15 pixels around the white cockpit to estimate a position between grid points. It checks the red wings above and below. It uses two pictures the pilot already decoded. If the view, clock, motion or colors disagree, it keeps the original answer. [Change](motion.patch) · [Tests](test_cockpit_motion.py)

## Calibration on D

I used the Mac recording from the earlier [shield study](../approach/README.md). The [selected notebook](../../maze-reserves/harvest-step/selection.json) repeated all 424 commands. I checked the first pointer position in each sequence of four. On 201 readable paths the median distance to the later cockpit fell from **10.18 to 6.84 pixels**. The count within 15 pixels rose from **108 to 130**. I used this course to choose the method. [Results](d.json) · [Individual paths](d-tracks.jsonl)

## Two independent recording checks

Freeze the trial and [measurement](tracking.py) before checking the earlier Ubuntu recordings G and H. Replay the selected player on all 424 turns of each of those two original flights. Require the same replies as the archived pilot. Check every picture hash and all 423 following receipts. Give both versions those pictures. Verify that every change affects only the pointer coordinates in an existing four-position sequence.

For a separate reading, follow a white cockpit between two red wings in consecutive full-resolution game pictures. Require a single match within 13 pixels at the start and 29 pixels at each following frame. Drop uncertain paths immediately. Use the selected player's first offset of 0.18, 0.38 or 0.58 seconds. It falls between two pictures, so interpolate the two measurements. Compare the first point from each player with that same location, including cases where the trial kept the original. Publish exclusions. The target may have changed course or disappeared in an actual trial game.

For each recording require at least 100 readable paths, at least 10% lower median error, at most a 5% increase in the 90th percentile and at least as many points within 15 pixels.

## Decision on new games

Only if both pass, play two new Ubuntu courses for 85 seconds per player. Use date 2026-12-22 and salts `cockpit-motion-i` and `cockpit-motion-j`, trial first on I and selected first on J. Keep each first game and any failure. Require the same seed, pictures through the first different command, the same movement keys and button timing at that command, 1,700 drawn frames, all 1,696 received camera frames, 424 replies, 423 following receipts and zero timeouts or dropped inputs. Reconcile the pictured cash and reserve losses. Keep the raw score and organizer row separate.

To test on more courses I require at least 5% more combined best game cash with no more combined ship losses. The current release stays selected during testing.
