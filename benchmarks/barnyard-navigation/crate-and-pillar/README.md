# A crate is easier to steer by than a distant pillar

I respawned in Barnyard Brimstone and asked SDCP to take a step sideways, then bring the scenery back to its starting position. On the first measured step the distant pillar moved only **3 pixels**. The nearby crate edge moved **16 pixels** in the same pictures. The controller requires eight pixels before it uses a measurement to choose a return. [See the original readings](results.json)

I pointed it at the crate for two more passes. On the rightward step its tracked patch moved **18 pixels**. On the leftward step it moved **16**. Each time SDCP chose the opposite key, held it for 391 milliseconds and got the patch back to within **one pixel** of where it started. The mouse pointer was outside the crop. [Watch both strafes](strafe.gif) · [Live VM desktop](https://vps398.pomelohost.com/)

![Two recorded strafes showing the movement of the near crate edge and far pillar](strafe.gif)

I checked the crate's vertical edge separately on 14 scanlines and the pillar on 24. The crate edge moved **17 and 16 pixels**, returning within **one and two pixels**. The pillar moved three pixels on each pass. The white marks in the replay show the starting edges. The coloured marks show the current edges. The replay holds each sampled game image until the next and pauses on the two final frames.

Two earlier crops moved or became ambiguous while the keys were released. SDCP stopped both checks before issuing a movement key. The archive includes those attempts, the respawn click, the pillar attempt and both completed strafes. All movement used the guest's Linux input device. Each correction used the measured displacement and a fresh view. I chose the crop containing the crate. This trial measured movement in one arena. [Original game crops, key receipts and guest scripts](originals.tar.gz)

Run `python check.py` with Pillow installed to read both edges and check the frame and input order. The checker produced identical results on Mac and Linux. Run `python figure.py` to rebuild the replay. [Checker](check.py) · [Replay generator](figure.py)
