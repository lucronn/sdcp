"""Plot the measured components of the two late Mac practice replies."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator


def draw(records, target):
    fig, ax=plt.subplots(figsize=(8.4,2.9))
    colors=("#b7c8ce","#31788d","#e6b95a","#824d66")
    keys=("prepare","ready_to_agent","agent","agent_to_return")
    labels=("Prepare request","Request ready to callback","Notebook callback","Callback end to reply")
    for y,role in enumerate(("serial_trial","first_trial")):
        gap,=records[role]["gaps"]
        parts=gap["timing_ms"]
        start=0
        for name,color,label in zip(keys,colors,labels,strict=True):
            value=parts[name]
            ax.barh(y,value,left=start,height=.43,color=color,label=label if y==0 else None)
            if value>14:
                ax.text(start+value/2,y,f"{value:.0f} ms",ha="center",va="center",color="white",fontsize=10)
            start+=value
        ax.text(start+2,y,f'{parts["elapsed"]:.1f} ms',va="center",fontsize=10,fontweight="bold")
    ax.set_yticks([0,1],[f'Serial  ·  {records["serial_trial"]["missing"][0]/20:.1f} s',
                          f'First  ·  {records["first_trial"]["missing"][0]/20:.1f} s'])
    ax.set_xlim(0,193)
    ax.set_xlabel("Elapsed time for the reply before the missed decision (ms)")
    ax.xaxis.set_major_locator(MultipleLocator(40))
    ax.set_axisbelow(True)
    ax.grid(axis="x",color="#dce4e5",linewidth=.7)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y",length=0)
    fig.suptitle("Where the two late replies spent their time",x=.06,y=.98,ha="left",
                 fontsize=16,fontweight="bold")
    ax.set_title("Each notebook callback took less than 0.03 ms.",loc="left",fontsize=10,pad=10)
    ax.legend(loc="upper center",bbox_to_anchor=(.48,-.62),ncols=4,frameon=False,fontsize=8)
    fig.subplots_adjust(left=.17,bottom=.39,top=.69,right=.97)
    fig.savefig(target,dpi=160,bbox_inches="tight")
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    draw(json.loads(args.measurements.read_bytes()),args.output)
