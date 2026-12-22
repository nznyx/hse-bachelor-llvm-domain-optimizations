"""Shared Matplotlib style and speedup scale for the thesis figures."""
from matplotlib import colormaps
from matplotlib.colors import Normalize

STYLE = "seaborn-v0_8-whitegrid"
COLORS = colormaps["RdBu"]
SCALE = Normalize(vmin=-20, vmax=20, clip=True)

# Keep the SVG text searchable and generated IDs stable across runs.
SVG = {"svg.fonttype": "none", "svg.hashsalt": "llvm-parser-passes"}


def text_color(value):
    """Choose black or white according to the cell's relative luminance."""
    rgb = COLORS(SCALE(value))[:3]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    luminance = sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))
    return "white" if luminance < 0.179 else "black"
