"""Weekly allocations from Central, laid out one depot per worksheet."""

import re
from datetime import date
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

HEADER = 7
NAVY, BLUE = "233B50", "336B87"
BODY = Font(name="Helvetica Neue", size=10, color=NAVY)
BOLD = Font(name="Helvetica Neue", size=10, bold=True, color=NAVY)


def _sheet(sheet, weeks, skus):
    last = get_column_letter(len(skus) + 3)
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = f"C{HEADER + 1}"
    sheet.column_dimensions["A"].width = 2.83
    sheet.column_dimensions["B"].width = 19
    sheet.column_dimensions[last].width = 15
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
    sheet.print_title_rows = f"1:{HEADER}"
    sheet.page_margins = PageMargins(left=0.25, right=0.25, top=0.25, bottom=0.25)

    sheet.row_dimensions[2].height = 23
    sheet.row_dimensions[4].height = sheet.row_dimensions[6].height = 6
    sheet.merge_cells(f"B2:{last}2")
    sheet["B2"] = "Weekly depot allocations"
    sheet["B2"].font = Font(name="Helvetica Neue", size=14, bold=True, color=NAVY)
    for cell in sheet[2][1:]:
        cell.border = Border(bottom=Side(style="thin", color="BFD2DE"))
        cell.alignment = Alignment(vertical="center")
    sheet["B3"] = sheet.title
    sheet["B3"].font = BOLD
    sheet.merge_cells(f"B5:{last}5")
    sheet["B5"] = "Planned cases from Central by item. Each week runs from Monday to Sunday."
    sheet["B5"].font = Font(name="Helvetica Neue", size=10, italic=True, color=BLUE)
    for row in (2, 3, 5):
        sheet.cell(row, 2).alignment = Alignment(horizontal="left", vertical="center")

    sheet.row_dimensions[HEADER].height = 14
    for col, label in enumerate(["Week of", *skus, "Total"], 2):
        header = sheet.cell(HEADER, col, label)
        if 2 < col < len(skus) + 3:
            sheet.column_dimensions[header.column_letter].width = 11
        header.font = BOLD
        header.alignment = Alignment(horizontal="center", vertical="center")
        header.fill = PatternFill("solid", fgColor="F2F2F2")

    end = get_column_letter(len(skus) + 2)
    for row, (week, orders) in enumerate(weeks.items(), HEADER + 1):
        sheet.row_dimensions[row].height = 14
        sheet.cell(row, 2, date.fromisoformat(week)).number_format = "dd mmm yyyy"
        for col, sku in enumerate(skus, 3):
            sheet.cell(row, col, orders[sku])
        sheet[f"{last}{row}"] = f"=SUM(C{row}:{end}{row})"
        for cell in sheet[row][1:]:
            total = cell.column_letter == last
            cell.font = BOLD if total else BODY
            if cell.column != 2:
                cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="right", vertical="center")
            if total or row % 2:
                cell.fill = PatternFill("solid", fgColor="E0EDF2" if total else "F3F7FA")


def _save(book: Workbook, path: Path) -> None:
    # openpyxl stamps both document properties and ZIP members at save time.
    buffer = BytesIO()
    book.save(buffer)
    with ZipFile(buffer) as source, ZipFile(path, "w") as target:
        for member in source.namelist():
            contents = source.read(member)
            if member == "docProps/core.xml":
                contents = re.sub(
                    rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", b"2000-01-01T00:00:00Z", contents
                )
            # Keep Excel's defaults consistent with the formatted cells on each tab.
            elif member == "xl/theme/theme1.xml":
                contents = re.sub(
                    rb'<a:latin typeface="[^"]+"', b'<a:latin typeface="Helvetica Neue"', contents
                )
            elif member == "xl/styles.xml":
                contents = re.sub(
                    rb'<name val="[^"]+"', b'<name val="Helvetica Neue"', contents, count=1
                )
                contents = re.sub(
                    rb"(<cell(?:Style)?Xfs[^>]*><xf [^>]+?)/>",
                    rb'\1 applyAlignment="1"><alignment vertical="center"/></xf>',
                    contents,
                )
            target.writestr(ZipInfo(member), contents, compress_type=ZIP_DEFLATED)


def write_allocations(path: Path, rows: list[tuple]) -> None:
    """Pivot the weekly plan. Preserve depot, week and item order."""
    plan = {}
    skus = list(dict.fromkeys(row[2] for row in rows))
    for week, depot, sku, cases in rows:
        orders = plan.setdefault(depot, {}).setdefault(week, {})
        if sku in orders:
            raise ValueError(f"Duplicate allocation for {week} {depot} {sku}")
        orders[sku] = cases

    book = Workbook()
    book.remove(book.active)
    book.calculation.calcMode = "autoNoTable"
    book.calculation.iterate = True
    book.calculation.iterateCount, book.calculation.iterateDelta = 100, 0.001
    for depot, weeks in plan.items():
        _sheet(book.create_sheet(depot), weeks, skus)
    _save(book, path)


def read_allocations(path: Path) -> list[tuple]:
    """Unpivot the plan, ignoring the display total and any cached formula values."""
    book = load_workbook(path, read_only=True, data_only=True)
    rows = []
    try:
        for sheet in book:
            records = sheet.iter_rows(min_row=HEADER, min_col=2, values_only=True)
            label, *skus, total = next(records)
            if label != "Week of" or total != "Total" or len(set(skus)) != len(skus):
                raise ValueError(f"Invalid allocation headers on {sheet.title}")
            seen = set()
            for monday, *amounts, _ in records:
                if not isinstance(monday, date) or monday.weekday() != 0:
                    raise ValueError(f"Expected a Monday on {sheet.title}, got {monday}")
                week = monday.strftime("%Y-%m-%d")
                if week in seen:
                    raise ValueError(f"Duplicate week {week} on {sheet.title}")
                seen.add(week)
                for sku, cases in zip(skus, amounts, strict=True):
                    if not isinstance(cases, int) or cases < 0:
                        raise ValueError(f"Invalid allocation for {week} {sheet.title} {sku}")
                    rows.append((week, sheet.title, sku, cases))
    finally:
        book.close()
    return sorted(rows, key=lambda row: row[0])
