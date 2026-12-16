"""Draw the system architecture figure for the final report (reports/figures/architecture.png).

Solid boxes are implemented in Senior Design I, dashed boxes are planned for Senior Design II, and the dotted
box is the optional observer removal mode, which the main pipeline does not use (report section 5.4).

Usage:
    python scripts/make_architecture_figure.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures" / "architecture.png"

W, H = 2.7, 1.25  # box size in figure units

# name: (x, y, text, style); style is "done", "planned" or "extra"
BOXES = {
    "synthetic": (0.2, 5.0, "Synthetic scenes\ngenerator from a seed,\n5 / 10 / 30 m", "done"),
    "real": (0.2, 3.3, "Real-data converter\nCopernicus DEM, OSM buildings,\nWorldCover", "done"),
    "scene": (3.6, 4.15, "Scene format\nterrain, obstacles,\nobservers, tasks", "done"),
    "visibility": (6.9, 4.15, "Visibility layer\nline of sight per observer:\nrange, field of view, eye height", "done"),
    "astar": (10.2, 4.15, "Weighted A*\nslope + w_vis x visibility,\nobstacles blocked", "done"),
    "evaluation": (13.5, 4.15, "Evaluation\n1 m samples on the grid and\nray-traced ground truth", "done"),
    "outputs": (13.5, 2.2, "Outputs\nCSV tables, PNG figures", "done"),
    "removal": (10.2, 6.1, "Observer removal\noptional, off by default", "extra"),
    "connectivity": (6.9, 2.2, "Connectivity layer\ncell sites, Ookla", "planned"),
    "pareto": (10.2, 2.2, "Multi-objective search\nNAMOA*, NSGA-II\n(Pareto set)", "planned"),
    "evidence": (10.2, 0.25, "Evidence record\nJSON, costs of alternatives", "planned"),
    "justification": (6.9, 0.25, "Turkish justification\nlocal language model\n+ rule-based verifier", "planned"),
    "interface": (3.6, 0.25, "Map interface\nLeaflet + Python backend", "planned"),
}

# (from, to, from side, to side, style, label)
ARROWS = [
    ("synthetic", "scene", "right", "left", "done", ""),
    ("real", "scene", "right", "left", "done", ""),
    ("scene", "visibility", "right", "left", "done", ""),
    ("visibility", "astar", "right", "left", "done", ""),
    ("astar", "evaluation", "right", "left", "done", ""),
    ("evaluation", "outputs", "bottom", "top", "done", ""),
    ("astar", "removal", "top", "bottom", "extra", ""),
    ("astar", "pareto", "bottom", "top", "planned", ""),
    ("connectivity", "pareto", "right", "left", "planned", ""),
    ("pareto", "evidence", "bottom", "top", "planned", ""),
    ("evidence", "justification", "left", "right", "planned", ""),
    ("justification", "interface", "left", "right", "planned", ""),
    ("interface", "scene", "top", "bottom", "planned", "start, goal,\nobservers, weights"),
]

STYLE = {
    "done": {"edgecolor": "#1F4E79", "facecolor": "#DCE9F5", "linestyle": "-"},
    "planned": {"edgecolor": "#7F7F7F", "facecolor": "#F2F2F2", "linestyle": "--"},
    "extra": {"edgecolor": "#7F7F7F", "facecolor": "#FFFFFF", "linestyle": ":"},
}


def anchor(name, side):
    x, y = BOXES[name][:2]
    return {"left": (x, y + H / 2), "right": (x + W, y + H / 2),
            "top": (x + W / 2, y + H), "bottom": (x + W / 2, y)}[side]


def draw(out=OUT):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, ax = plt.subplots(figsize=(16.6, 7.6))
    ax.set_xlim(0, 16.4)
    ax.set_ylim(-0.6, 7.6)
    ax.axis("off")

    for x, y, text, style in BOXES.values():
        s = STYLE[style]
        ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    linewidth=1.6, **s))
        title, _, rest = text.partition("\n")
        ax.text(x + W / 2, y + H - 0.27, title, ha="center", va="center", fontsize=11.5, weight="bold")
        ax.text(x + W / 2, y + H - 0.52, rest, ha="center", va="top", fontsize=9.5, linespacing=1.3)

    for a, b, sa, sb, style, label in ARROWS:
        p, q = anchor(a, sa), anchor(b, sb)
        s = STYLE[style]
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, linewidth=1.5,
                                     color=s["edgecolor"], linestyle=s["linestyle"], shrinkA=2, shrinkB=2))
        if label:
            ax.text(p[0] + 0.12, (p[1] + q[1]) / 2, label, ha="left", va="center", fontsize=9, color="#595959")

    handles = [Line2D([0], [0], color=STYLE[k]["edgecolor"], linestyle=STYLE[k]["linestyle"], linewidth=2)
               for k in ("done", "planned", "extra")]
    ax.legend(handles, ["Implemented (Senior Design I)", "Planned (Senior Design II)",
                        "Optional extra feature"], loc="lower left", bbox_to_anchor=(0.0, 0.02), frameon=False, fontsize=10.5)

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


if __name__ == "__main__":
    print(f"wrote {draw()}")
