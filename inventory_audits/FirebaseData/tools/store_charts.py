"""Matplotlib charts for inventory completeness."""
from .store_quality import missing_mask
from io import BytesIO
from textwrap import fill

CHARTS = [
    ("Total", "Products by store", "#66539C", "Products_by_store"),
    ("Missing image", "Missing image", "#2378AE", "Missing_image"),
    ("Missing barcode", "Missing barcode", "#E58224", "Missing_barcode"),
    ("Missing either", "Missing either or both", "#228653", "Missing_either"),
]


def missing_either(frame):
    return int(missing_mask(frame, ["barcode", "image"]).any(axis=1).sum())


def _store_figure(store_report, inventory_by_store, charts=CHARTS):
    """Show product volume and three rates in the same store order, counting overlaps once."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    chart_data = store_report.copy()
    chart_data["Missing either"] = [
        missing_either(inventory_by_store[uid]) for uid in chart_data["uid"]
    ]
    metrics = ["Missing barcode", "Missing image", "Missing either"]
    totals = chart_data["Total"].replace(0, float("nan"))
    chart_data[metrics] = chart_data[metrics].div(totals, axis=0)
    chart_data = chart_data.sort_values("Missing either", ascending=False)
    labels = chart_data["shopName"].fillna(chart_data["uid"]).astype(str)

    products = [spec for spec in charts if spec[0] == "Total"]
    rates = [spec for spec in charts if spec[0] != "Total"]
    panels = [group for group in (rates, products) if group]
    fig, axes = plt.subplots(len(panels), 1, figsize=(max(14, len(labels) * 1.4), 9 if len(panels) > 1 else 5.6),
                             squeeze=False, layout="constrained")
    positions = range(len(labels))
    for ax, group in zip(axes.flat, panels):
        if group[0][0] == "Total":
            ax.bar(positions, chart_data["Total"], width=.55, color=group[0][2])
            ax.set_title("Products by store", loc="left", fontweight="bold")
            ax.set_ylabel("Products")
        else:
            width = .78 / len(group)
            for i, (metric, title, color, _) in enumerate(group):
                x = [j + (i - (len(group) - 1) / 2) * width for j in positions]
                values = chart_data[metric]
                bars = ax.bar(x, values.fillna(0), width=width * .95, color=color, label=title)
                if len(group) == 1:
                    ax.bar_label(bars, labels=["N/A" if v != v else f"{v:.1%}" for v in values],
                                 padding=3, fontsize=9)
            if len(group) > 1:
                ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=3, frameon=False)
                for j, total in enumerate(chart_data["Total"]):
                    if total == 0:
                        ax.text(j, .03, "N/A", ha="center")
            ax.set_title("Missing fields by store" if len(group) > 1 else group[0][1],
                         loc="left", fontweight="bold", pad=12)
            ax.set_ylabel("Share of products")
            ax.set_ylim(0, 1.05 if len(group) > 1 else 1.15)
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_xticks(positions, [fill(name, 17) for name in labels], fontsize=9)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DFE6EB")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors="#243B50")
        ax.margins(x=.02)
    return fig


def chart_png(report, inventory_by_store):
    import matplotlib.pyplot as plt

    with plt.ioff():
        fig = _store_figure(report, inventory_by_store)
        try:
            image = BytesIO()
            fig.savefig(image, format="png", dpi=150, facecolor="white")
            image.seek(0)
            return image
        finally:
            plt.close(fig)
