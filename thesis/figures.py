"""Build the manuscript's vector figures from the same measurements as the README."""
from pathlib import Path
from statistics import mean, median
import sys

from matplotlib import rc_context, style
from matplotlib.figure import Figure

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
sys.path.insert(0, str(RESULTS))
from heatmap import comparison
import report
import theme


def number(value):
    return report.fmt(value).replace(".", ",").replace("-", "−")


def save(fig, name):
    fig.savefig(HERE / "figures" / f"{name}.pdf", bbox_inches="tight", pad_inches=0.03,
                metadata={"CreationDate": None, "ModDate": None})


def heatmap(name, columns, rows, width, groups=(), *, paired=False):
    height = 0.218 if paired else 0.285
    fig = Figure(figsize=(width, height * len(rows)))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.grid(False)
    ax.spines[:].set_visible(False)
    ax.pcolormesh([values for _, values in rows], cmap=theme.COLORS, norm=theme.SCALE,
                  edgecolors=fig.get_facecolor(), linewidth=1)
    ax.invert_yaxis()
    ax.xaxis.tick_top()
    ax.set_xticks([i + 0.5 for i in range(len(columns))], columns, weight="bold", fontsize=9)
    ax.set_yticks([i + 0.5 for i in range(len(rows))], [label for label, _ in rows])
    ax.tick_params(pad=6, length=0)
    if paired:
        for i in range(2, len(rows), 2):
            ax.axhline(i, color="0.76", linewidth=0.6)
    for i, group in enumerate(groups):
        ax.text(2 * i + 1, -1.15, group, ha="center", va="bottom", weight="bold", fontsize=9)
        if i:
            ax.axvline(2 * i, color="white", linewidth=3)
    for i, (label, values) in enumerate(rows):
        for j, value in enumerate(values):
            ax.text(j + 0.5, i + 0.5, number(value), ha="center", va="center",
                    weight="bold" if label == "Среднее" else "normal",
                    color=theme.text_color(value))
    save(fig, name)


def jq_plot(series, pairs):
    fig = Figure(figsize=(6.4, 2.9))
    ax = fig.subplots()
    labels = []
    for title, _ in series:
        for mode in pairs:
            labels.append(title + "\n" + report.MODE_NAMES[mode.split("+")[1]])
    for offset, key, label, shade in [(-0.24, "a", "builtin.jq", 0.68),
                                      (0, "b", "utf8-truncate.jq", 0.96),
                                      (0.24, "mean", "Среднее", 0.81)]:
        values = [data["jq", mode][key] for _, data in series for mode in pairs]
        bars = ax.barh([i + offset for i in range(len(labels))], values, height=0.21,
                       color=theme.COLORS(shade), label=label)
        ax.bar_label(bars, labels=[number(v) for v in values], padding=3, fontsize=9)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlabel("Ускорение, %")
    ax.grid(axis="y", visible=False)
    ax.margins(x=0.20, y=0.02)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=3)
    save(fig, "jq")


def inputs(name, columns, names, data):
    rows = [(f"{report.PARSERS[p]} · {key}", [data[p, m][key] for m in columns])
            for p in names for key in ("a", "b")]
    heatmap(f"inputs-{name}", list(columns.values()), rows, 6.7, paired=True)


def trial_figures():
    names, _, data, _ = report.summarize(RESULTS / "intel-trials.csv.gz")
    winners = report.selected(names, data)
    columns = {mode: report.trial_label(mode) for mode in [*winners, "PGO"]}
    rows = [(report.PARSERS[p], [data[p, mode]["mean"] for mode in columns]) for p in names]
    rows.append(("Среднее", [mean(column) for column in zip(*(v for _, v in rows))]))
    heatmap("selected", list(columns.values()), rows, 7.3)
    inputs("selected", columns, names, data)
    for (base, settings), winner in zip(report.trial_settings().items(), winners):
        save(comparison(settings, names, data, winner), f"trials-{base}")
        inputs(base, settings, names, data)


def main():
    (HERE / "figures").mkdir(exist_ok=True)
    names, modes, data, _ = report.summarize(RESULTS / "intel.csv.gz")
    _, _, repeat, _ = report.summarize(RESULTS / "intel-mix.csv.gz")
    pairs = [mode for mode in modes if mode in report.SPLIT_PAIRS]
    labels = {mode: " + ".join(report.MODE_NAMES[p] for p in mode.split("+")) for mode in modes}

    summary = []
    for mode in modes:
        values = [data[name, mode]["mean"] for name in names]
        summary.append((labels[mode], [mean(values), median(values)]))
    heatmap("speedup", ["Среднее", "Медиана"], summary, 3.2)

    inline = ["inline-v1", "inline-v2"]
    files = [("a", "canada.json"), ("b", "twitter.json")]
    heatmap("json", [labels[m] for m in inline],
            [(f"{report.PARSERS[name]} · {file}", [data[name, m][key] for m in inline])
             for name in ("cjson", "jansson") for key, file in files], 4.1)

    lexers = ["cmake", "graphviz", "jq", "libconfig"]
    rows = [(report.PARSERS[name], [data[name, m]["mean"] for m in ["transition-split", *pairs]])
            for name in lexers]
    rows.append(("Среднее", [mean(column) for column in zip(*(v for _, v in rows))]))
    groups = [labels[m].replace(" + ", "\n+ ") for m in pairs]
    heatmap("lexers", [labels["transition-split"], *groups], rows, 5.2)
    heatmap("per-parser", ["Среднее", "Мин."] * 3,
            [(report.PARSERS[name], [data[name, m][key] for m in [*pairs, "PGO"]
                                     for key in ("mean", "worst")]) for name in names],
            5.6, [*groups, "PGO"])
    jq_plot([("Основная серия", data), ("Повторная серия", repeat)], pairs)
    single = {m: labels[m] for m in modes if m not in pairs and m != "PGO"}
    combined = {m: labels[m].replace(" + ", "\n+ ") for m in [*pairs, "PGO"]}
    inputs("original", single, names, data)
    inputs("pairs", combined, names, data)
    inputs("repeat", combined, names, repeat)
    trial_figures()


if __name__ == "__main__":
    with style.context(theme.STYLE, after_reset=True), rc_context({"pdf.fonttype": 42}):
        main()
