"""Order metrics for the orders workbook."""
from openpyxl.styles import Font, PatternFill, Alignment
from io import BytesIO
from pathlib import Path

import pandas as pd
from google.cloud.firestore_v1.base_query import FieldFilter, Or
from openpyxl import Workbook

from .inventory import run_query


def order_query(db):
    return db.collection("orders").where(filter=Or([
        FieldFilter("customerName_lc", "<", "[test]"),
        FieldFilter("customerName_lc", ">=", "[test^"),
    ]))


def load_received_orders(db, cutoff):
    fields = ["vendorName", "customerEmail", "delivered_at", "picked_up_at_ts", "lineItemIDs"]
    frame = run_query(order_query(db).select(fields)).reindex(columns=fields)
    pickup = pd.to_datetime(frame["picked_up_at_ts"], unit="s", utc=True, errors="coerce")
    delivery = pd.to_datetime(frame["delivered_at"], utc=True, errors="coerce")
    return frame.loc[(pickup >= cutoff) | (delivery >= cutoff)].copy()


def emails(rows):
    return rows["customerEmail"].astype("string").str.strip().str.lower().replace("", pd.NA)


def vendor_summary(rows):
    return (rows.assign(email_key=emails(rows))
            .groupby("vendorName", dropna=False, as_index=False)
            .agg(order_count=("email_key", "size"), unique_customers=("email_key", "nunique"))
            .sort_values("order_count", ascending=False, ignore_index=True))


def _chart(labels, counts, customers, metric):
    from textwrap import fill
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    with plt.ioff():
        fig, ax = plt.subplots(figsize=(max(11, 1.65 * len(labels)), 5), layout="constrained")
        positions = range(len(labels))
        for offset, values, title, color in [
            (-.19, counts, metric, "#21577B"),
            (.19, customers, "Unique customers", "#0B897B"),
        ]:
            bars = ax.bar([x + offset for x in positions], values, width=.36,
                          label=title, color=color)
            ax.bar_label(bars, padding=3, fontsize=10)
        ax.set_xticks(positions, [fill(str(name), 19) for name in labels], fontsize=9)
        ax.set_ylim(0, max([1, *counts]) * 1.2)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis="y", color="#DFE6EB")
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5)
        ax.set_title("Orders by vendor" if metric == "Orders" else "Repeat items by inventory name",
                     loc="left", pad=12, fontweight="bold", color="#173650")
        ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, frameon=False)
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        return buf.getvalue()


def _summary_sheet(sheet, summary, total, unique, cutoff, items=False):
    from openpyxl.drawing.image import Image

    metric = "Item appearances" if items else "Orders"
    count = "item_count" if items else "order_count"
    labels = (summary["itemName"].fillna(summary["lineItemID"]) if items
              else summary["vendorName"].fillna("Unknown vendor"))
    last = "D" if items else "C"
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "B4"
    for col, width in zip("ABCD", (60, 24, 26, 32)):
        sheet.column_dimensions[col].width = width

    def row(values, color, bold=False, merged=False):
        sheet.append(values)
        i = sheet.max_row
        sheet.row_dimensions[i].height = 34 if merged else 24
        if merged:
            sheet.merge_cells(f"A{i}:{last}{i}")
        for cell in sheet[i]:
            cell.fill = PatternFill("solid", fgColor=color)
            cell.font = Font(name="Calibri", size=16 if i == 1 else 11,
                             bold=bold, color="FFFFFF" if bold else "173650")
            cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1,
                                       horizontal="left" if cell.column == 1 else "right")
        for cell in sheet[i]:
            if isinstance(cell.value, str):
                cell.data_type = "s"

    row(["SARVA  |  " + sheet.title], "173650", True, True)
    row([f"Picked up or delivered from {cutoff:%B %d, %Y} onward (Eastern time). Excludes [test] orders."], "EDF4F8", merged=True)
    headers = ["Item name" if items else "Vendor", metric, "Unique customers"]
    row(headers + (["Item ID"] if items else []), "21577B", True)
    for i, (_, record) in enumerate(summary.iterrows()):
        values = [labels.iloc[i], int(record[count]), int(record["unique_customers"])]
        row(values + ([record["lineItemID"]] if items else []), "EFF6FA" if i % 2 == 0 else "FFFFFF")
        sheet.row_dimensions[sheet.max_row].height = 34
    sheet.auto_filter.ref = f"A3:{last}{sheet.max_row}"
    row(["All repeat items" if items else "All vendors", total, unique] + ([""] if items else []), "087F79", True)
    note = ("Only item IDs appearing at least twice are shown. Each order line counts once. " if items else "")
    row([note + "Customers are counted by nonblank email. The total counts each email once across all rows shown."], "EDF4F8", merged=True)
    png = _chart(labels, summary[count], summary["unique_customers"], metric)
    graphic = Image(BytesIO(png))
    ratio = graphic.height / graphic.width
    graphic.width = 940 if items else 750
    graphic.height = round(graphic.width * ratio)
    sheet.add_image(graphic, f"A{sheet.max_row + 2}")


def export_orders(rows, folder, items_ordered, item_counts, cutoff):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    book.active.title = "Orders by vendor"
    _summary_sheet(book.active, vendor_summary(rows), len(rows), emails(rows).nunique(), cutoff)
    included = items_ordered[items_ordered["lineItemID"].isin(item_counts["lineItemID"])]
    _summary_sheet(book.create_sheet("Repeat items"), item_counts, len(included),
                           emails(included).nunique(), cutoff, items=True)
    output = folder / "Orders.xlsx"
    buffer = BytesIO()
    book.save(buffer)
    output.write_bytes(buffer.getvalue())
    return output
