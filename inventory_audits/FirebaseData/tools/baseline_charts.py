"""Shared baseline chart for the notebook and Excel."""
from io import BytesIO

COLORS = ("21577B", "087F79")
METRICS = ["Missing barcode", "Missing name", "Missing image", "Any missing"]


def baseline_figure(report):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    data = report.set_index("Collection")
    rates = data[METRICS].div(data["Total"].replace(0, float("nan")), axis=0)
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    rates.T.plot.bar(ax=ax, color=["#" + color for color in COLORS], width=.72)
    ax.set_ylim(0, max(.1, rates.max().max() * 1.22))
    for bars in ax.containers:
        labels = ["N/A" if x != x else "<0.1%" if 0 < x < .001 else f"{x:.1%}" for x in bars.datavalues]
        ax.bar_label(bars, labels=labels, padding=3, fontsize=9)
    ax.tick_params(axis="x", labelrotation=0, labelsize=9)
    ax.set_title("Missing fields by collection", loc="left", fontweight="bold")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DFE6EB")
    ax.spines[:].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.12), ncol=2, frameon=False)
    return fig


def baseline_png(report):
    import matplotlib.pyplot as plt

    with plt.ioff():
        fig = baseline_figure(report)
        try:
            image = BytesIO()
            fig.savefig(image, dpi=150)
            image.seek(0)
            return image
        finally:
            plt.close(fig)
