"""Plot the two native reader comparisons and the full callback, using the original scorecards."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import fontManager
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
fonts = HERE.parents[3] / "site/fonts"
for filename in ("dm-sans.ttf", "dm-sans-bold.ttf"):
    fontManager.addfont(fonts / filename)
plt.rcParams.update({"font.family": "DM Sans", "font.size": 11, "axes.unicode_minus": False})
paper, ink, teal, gold = "#fbfaf6", "#202d32", "#006e68", "#aa571a"
fig, axs = plt.subplots(1, 2, figsize=(10.8, 4.5), sharey=True)
fig.set_facecolor(paper)
fig.subplots_adjust(top=.71, bottom=.23, left=.16, right=.96, wspace=.28)
cases = [("breakout", "Keyboard Breakout"), ("pong", "Keyboard Pong"),
         ("mouse_breakout", "Mouse Breakout"), ("editors", "Two text editors")]
results = [json.loads((HERE / (name + ".json")).read_bytes()) for name in ("mac", "ubuntu")]
points = [r["cases"][key][stage]["reduction"] * 100 for r in results for key,_ in cases
          for stage in ("reader","whole_player") if stage in r["cases"][key]]
xmin = min(-5, int(min(points) // 5 * 5) - 1)
xmax = max(50, int(max(points) // 10 * 10) + 10)
for axis, title, data in zip(axs, ["Mac", "Ubuntu"], results, strict=True):
    axis.set_facecolor(paper)
    axis.set_title(title, color=ink, fontweight="bold", loc="left", fontsize=15)
    axis.axvline(0, ls="-", lw=.9, color="#808b8c")
    for i,(name,label) in enumerate(cases):
        row=data["cases"][name]
        for metric, dy, color, marker in (("reader", .12, teal, "o"), ("whole_player", -.12, gold, "s")):
            if metric not in row:
                continue
            x = 100 * row[metric]["reduction"]
            axis.plot(x, 3-i+dy, marker=marker, ms=7, color=color, zorder=3, clip_on=False)
            axis.annotate(f"{x:.1f}%", (x,3-i+dy), xytext=(6,0), textcoords="offset points",
                          ha="left", va="center", color=color, fontsize=9)
    axis.set(yticks=[3,2,1,0], yticklabels=[x[1] for x in cases], ylim=(-.4,3.4), xlim=(xmin,xmax+5))
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.tick_params(axis="both",length=0,labelcolor=ink,pad=5)
    axis.grid(axis="x",color="#dedfd9",lw=.7)
    axis.set_axisbelow(True)
    axis.set_xlabel("Reduction in CPU time (%)",color=ink,labelpad=7)
fig.text(.048,.92,"How much CPU did the same pictures take?",fontsize=21,fontweight="bold",color=ink)
fig.text(.048,.84,"1,047 identical outlines across three game recordings and two text editors.",fontsize=12,color=ink)
for x, label, marker, color in ((.05, "Screen reader", "o", teal), (.242, "Whole player", "s", gold)):
    fig.add_artist(Line2D([x], [.088], marker=marker, ls="none", ms=8, color=color, transform=fig.transFigure))
    fig.text(x + .014, .075, label, color=color, fontsize=12, fontweight="bold")
fig.text(.435,.075,"Seven alternating runs per host. A negative value means slower.",fontsize=10,color=ink)
fig.savefig(HERE / "same-inputs.png",dpi=170,facecolor=paper)
