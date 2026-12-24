# Reading the same Frogger board with less CPU

The player learns the color of the frog and the background of each lane from the opening camera pictures. It used to build red, green and blue distance arrays for every lane, find the biggest difference and throw the arrays away. The new reader checks six integer bounds per color and counts matching pixels by column in one pass. It still reads the whole silhouette at the goal to tell whether a frog landed. [Changes to the pixel reader](reader.patch) · [Column counts](columns.patch) · [Boundary tests](test_learned_color.py)

![The original game camera alongside measured lanes and the frog](lanes.png)

On a fresh 90-second game, both notebooks made **449 identical moves** and received **1,796 identical pictures**. Both got one frog home at **45.2 seconds**. The right side of the recording is reconstructed from the reader's measurements of the actual delivered pictures. [Watch the 10-second recording](../../../../../media/practice-demos/learned-color-ranges/pictures-to-lanes.mp4) · [Live camera and move comparison](live.json) · [Registration before play](live-registration.md)

## Time spent choosing the same moves

Each percentage is the CPU time saved inside the complete player on 449 turns. Four fresh-process pairs ran in alternating order. The two versions were compared on the same machine within each study. The 15% threshold applied separately to each course. [Timing method](measure.py) · [Original targets](registration.md)

| Revision and host | January | February | March |
| --- | ---: | ---: | ---: |
| Integer bounds only, Mac | 19.68% | 20.20% | 12.64% |
| Integer bounds only, Ubuntu | 8.14% | 5.80% | 4.86% |
| Count the two colors in one pass, Mac | 19.58% | 8.73% | 21.81% |
| Count the two colors in one pass, Ubuntu | 14.24% | 10.87% | 11.41% |

The column reader missed the speed target on February on Mac and all three Ubuntu courses. The Mac February 95th percentile also increased from 5.90 to 6.84 ms. In each revision every one of the **2,694 board readings** matched, including 357 that neither player could read. The audit independently repeated **358,064,928** pixel membership checks. All **1,347 original moves** matched. [Mac color-only samples](mask-only-mac-timing.json) · [Mac column samples](columns-mac-timing.json) · [Optical audit](columns-mac-boards.json) · [First Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51623907407) · [Second Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51624071721)

The next trial also batches the road planner's clearance calculations. [Road planner study](road-margins/)

On the four standard public games the original and column notebooks made **596 identical moves**, saw the same 596 pictures and recorded the same practice outcomes on Mac. The four games each ran for 30 seconds. [Four comparisons](stock.json) · [Original stock receipts](https://github.com/lucronn/sdcp/releases/download/learned-rgb-columns/standard-receipts.zip)

## Reproduce the comparisons

[Download the tested column-reader notebook and both native camera archives](https://github.com/lucronn/sdcp/releases/tag/learned-rgb-columns). The notebook and its source can be rebuilt from the selected source archive and the organizer kit. Run `python package.py ORIGINAL_SOURCE.tar.gz ORGANIZER_KIT NEW_DIRECTORY`. The installed package rebuilt the recorded notebook byte for byte, compiled six native helpers and passed 805 tests. To run the complete three-camera test on a fresh checkout, use `python hosted.py NEW_DIRECTORY` with the practice dependencies and libjpeg-turbo installed. [Original practice source](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/practice-source.tar.gz) · [Package checks](package.json) · [Installed tests](installed-tests.txt)

Download the two September camera archives, then run the camera-storage `pack.py --unpack ARCHIVE DESTINATION` for each in a separate destination. The archive roots are `cameras/previous` and `cameras/candidate`. Use `python check_play.py live PREVIOUS_CAMERA CANDIDATE_CAMERA --source INSTALLED_SOURCE --check` to rescore all pictures. [Original archive identities](camera-archives.json) · [Lossless camera archive reader](../../../../unfamiliar-paddle/camera-storage/pack.py)
