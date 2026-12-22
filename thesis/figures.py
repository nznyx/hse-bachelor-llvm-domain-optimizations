"""Build the manuscript's vector figures from the same measurements as the README."""
from pathlib import Path
from statistics import mean, median
import sys

from matplotlib import rc_context, style
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
sys.path.insert(0, str(RESULTS))
from heatmap import comparison
import report
import theme
import uncertainty


def number(value):
    return report.fmt(value).replace(".", ",").replace("-", "−")


def save(fig, name):
    fig.savefig(HERE / "figures" / f"{name}.pdf", bbox_inches="tight", pad_inches=0.03,
                metadata={"CreationDate": None, "ModDate": None})


def heatmap(name, columns, rows, width, groups=(), *, paired=False):
    height = 0.218 if paired else (0.41 if any("\n" in label for label, _ in rows) else 0.285)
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
            labels.append(title + "\n" + report.MODE_NAMES[mode.split("+")[-1]])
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
    heatmap(f"inputs-{name}", list(columns.values()), rows, max(6.7, 1.65 * len(columns)), paired=True)


def trial_figures(expected_names, expected_modes):
    names, _, data, _ = report.summarize(RESULTS / "intel-trials.csv.gz")
    winners = report.selected(names, data)
    if names != expected_names or list(report.configured(report.MODES[1:], winners)) != expected_modes:
        raise ValueError("the measured combinations do not match the parameters selected on train")
    columns = {mode: report.trial_label(mode) for mode in [*winners, "PGO"]}
    rows = [(report.PARSERS[p], [data[p, mode]["mean"] for mode in columns]) for p in names]
    rows.append(("Среднее", [mean(column) for column in zip(*(v for _, v in rows))]))
    heatmap("selected", list(columns.values()), rows, 7.3)
    inputs("selected", columns, names, data)
    for (base, settings), winner in zip(report.trial_settings().items(), winners):
        save(comparison(settings, names, data, winner), f"trials-{base}")
        inputs(base, settings, names, data)


def wrapped_label(mode):
    label = report.label(mode)
    if label.count("+") == 2:
        left, right = label.rsplit(" + ", 1)
        return left + "\n+ " + right
    return label


def interval_plot(names, modes, data, bounds, repeat, repeated_bounds):
    fig = Figure(figsize=(9, 6.3))
    ax = fig.add_axes((0.33, 0.09, 0.20, 0.84))
    ax.set_yticks(range(len(modes)), [wrapped_label(m) for m in modes], fontsize=10)
    ax.set_ylim(len(modes) - 0.5, -0.5)
    ax.set_xlabel("Ускорение, %")
    ax.xaxis.set_major_locator(MaxNLocator(4, integer=True))
    ax.axvline(0, color="0.5", linewidth=0.7)
    for i, (values, limits, title) in enumerate(((data, bounds, "Основная серия"),
                                                (repeat, repeated_bounds, "Повторная серия"))):
        x = 1.62 + i * 1.12
        color = theme.COLORS(0.90) if not i else "0.35"
        ax.text(x, -0.84, title, transform=ax.get_yaxis_transform(), ha="center",
                color=color, weight="bold", fontsize=10)
        for j, mode in enumerate(modes):
            y = j + (0.13 if i else -0.13)
            avg = mean(values[name, mode]["mean"] for name in names)
            lo, hi = limits[mode]
            ax.hlines(y, lo, hi, color=color, lw=2)
            ax.plot(avg, y, "o" if not i else "s", color=color, ms=3.5)
            ax.text(x, j, f"{number(avg)}  [{number(lo)}; {number(hi)}]",
                    transform=ax.get_yaxis_transform(), ha="center", va="center",
                    color=color, fontsize=10)
    save(fig, "intervals")


