# Reading the edge of a moving log

At 57.4 seconds on an archived Frogger course, the frog covers the end of its log. The single-picture reader masks 18 columns. It sees the open bay and part of the log but cannot tell how much log remains under the frog. Four earlier pictures show the same log displaced by 5, 10, 15 and 20 columns. Aligning them against the exposed parts of the current picture recovers evidence of support in **16 columns** and leaves **two unknown**. A column here is one pixel in the participant's half-size horizontal strip. [Compare the original pictures](hidden-log.png) · [Inspect the positions](strip-june.json) · [Read the observation code](strips/reader.py)

The reader uses foreground and background marks that the ordinary camera reader already measures. For each earlier picture, it searches for a displacement that fits the still-visible marks. It rejects close ties, checks adjacent pixels and requires two distinct capture times to agree before reporting a hidden sample. Its output is a set of supported classifications and unknowns.

On the same recorded observation the original player jumped up. The new jump planner also kept the original jump when it had only the current picture. Given the 16 recovered columns, it would have stepped left. That last comparison replays an old decision. The resulting landing remains unmeasured. [Recheck the individual decision](history.py) · [Original input and both alternatives](history.json)

## Two independent tests

The live player experiment compares the selected contest-practice notebook to a revision that checks the frog's whole width. If the edges would clip the opening, it looks for a supported wait or sideways step and reevaluates at the next turn. It uses only the current visible strip and the measured speed and contact time. The separate hidden-strip reader is tested offline against withheld markings. Both frozen live notebooks used the single-picture support reader. [Jump-planner change](player.patch) · [Notebook identities](participants.json) · [Registered game comparison](registration.md) · [Registered observation test](strip-registration.md)

The first 512 camera pictures matched on June. At 25.6 seconds the released player jumped and its revision waited. Both games delivered all 449 scheduled decisions. The two live players finished with **two and five frogs home** respectively. Their final native pictures show **Game Over** and **You Win!**. The standard ending reader uses Linux font samples and returned “unrecognized lettering” for the Mac banners. Occupied bays are measured independently in consecutive game pictures. [See the two native endings](june-endings.png) · [Both original score and control records](june.json)

## Reproduce

Use Python 3.12 and the organizer Python dependencies. Install Playwright's headless Chromium. Run `python run_panel.py NEW_DIRECTORY ORGANIZER_KIT` from this directory. The script verifies the release archive, both rebuilt notebooks, the organizer implementation and the upstream game's archive before play. Each course uses a fresh game process per participant. Run `python score.py NEW_DIRECTORY NEW_DIRECTORY/source results.json` to recount the occupied bays and check input and camera prefixes.

Run `python strips/measure.py NEW_DIRECTORY/source NEW_DIRECTORY strips.json` to repeat the withheld-window study. Run `python strips/test_reader.py` to check uncertainty, conflicting observations, both displacement signs and the concealed reference. The historic inspection uses the archived June trial from the previous width experiment. [Previous original cameras](https://github.com/lucronn/sdcp/releases/tag/measured-bay-width) · [Updated notebook's 802 installed tests](installed-suite.txt)
