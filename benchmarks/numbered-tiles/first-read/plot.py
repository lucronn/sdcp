"""Draw the paired Linux results using the nine original process measurements per board."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

def plot(report,target):
    minimal=report["profiles"]["minimal"]["first_boards"]
    fig,axes=plt.subplots(1,2,figsize=(9,4.5),sharey=True)
    fig.subplots_adjust(left=.10,right=.97,top=.78,bottom=.18,wspace=.18)
    fig.suptitle("CPU time to read the first board",fontsize=19,x=.10,ha="left",y=.96)
    fig.text(.10,.845,"Linux without optional system fonts. Each line connects one pair of fresh processes.",fontsize=10)
    maximum=max(pair[r]["cpu_ms"] for row in minimal.values() for pair in row["samples"] for r in ["parent","candidate"])
    for axis,(side,row) in zip(axes,sorted(minimal.items())):
        for pair in row["samples"]:
            axis.plot([0,1],[pair["parent"]["cpu_ms"],pair["candidate"]["cpu_ms"]],color="#769aa7",linewidth=1,alpha=.8,marker="o",markersize=3)
        med=[row["medians"][r]["cpu_ms"] for r in ["parent","candidate"]]
        axis.plot([0,1],med,color="#083d4c",lw=2.6,marker="o",markersize=6)
        for x,y in enumerate(med):
            axis.annotate(f"{y:.0f} ms",(x,y),xytext=(-8 if x==0 else 8,0),textcoords="offset points",
                          ha="right" if x==0 else "left",va="center",fontsize=11,fontweight="bold",color="#083d4c")
        axis.set_title(f"{side} × {side}",fontsize=14)
        axis.set_xticks([0,1],["Previous","Byte lookup"]);axis.set_xlim(-.45,1.45);axis.set_ylim(0,maximum*1.14)
        axis.spines[["top","right","left"]].set_visible(False)
        axis.tick_params(axis="both",length=0,pad=7);axis.grid(axis="y",color="#dfe7e9",linewidth=.7);axis.set_axisbelow(True)
        axis.yaxis.set_major_locator(MaxNLocator(nbins=5,integer=True))
    axes[0].set_ylabel("CPU (ms)")
    fig.text(.10,.035,"Dark line shows the median. Each read includes JPEG decoding, grid detection and digit recognition.",fontsize=9,color="#435a64")
    fig.savefig(target,dpi=140,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    plot(json.loads(Path(sys.argv[1]).read_bytes()),Path(sys.argv[2]))
