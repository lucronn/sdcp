# A Mac ablation separated the fitted controls from their one-second pacing change

Two additional 60-second Mac runs per title completed the padding ablation on the original DIVARR and PARKING seeds. Exact combined and fitted policies each ran with zero and one second of actor padding. Each new notebook changed one padding literal. All four arms for each title received the same first SDK JPEG. The model stayed unavailable during gameplay. [Registration and source hashes](registration.json)

| Game and seed | Combined 1 s | Combined 0 s | Fitted 1 s | Fitted 0 s |
|---|---:|---:|---:|---:|
| DIVARR · 1164383270 | [40](pictures/divarr-combined_pad_1.jpg) | [100](pictures/divarr-combined_pad_0.jpg) | [100](pictures/divarr-fitted_pad_1.jpg) | [100](pictures/divarr-fitted_pad_0.jpg) |
| PARKING · 3228013639 | [20](pictures/parking-combined_pad_1.jpg) | [100](pictures/parking-combined_pad_0.jpg) | [0](pictures/parking-fitted_pad_1.jpg) | [30](pictures/parking-fitted_pad_0.jpg) |

At zero padding the fitted policy changed DIVARR by +0 points. At one second of padding the change was +60 points. At zero padding the fitted policy changed PARKING by -70 points. At one second of padding the change was -20 points. [Relay timing and score contrasts](ablation.json) · [Compared effective inputs](effective-programs.json)

The original six-lane study included Echo Vault. Both notebooks scored eight and matched all 298 acknowledged programs at their effective frames. The saved ready-model tie audit matched 297/297 DIVARR programs and 297/298 PARKING programs. [Original six lanes](original.json) · [Retained ready-model ties](ready-model.json)
