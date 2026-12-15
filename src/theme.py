# -*- coding: utf-8 -*-
"""统一视觉主题：配色、字体、网格、留白。经典图与深度图共用，保证整本报告观感一致。"""
import matplotlib

PALETTE = {"脂本前80": "#B5342A", "程高后40": "#2E5A63", "癸酉后28": "#B8863B"}
INK = "#22262E"
MUTED = "#6B7280"
GRID = "#E6E1D8"
PAPER = "#FFFFFF"
ACCENT = "#C9A227"
SEQ = ["#B5342A", "#2E5A63", "#B8863B", "#C9A227", "#2B2B33", "#7C9AA0"]


from matplotlib.colors import LinearSegmentedColormap
HLM_DIV = LinearSegmentedColormap.from_list("hlm_div", ["#2E5A63", "#FBF7F0", "#B5342A"])
HLM_RED = LinearSegmentedColormap.from_list("hlm_red", ["#FBF7F0", "#B5342A"])
HLM_DAI = LinearSegmentedColormap.from_list("hlm_dai", ["#FBF7F0", "#2E5A63"])
HLM_GOLD = LinearSegmentedColormap.from_list("hlm_gold", ["#FBF7F0", "#B8863B"])
for _cm in (HLM_DIV, HLM_RED, HLM_DAI, HLM_GOLD):
    matplotlib.colormaps.register(_cm, name=_cm.name)


def apply(dpi=220):
    matplotlib.rcParams.update({
        "font.sans-serif": ["KaiTi", "STKaiti", "Microsoft YaHei", "DengXian", "SimHei", "DejaVu Sans"],
        "font.family": "sans-serif",
        "axes.unicode_minus": False,
        "figure.dpi": 110,
        "savefig.dpi": dpi,
        "savefig.bbox": "tight",
        "savefig.facecolor": PAPER,
        "figure.facecolor": PAPER,
        "axes.facecolor": PAPER,
        "axes.edgecolor": "#D8D2C6",
        "axes.labelcolor": INK,
        "axes.labelsize": 11,
        "axes.labelpad": 8,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.titlepad": 14,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": matplotlib.cycler(color=SEQ),
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "legend.frameon": False,
        "legend.fontsize": 10,
        "lines.linewidth": 2.0,
        "lines.markersize": 6,
        "patch.linewidth": 0,
        "image.cmap": "hlm_div",
        "font.size": 11,
    })


def clean(ax, grid_axis="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#D8D2C6")
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    return ax