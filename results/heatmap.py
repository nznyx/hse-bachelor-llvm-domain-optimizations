"""Render the mean speedup table in Russian and English."""
from itertools import accumulate, pairwise
from statistics import mean

from matplotlib import rc_context, style
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

import theme


def hardware_label(machine):
    model, arch = machine
    arch = {"x86_64": "x86-64", "aarch64": "ARM64"}.get(arch, arch)
    return " · ".join(filter(None, (model, arch)))


def draw(path, machine, columns, rows):
    """Use the same unrounded values, cell widths and color scale for both files."""
    hardware = hardware_label(machine)
    headers = [label.replace(" + ", "\n+ ") for label in columns]
    widths = [max(0.80, 0.075 * max(map(len, label.splitlines())) + 0.18) for label in headers]
    edges = list(accumulate(widths, initial=0))
    centers = [(a + b) / 2 for a, b in pairwise(edges)]
    values = [numbers for _, numbers in rows]
    n = len(rows)
    left = -1.25

    with style.context(theme.STYLE, after_reset=True), rc_context(theme.SVG):
        for lang, target in enumerate((path, path.with_suffix(".en.svg"))):
            if lang == 0:
                title = "Ускорение относительно -O3, %"
                subtitle = "Среднее по обоим входам и ядрам. Чем больше, тем лучше. +100% означает удвоение скорости."
                parser, total = "Парсер", "Среднее"
            else:
                title = "Speedup over -O3, %"
                subtitle = "Mean across both inputs and cores. Higher is better. +100% means twice as fast."
                parser, total = "Parser", "Mean"

            fig = Figure(figsize=(max(8.9, edges[-1] - left + 0.35), 0.33 * n + 1.5))
            ax = fig.subplots()
            ax.set_axis_off()
            ax.set_xlim(left, edges[-1])
            ax.set_ylim(n, -3.95)
            ax.pcolormesh(edges, range(n + 1), values, cmap=theme.COLORS, norm=theme.SCALE,
                          edgecolors=fig.get_facecolor(), linewidth=1)
            ax.text(left, -3.4, title, size=14, weight="bold", va="center")
            ax.text(edges[-1], -3.4, hardware, ha="right", va="center")
            ax.text(left, -2.45, subtitle, va="center")
            ax.text(left, -1.0, parser, weight="bold", va="center")
            for x, header in zip(centers, headers):
                ax.text(x, -1.0, header, ha="center", va="center", size=9, weight="bold")

            rule = ax.spines["left"].get_edgecolor()
            for i, (name, numbers) in enumerate(rows):
                last = i == n - 1
                weight = "bold" if last else "normal"
                ax.axhline(i, color=rule, linewidth=1.5 if last else 0.6)
                ax.text(left, i + 0.5, total if last else name, weight=weight, va="center")
                for x, value in zip(centers, numbers):
                    label = f"{value:+.2f}" if abs(value) >= 0.005 else "0.00"
                    if lang == 0:
                        label = label.replace(".", ",")
                    ax.text(x, i + 0.5, label.replace("-", "−"), ha="center", va="center",
                            color=theme.text_color(value), weight=weight)
            fig.tight_layout()
            fig.savefig(target, format="svg", metadata={"Date": None})


def comparison(settings, names, values, winner, *, english=False):
    """Plot the selection score beside the mean measured on the two test files."""
    fig = Figure(figsize=(6.3, 0.53 * len(settings) + 0.8))
    ax = fig.subplots()
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color="black", linewidth=0.7)
    ax.set_yticks(range(len(settings)), list(settings.values()), fontsize=10)
    ax.get_yticklabels()[list(settings).index(winner)].set_weight("bold")
    ax.invert_yaxis()
    series = [("train", "Selection (train)" if english else "Подбор (train)", "0.64"),
              ("mean", "Test (a, b)" if english else "Проверка (a, b)", theme.COLORS(0.9))]
    for offset, (key, label, color) in zip((-0.19, 0.19), series):
        scores = [mean(values[name, mode][key] for name in names) for mode in settings]
        bars = ax.barh([i + offset for i in range(len(scores))], scores, height=0.33,
                       color=color, label=label)
        labels = [f"{s:+.3f}" if abs(s) >= 0.0005 else "0.000" for s in scores]
        if not english:
            labels = [s.replace(".", ",") for s in labels]
        ax.bar_label(bars, labels=[s.replace("-", "−") for s in labels], padding=3, fontsize=9)
    ax.margins(x=0.22, y=0.04)
    ax.set_xlabel("Speedup over -O3, %" if english else "Ускорение относительно -O3, %")
    if not english:
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−")))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2, fontsize=9)
    return fig


def draw_trials(path, machine, names, values, winners, settings, titles):
    with style.context(theme.STYLE, after_reset=True), rc_context(theme.SVG):
        for (base, group), winner in zip(settings.items(), winners):
            for english in (False, True):
                fig = comparison(group, names, values, winner, english=english)
                ax = fig.axes[0]
                ax.set_title(titles[base], loc="left", weight="bold", pad=28)
                ax.set_title(hardware_label(machine), loc="right", fontsize=9, pad=28)
                suffix = ".en.svg" if english else ".svg"
                target = path.with_name(f"{path.stem}-{base}{suffix}")
                fig.savefig(target, bbox_inches="tight", metadata={"Date": None})
