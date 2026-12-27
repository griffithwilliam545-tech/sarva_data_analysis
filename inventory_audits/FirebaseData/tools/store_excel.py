"""Export the store report using the baseline workbook styles."""
from pathlib import Path
from copy import copy
from io import BytesIO
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from openpyxl.drawing.image import Image
from .store_charts import chart_png


def render_report(report, inventory_by_store):
    book = load_workbook(Path(__file__).with_name("baseline_template.xlsx"))
    template = book["Inventory completeness"]
    sheet = book.create_sheet("Quality_perStore")
    sheet.sheet_view.showGridLines = False
    sheet.sheet_view.zoomScale = 80
    sheet.freeze_panes = "B4"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 1

    def write_row(values, style_row, merged=False):
        sheet.append(values)
        i = sheet.max_row
        sheet.row_dimensions[i].height = template.row_dimensions[style_row].height
        for j, value in enumerate(values, 1):
            col = 1 if j == 1 or j == 11 else 3 if j in (4, 6, 8, 10) else 2
            cell = sheet.cell(i, j)
            cell._style = copy(template.cell(style_row, col)._style)
            if isinstance(value, str):
                cell.data_type = "s"
        if merged:
            sheet.merge_cells(f"A{i}:K{i}")

    write_row(["SARVA  |  Inventory Data Quality Audit by Store"], 1, True)
    write_row(["Source: Firestore  /  desi-bazaar-a1dd8  /  inventory  /  Quality_perStore.ipynb"], 2, True)
    metrics = ["Missing barcode", "Missing name", "Missing image", "Any missing"]
    headers = ["Shop name", "Products"]
    for metric in metrics:
        headers.extend([metric, "% of total"])
    headers.append("Vendor UID")
    write_row(headers, 3)
    for j, width in enumerate([54, 13, 23, 15, 21, 15, 21, 15, 20, 15, 39], 1):
        sheet.column_dimensions[get_column_letter(j)].width = width

    def data_row(name, counts, uid, style):
        total = int(counts["Total"])
        values = [name, total]
        for metric in metrics:
            count = int(counts[metric])
            values.extend([count, count / total if total else None])
        write_row(values + [uid], style)

    for i, record in enumerate(report.to_dict("records")):
        data_row(record["shopName"], record, record["uid"], 5 + i % 2)
    sheet.auto_filter.ref = f"A3:K{sheet.max_row}"
    data_row("Included stores", report[["Total", *metrics]].sum(), None, 8)
    sheet.append([None])
    write_row(["Searching Methods"], 10, True)
    write_row(["The audit matched inventory.vendorID to vendors.uid. Missing fields include absent values, Firestore nulls, numeric NaN, empty strings and whitespace."], 11, True)
    write_row([template["A12"].value], 12, True)
    write_row(["Each percentage uses the store's inventory count. Blank percentages indicate no inventory. Any missing counts each item once. Totals exclude Shahir's Shop, Sarva Test Store, Roland's Shop and asdsa."], 13, True)
    for tab in list(book):
        if tab != sheet:
            book.remove(tab)
    sheet.title = "Quality_perStore"
    book.active = sheet
    charts = book.create_sheet("Store charts")
    charts.sheet_view.showGridLines = False
    charts.sheet_view.zoomScale = 80
    charts.sheet_properties.tabColor = "087F79"
    charts.sheet_properties.pageSetUpPr.fitToPage = True
    charts.page_setup.orientation = "landscape"
    charts.page_setup.fitToWidth = charts.page_setup.fitToHeight = 1
    image = Image(chart_png(report, inventory_by_store))
    image.height = round(image.height * 1400 / image.width)
    image.width = 1400
    charts.add_image(image, "A1")
    charts.print_area = f"A1:V{image.height // 20 + 2}"
    sheet["A2"].value += "     |     See Store charts tab"
    buffer = BytesIO()
    book.save(buffer)
    buffer.seek(0)
    check = load_workbook(buffer)
    actual = check["Quality_perStore"].cell(len(report) + 4, 2).value
    expected = report["Total"].sum()
    if actual != expected:
        raise ValueError(f"Excel product total is {actual}, expected {expected}.")
    if len(check["Store charts"]._images) != 1:
        raise ValueError("Expected one chart image on Store charts.")
    return buffer.getvalue()


def export_store_report(report, folder, inventory_by_store):
    output = Path(folder) / "Quality_perStore.xlsx"
    output.parent.mkdir(parents=True, exist_ok=True)
    data = render_report(report, inventory_by_store)
    output.write_bytes(data)
    return output
