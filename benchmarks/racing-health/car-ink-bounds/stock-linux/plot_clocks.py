"""Plot measured mean CPU cores per complete sampled game window."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


GROUPS = [
    ("Contest notebook", ["participant"], "#2369aa"),
    ("Chrome renderer", ["renderer"], "#399785"),
    ("Chrome GPU process", ["gpu_process"], "#e7a94c"),
    ("Other launcher processes", [], "#b8c1cc"),
]
NAMES = {"off_line":"Off Line", "blarglike":"Blarglike", "cavebots":"Cavebots",
         "asteroid_capitalist":"Asteroid Capitalist"}


def draw(results, output):
    colors = [group[2] for group in GROUPS]
    episodes = [row["game"] for row in results["stock"]["games"]]
    fig, ax = plt.subplots(figsize=(9, 4.3))
    fig.subplots_adjust(left=.22, right=.96, top=.76, bottom=.24)
    fig.suptitle("Where the six guest CPUs spent their time", x=.04, y=.98,
                 ha="left", fontsize=17, fontweight="bold")
    fig.text(.04,.865,"Average cores in use during each organizer game, including loading.",fontsize=10)
    for y, game in enumerate(episodes):
        row = results["cpu"][game]
        if not row["qualified"]:
            ax.text(.04, y, "Incomplete CPU observations", va="center")
            continue
        cores = row["process_mean_cores"]
        amounts = [sum(cores.get(role, 0) for role in roles) for _,roles,_ in GROUPS[:-1]]
        amounts.append(max(0, sum(cores.values())-sum(amounts)))
        left = 0
        for value, color in zip(amounts, colors):
            ax.barh(y, value, left=left, height=.44, color=color, zorder=2)
            left += value
        ax.plot(row["guest_busy_cores"], y, "D", color="#172b43", markersize=6, zorder=3)
    ax.set(yticks=range(len(episodes)), yticklabels=[NAMES.get(k,k) for k in episodes],
           xlim=(0,6.1), xticks=range(7), xlabel="Average CPU cores")
    ax.invert_yaxis()
    ax.grid(axis="x",alpha=.22)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, pad=6)
    handles=[Patch(facecolor=color,label=label) for label,_,color in GROUPS]
    handles.append(Line2D([],[],color="#172b43",marker="D",linestyle="none",label="Whole guest busy"))
    fig.legend(handles=handles,loc="lower center",ncol=3,frameon=False,fontsize=9)
    fig.savefig(output,dpi=150,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("results",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    draw(json.loads(args.results.read_bytes()),args.output)
