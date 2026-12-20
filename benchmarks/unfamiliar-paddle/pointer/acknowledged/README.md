# Five mouse moves for the same game

The paddle reached the same place with **five mouse moves instead of eight** in a new 30-second Mac game. All 596 JPEGs were byte-identical to the previous run, including the return at 20.60 seconds and board clear at 26.80. Both notebooks answered all 149 decisions. [Comparison of every picture and control](result.json) · [First game](../qualified/mac/trial-mouse.tar.xz) · [Follow-up game](trial-mouse.tar.xz)

Linux independently reproduced all 596 of its own pictures with five moves. Both hosts removed the requests at 4.60, 10.40 and 14.20 seconds. [Linux result](linux-result.json) · [Linux recording](linux/trial-mouse.tar.xz)

Three decisions asked the mouse to go where the organizer said it already was. The picture still showed the old paddle position. The follow-up checks the last input receipt and the current pointer, skips that duplicate once, and can try again on the next observation. Replaying the same picture with a rejected move, a dropped command or a displaced pointer still produced a correction. [Three removed requests](result.json) · [Seven receipt checks](receipt-cases.json) · [Source change](paddle.patch)

The five-move notebook passed 373 project tests on each host. To reproduce the two notebook builds, apply the patch in `../qualified` to the original parent with `../build.py`, then use that output as the parent for the patch in this directory. Run `python check.py` and `python check.py --host linux` to verify the games. [Registered criteria](https://github.com/lucronn/sdcp/issues/52#issuecomment-7890089740) · [Notebook digests](identity.json) · [Mac tests](mac-tests.log) · [Linux tests](linux-tests.log)

I repeated the mouse match and played keyboard Breakout, keyboard Pong and the four public practice games on the Mac. The mouse game again used five moves. In the four public games, all 596 controls, pictures and visible outcomes matched the preceding notebook. The two keyboard games also matched their complete picture strips and controls. [Comparison](mac.json) · [Original repeat runs](mac/)

On Linux, the four public games also reproduced all 596 controls and all 596 decision pictures. Keyboard Breakout and Pong reproduced all 298 controls and 1,192 JPEGs. Both normal builders produced the same notebook bytes. Run `python compatibility.py linux --host linux` to reproduce the Linux comparison. [Linux result](linux.json) · [Linux game archives](linux/) · [Selection criteria](qualification.json)

I selected notebook `46ab05e74fc8` on my Mac and the Linux VPS guest. I then launched a new game through each installed registry link. Both players made five mouse moves, returned the ball at 20.60 seconds and cleared the board at 26.80. Every picture and action matched the respective qualification game. The preceding release remains in both registries. [Fresh-game verification](selected.json) · [Mac receipt and rebuild](mac/selected.json) · [Linux receipt and rebuild](linux/selected.json)
