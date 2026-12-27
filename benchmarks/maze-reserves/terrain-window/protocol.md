# How much time does a wall check cost?

A pickup message can cover the floor. The [selected player](../common-step/selection.json) compares the pixels before and after it appears. Each check needs at most five adjacent tiles. The proposed reader decodes one strip on the original sampling grid. It can still rebuild the full board if a second area needs checking.

I used the four Dec 11–14 [common-step recordings](../common-step/series-archives.json) to find the cost and develop the change. These are the games labelled trial in that archive. A Mac probe saw 57 requests. Their original pictured peaks were 1,288, 416, 1,568 and 900. This is a playback test of the [candidate](package.json). It can establish which decisions got cheaper and whether the notebook still makes the same moves.

## Before timing

Rebuild both notebooks from their source archives, check the exact notebook hashes, seven compiled helpers and 102 organizer files, and run both installed suites. Check all tile widths, the original single-tile function, edge positions, failed reads, unavailable native code and a repeated request on one picture.

## Timed comparison

On both Mac and Ubuntu, run four pairs per recording. Use fresh processes in the order old/new, new/old, old/new, new/old. Record CPU nanoseconds only inside the ordinary player step. Trace window reads separately on the same inputs. Require the exact source picture, request, RGB bytes, raw and corrected boards, counters, corrections, recorded move and arguments. The new reader must serve every one of the 57 windows directly. Require 1,199 replies on each recording and match the pictured peak. Retain the first runs and report any failures.

Use the set of decision frames that requested at least one original window. A decision that needed two pictures counts once. For each repetition, sum the CPU time on affected decisions across the four boards, and also sum all 4,796 decisions. Compare medians of those four sums per version. Require at least 20% less CPU on affected decisions and at most a 2% increase overall on each host. Report the medians of the four inclusive 95th and 99th percentiles for all decisions.

## Live practice

Run the selected and trial notebooks once each on a new 30-second Blarglike clock on each host, 2035-12-15, practice salt `terrain-window-dec15`. Require 149 matching pictured requests and commands within each host, 148 clean following receipts per run, equal positive visible peaks and seeds, and zero timeouts. Report elapsed time separately. Keep the selected entry during this test. Determine eligibility for the development player from the timing and live checks together.