def size_plots(names, modes, data):
    fig = Figure(figsize=(8.5, 5.6))
    ax = fig.add_axes((0.37, 0.10, 0.39, 0.83))
    ax.set_yticks(range(len(modes)), [wrapped_label(m) for m in modes])
    ax.set_ylim(len(modes) - 0.5, -0.5)
    ax.axvline(0, color="0.35", lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Изменение размера файла, %")
    for stat, title, offset, x, color in [
        (mean, "Среднее", -0.16, 1.15, theme.COLORS(0.9)),
        (median, "Медиана", 0.16, 1.47, "0.4"),
    ]:
        values = [stat(data[n, m]["size"] for n in names) for m in modes]
        ax.barh([i + offset for i in range(len(modes))], values, height=0.27, color=color)
        ax.text(x, -0.8, title, transform=ax.get_yaxis_transform(), ha="center",
                color=color, weight="bold")
        for i, value in enumerate(values):
            ax.text(x, i, number(value), transform=ax.get_yaxis_transform(),
                    color=color, ha="center", va="center")
    save(fig, "sizes")

    # Show the same configuration in both views. The detail uses linear axes too.
    mode = "error+transition-split+inline-v2"
    fig = Figure(figsize=(9, 3.65))
    full, detail = fig.subplots(1, 2, gridspec_kw={"wspace": 0.30})
    for ax in (full, detail):
        ax.axhline(0, color="0.4", lw=0.8)
        ax.axvline(0, color="0.4", lw=0.8)
        ax.set_xlabel("Изменение размера файла, %")
        ax.scatter([data[n, mode]["size"] for n in names],
                   [data[n, mode]["mean"] for n in names], s=23, color=theme.COLORS(0.9))
    full.set_ylabel("Ускорение, %")
    full.set_title("Все программы", fontsize=11)
    full.set(xlim=(-65, 1050), ylim=(-15, 160))
    detail.set_title("Увеличенный фрагмент", fontsize=11)
    detail.set(xlim=(-10, 150), ylim=(-3, 12))
    for ax, labels in [(full, ("jq", "cmake", "libconfig", "pugixml")),
                       (detail, ("boost-json", "beast", "parson", "itch", "graphviz"))]:
        for n in labels:
            v = data[n, mode]
            right = n in ("pugixml", "boost-json")
            ax.annotate(report.PARSERS[n], (v["size"], v["mean"]),
                        xytext=(-5 if right else 5, -12 if n == "parson" else 4), textcoords="offset points",
                        ha="right" if right else "left", fontsize=9)
    save(fig, "size-speed")


def main():
    (HERE / "figures").mkdir(exist_ok=True)
    names, exact, raw, bounds = uncertainty.summarize(RESULTS / "intel.csv.gz")
    other, modes2, again, bounds2 = uncertainty.summarize(RESULTS / "intel-mix.csv.gz")
    if (names, exact) != (other, modes2):
        raise ValueError("different parsers or settings in the repeat")
    trial_figures(names, exact)
    interval_plot(names, exact, raw, bounds, again, bounds2)
    modes = [report.base_mode(mode) for mode in exact]
    data = {(n, report.base_mode(m)): v for (n, m), v in raw.items()}
    repeat = {(n, report.base_mode(m)): v for (n, m), v in again.items()}
    pairs = [mode for mode in modes if mode in report.SPLIT_PAIRS]
    labels = {mode: report.label(mode) for mode in modes}
    size_plots(names, modes, data)
    summary = []
    for mode in modes:
        values = [data[name, mode]["mean"] for name in names]
        summary.append((wrapped_label(mode), [mean(values), median(values)]))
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
    triples = ["error+" + mode for mode in pairs]
    jq_plot([("Основная серия", data), ("Повторная серия", repeat)], triples)
    single = {m: labels[m] for m in modes if "+" not in m and m != "PGO"}
    combined = {m: labels[m].replace(" + ", "\n+ ") for m in [*pairs, "PGO"]}
    inputs("original", single, names, data)
    inputs("pairs", combined, names, data)
    inputs("repeat", combined, names, repeat)
    extra = {m: labels[m].replace(" + ", "\n+ ") for m in modes if m.startswith("error+")}
    inputs("extra", extra, names, data)
    inputs("repeat-single", single, names, repeat)
    inputs("repeat-extra", extra, names, repeat)


if __name__ == "__main__":
    with style.context(theme.STYLE, after_reset=True), rc_context({"pdf.fonttype": 42}):
        main()
