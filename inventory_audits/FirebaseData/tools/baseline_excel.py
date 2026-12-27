"""Create the baseline Excel report from the collection counts."""
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from openpyxl.drawing.image import Image
from .baseline_charts import METRICS, baseline_png


def export_baseline(report, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "SARVA Inventory Data Quality Audit.xlsx"
    template = Path(__file__).with_name("baseline_template.xlsx")
    book = load_workbook(template)
    sheet = book["Inventory completeness"]
    counts = report.set_index("Collection")
    for col in (2, 4):
        record = counts.loc[sheet.cell(3, col).value]
        total = int(record["Total"])
        sheet.cell(4, col).value = total
        for row, metric in enumerate(METRICS, 5):
            count = int(record[metric])
            sheet.cell(row, col).value = count
            sheet.cell(row, col + 1).value = count / total if total else None
    # Replace only the report graphic anchored at A15.
    for drawings in (sheet._charts, sheet._images):
        drawings[:] = [item for item in drawings
                       if (item.anchor._from.col, item.anchor._from.row) != (0, 14)]
    graphic = Image(baseline_png(report))
    title = "Baseline chart"
    chart = book[title] if title in book else book.create_sheet(title)
    chart.sheet_view.showGridLines = False
    chart.sheet_properties.tabColor = "087F79"
    chart._images[:] = [img for img in chart._images
                        if (img.anchor._from.col, img.anchor._from.row) != (1, 1)]
    graphic.width, graphic.height = 920, 460
    chart.add_image(graphic, "B2")
    chart.print_area = "A1:Q26"
    chart.page_setup.orientation = "landscape"
    chart.sheet_properties.pageSetUpPr.fitToPage = True
    chart.page_setup.fitToWidth = chart.page_setup.fitToHeight = 1
    buffer = BytesIO()
    book.save(buffer)
    output.write_bytes(buffer.getvalue())
    return output
