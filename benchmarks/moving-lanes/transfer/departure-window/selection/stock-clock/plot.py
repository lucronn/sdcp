"""Draw the game clocks and independently measured CPU rates for the two native runs."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
NAMES = {"off_line": "Off Line", "blarglike": "Blarglike", "cavebots": "Cavebots",
         "asteroid_capitalist": "Asteroid Capitalist"}


def plot(result, path):
    fig, (clock, cpu) = plt.subplots(1, 2, figsize=(11.6, 5.7), gridspec_kw={"width_ratios":[1.5,1]})
    paper = "#faf9f4"
    fig.patch.set_facecolor(paper)
    for ax in (clock, cpu):
        ax.set_facecolor(paper)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x", alpha=.14)
    fig.subplots_adjust(top=.81, left=.15, right=.96, bottom=.22, wspace=.38)
    fig.text(.04,.945,"How much of each ten-minute game ran?",weight="bold",fontsize=21,color="#162b24")
    colors = {"aarch64":"#226952","x86_64":"#bd6b37"}
    positions = list(range(4))[::-1]
    for i, arch in enumerate(("x86_64","aarch64")):
        rows = result[arch]["games"]
        ypos = [p + (.17 if i == 0 else -.17) for p in positions]
        minutes = [r["stock"]["game_s"]/60 for r in rows]
        clock.barh(ypos,minutes,.29,color=colors[arch],label={"aarch64":"ARM64","x86_64":"x86-64"}[arch])
        for y,m in zip(ypos,minutes,strict=True):
            clock.text(m-.10,y,f"{m:.2f}",ha="right",va="center",color="white",weight="bold",fontsize=9)
        for y,r in zip(ypos,rows,strict=True):
            cores = r["cpu"]["mean_cores"]
            if cores is None:
                cpu.text(.05,y,"coverage incomplete",va="center",color=colors[arch],fontsize=8)
            else:
                a,b=cores["player"],cores["organizer"]
                cpu.plot([a,b],[y,y],color=colors[arch],linewidth=1.4)
                cpu.scatter(a,y,facecolors=paper,edgecolors=colors[arch],linewidths=1.7,zorder=3)
                cpu.scatter(b,y,color=colors[arch],zorder=3)
    clock.set_yticks(positions, [NAMES[r["game"]] for r in result["aarch64"]["games"]])
    clock.set_xlim(0,10.16); clock.set_xticks(range(0,11,2)); clock.set_xlabel("Game minutes completed")
    clock.set_title("Original game clock",loc="left",fontsize=13,weight="bold")
    cpu.set_ylim(clock.get_ylim()); cpu.set_yticks([]); cpu.set_xlim(left=-.07)
    cpu.set_title("CPU time per wall second",loc="left",fontsize=13,weight="bold")
    cpu.set_xlabel("Average CPU cores used")
    clock.legend(loc="upper left",bbox_to_anchor=(-.02,-.14),ncol=2,frameon=False)
    fig.text(.61,.12,"○  Player     ●  Organizer, including Chromium",fontsize=10)
    fig.text(.04,.04,"One full practice run per host. Published game score and action delivery are checked separately.",fontsize=10,color="#4f6158")
    fig.savefig(path,dpi=145,facecolor=paper)
    plt.close(fig)


if __name__ == "__main__":
    plot(json.loads((HERE/"results.json").read_bytes()),HERE/"clocks.png")
