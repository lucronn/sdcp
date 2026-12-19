"""Plot archived Linux first-click times beside the actual game picture."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from history import HERE, compare


def draw():
    linux = [r for r in compare() if r["host"] == "Linux"]
    labels = ["Flower rescue", "Flower rescue · one thread", "Flower rescue · scheduled",
              "Battery reserve", "Selected notebook", "Score-strip trial"]
    figure = plt.figure(figsize=(12, 5.05), facecolor="white", layout="constrained")
    grid = figure.add_gridspec(1, 2, width_ratios=[1.05, 1.45])
    screen, chart = figure.add_subplot(grid[0]), figure.add_subplot(grid[1])
    with Image.open(HERE / "linux-opening.jpg") as im:
        screen.imshow(im.convert("RGB"))
    x, y = (linux[0]["params"][k] for k in ("x", "y"))
    screen.plot(x, y, "o", markersize=18, markeredgewidth=1.6, markerfacecolor="none", markeredgecolor="#6fe0bf")
    screen.axis("off")
    screen.set_title("The first Linux game picture", fontsize=13, pad=11)
    for i, row in enumerate(linux):
        value = row["relay_ms"]
        chart.scatter(value, i, color="#a8412c" if value > 150 else "#176c71", s=48, zorder=3)
        chart.annotate(f"{value/1000:.2f} s" if value > 1000 else f"{value:.1f} ms", (value,i),
                       xytext=(8, 0), textcoords="offset points", va="center", fontsize=10)
    chart.set_xscale("log")
    chart.set_xlim(4, 25000)
    chart.set_ylim(5.55,-.65)
    chart.set_yticks(range(len(linux)),labels)
    chart.axvline(150, color="#777777", linestyle="--", linewidth=1)
    chart.text(165, -.30, "150 ms", color="#555555", fontsize=9)
    chart.set_xticks([10,100,1000,10000],["10 ms","100 ms","1 s","10 s"])
    chart.set_xlabel("Time until the gateway received the click  ·  logarithmic scale", labelpad=12)
    chart.tick_params(axis="both", length=0, pad=5)
    chart.grid(axis="x", color="#e3e6e8", linewidth=.7)
    chart.spines[["top","right","left"]].set_visible(False)
    chart.set_title("Six four-game runs, identical opening click",fontsize=13, pad=12)
    figure.suptitle("One title-screen click took 7.51 seconds",fontsize=21, fontweight="bold")
    figure.savefig(HERE/"opening-times.png",dpi=130)
    plt.close(figure)


if __name__ == "__main__":
    draw()
