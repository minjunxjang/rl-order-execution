"""그래프의 공통 모양과 저장"""

from paths import DATA, RESULTS, SRC
from analyze_funding import *
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md

plt.rcParams.update(
    {
        "font.family": "Liberation Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#b5b4af",
        "axes.linewidth": 0.8,
        "axes.labelcolor": "#3a3a38",
        "xtick.color": "#5f5e5a",
        "ytick.color": "#5f5e5a",
        "text.color": "#191919",
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.grid": True,
        "grid.color": "#ebebe8",
        "grid.linewidth": 0.7,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "pdf.fonttype": 42,
    }
)
COL = dict(Market="#8a8984", Limit="#f47230", Rule="#00b894", RL="#257de0")
PN = ["Market", "Limit", "Rule", "RL"]
FG = O + "figures/"


def save(f, n):
    f.savefig(FG + n + ".png", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    f.savefig(FG + n + ".pdf", facecolor="white", bbox_inches="tight", pad_inches=0.12)
    plt.close(f)
