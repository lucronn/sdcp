"""Plot CPU time measured by the two live participants through their first arrow."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def render():
    fig,ax=plt.subplots(figsize=(8,3.95))
    fig.subplots_adjust(left=.25,right=.94,top=.81,bottom=.18)
    colors=("#717f8d","#187657")
    rows=[]
    for host in ("mac","linux"):
        for month in ("july","september"):
            run=json.loads((HERE/f"{host}-{month}.json").read_bytes())
            row=run["extra"]
            assert row["parent"]["first_arrow"]==row["candidate"]["first_arrow"]==64
            rows.append((("Mac" if host=="mac" else "Linux VM")+" · "+month.title(),
                         [row[role]["through_first_arrow_cpu_ms"] for role in ("parent","candidate")]))
    for i,(label,values) in enumerate(rows):
        for j,(value,color) in enumerate(zip(values,colors)):
            y=i+(-.15 if j==0 else .15)
            ax.barh(y,value,height=.23,color=color,label=("Selected" if j==0 else "Trial") if i==0 else None,zorder=3)
            ax.text(value+4,y,f"{value:.0f}",ha="left",va="center",fontsize=9)
    ax.set_yticks(range(len(rows)),[r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0,333)
    ax.grid(axis="x",alpha=.2,zorder=0)
    ax.set_xlabel("CPU milliseconds through the first arrow")
    ax.legend(loc="lower right",frameon=False)
    for sp in ("top","left","right"):
        ax.spines[sp].set_visible(False)
    fig.suptitle("Same first move at 3.2 game seconds, less CPU",fontsize=16,x=.07,y=.95,ha="left")
    fig.savefig(HERE/"live-opening.png",dpi=145,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    render()
