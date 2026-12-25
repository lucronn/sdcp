"""Plot the two measured Ubuntu costs on the same millisecond scale."""
import json
from pathlib import Path
from statistics import median
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "site/fonts/dm-sans.ttf").is_file())
FONT = FontProperties(fname=ROOT / "site/fonts/dm-sans.ttf")
BOLD = FontProperties(fname=ROOT / "site/fonts/dm-sans-bold.ttf")
COLORS = {"previous":"#66747b","trial":"#177456"}

if __name__ == "__main__":
    pairs = json.loads((HERE/"ubuntu-readings.json").read_bytes())["eight_pairs"]
    fig, ax = plt.subplots(figsize=(8.6, 3.8), dpi=160)
    fig.subplots_adjust(left=.24,right=.94,bottom=.20,top=.65)
    fig.text(.05,.88,"Four readings of the same two buttons",fontproperties=BOLD,fontsize=20)
    fig.text(.05,.76,"Ubuntu  ·  median of eight paired first decisions",fontproperties=FONT,fontsize=12)
    for y, key in [(1, "worker_cpu_ms"),(0, "decision_ms")]:
        for role, offset in [("previous",.15),("trial",-.15)]:
            val = median(pair[role][key] for pair in pairs)
            ax.barh(y+offset,val,.22,color=COLORS[role],zorder=2)
            ax.text(val+3,y+offset,f"{val:.0f} ms",va="center",fontproperties=BOLD,fontsize=10)
    ax.set_yticks([0,1],["Time to choose","OCR worker CPU"],fontproperties=FONT)
    ax.set_xlim(0,190)
    ax.set_xticks([0,40,80,120,160])
    ax.tick_params(length=0, pad=6)
    ax.grid(axis="x",color="#dededb",linewidth=.7,zorder=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.legend(handles=[Patch(color=COLORS["previous"],label="Default (four threads)"),
                       Patch(color=COLORS["trial"],label="One thread")],loc="upper center",
              bbox_to_anchor=(.47,-.23),ncol=2,frameon=False,prop=FONT)
    fig.savefig(HERE/"ubuntu-timings.png",facecolor="white")
    plt.close(fig)
