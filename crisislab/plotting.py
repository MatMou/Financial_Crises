"""Figure style and helpers shared by all sessions.

Colours follow a fixed categorical order (never cycled), lines are thin, the
grid is recessive, and every chart uses a single y-axis. Crisis periods are
shaded in neutral grey so that colour remains free to identify series.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
SHADE = "#d9d9d9"


def set_style():
    """Apply the course style to matplotlib."""
    mpl.rcParams.update({
        "figure.figsize": (8.5, 4.2),
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelcolor": TEXT2,
        "axes.edgecolor": "#bdbdbd",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "axes.prop_cycle": mpl.cycler(color=PALETTE),
        "lines.linewidth": 1.6,
        "xtick.color": TEXT2,
        "ytick.color": TEXT2,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "figure.constrained_layout.use": True,
    })


def shade(ax, periods, label: str | None = None, color: str = SHADE, alpha: float = 0.7):
    """Shade periods on a time axis. ``periods`` is an iterable of (start, end) pairs."""
    first = True
    for start, end in periods:
        ax.axvspan(pd.Timestamp(start) if not isinstance(start, (int, float)) else start,
                   pd.Timestamp(end) if not isinstance(end, (int, float)) else end,
                   color=color, alpha=alpha, lw=0, zorder=0, label=label if first else None)
        first = False


def mark_events(ax, events, y: float = 0.97, fontsize: float = 8, rotation: float = 90):
    """Draw dashed vertical lines with short labels. ``events`` maps date -> label."""
    trans = ax.get_xaxis_transform()
    for d, lab in events.items():
        x = pd.Timestamp(d) if isinstance(d, str) else d
        ax.axvline(x, color=TEXT2, lw=0.8, ls="--", zorder=1)
        ax.text(x, y, " " + lab, transform=trans, rotation=rotation, va="top", ha="right",
                fontsize=fontsize, color=TEXT)


def label_lines(ax, offset: float = 0.01, fontsize: float = 9):
    """Write each line's label at its right end, in the text colour, next to a coloured mark."""
    for line in ax.get_lines():
        lab = line.get_label()
        if lab.startswith("_"):
            continue
        x, y = line.get_xdata(), line.get_ydata()
        s = pd.Series(y, index=x).dropna()
        if s.empty:
            continue
        ax.annotate(lab, xy=(s.index[-1], s.iloc[-1]), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=fontsize, color=TEXT)


def source_note(fig_or_ax, text: str):
    """Add a small source line under a figure."""
    fig = fig_or_ax.figure if hasattr(fig_or_ax, "figure") and not isinstance(fig_or_ax, plt.Figure) else fig_or_ax
    fig.text(0.01, -0.01, text, ha="left", va="top", fontsize=8, color=TEXT2)
