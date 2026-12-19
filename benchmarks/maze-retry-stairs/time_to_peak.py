"""Plot the observed time lead over the identical key sequence to each peak."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
fig,ax=plt.subplots(figsize=(9,4.4),layout="constrained")
fig.patch.set_facecolor("#faf8f2")
ax.set_facecolor("#faf8f2")
for day,color in (("april","#175d54"),("july","#315d92"),("september","#825031")):
    r=json.loads((HERE/(day+"-keys.json")).read_bytes())
    timestamps=[0];lead=[0]
    for change in r["changes"]:
        timestamps.append(change["selected_frame"]/20)
        lead.append(lead[-1]+change["added_lead_frames"]/20)
    timestamps.append(r["selected_peak_s"]);lead.append(lead[-1])
    ax.step(timestamps,lead,where="post",color=color,linewidth=2)
    ax.plot(timestamps[-1],lead[-1],"o",color=color)
    ax.annotate(f"{day.title()}   {r['total_lead_s']:.1f} s",(timestamps[-1],lead[-1]),
                xytext=(-4,9),textcoords="offset points",ha="right",color=color)
ax.set_xlim(0,600);ax.set_ylim(-.45,6.15)
ax.set_xlabel("Game seconds on the selected player's clock")
ax.set_ylabel("Trial lead on the same keypress (seconds)")
ax.set_title("Time to the same maze score",loc="left",weight="bold",pad=14)
ax.axhline(0,color="#808989",linewidth=.65)
ax.grid(axis="y",color="#dce0d8")
ax.spines[["top","right"]].set_visible(False)
fig.savefig(HERE/"time-to-peak.png",dpi=135)
