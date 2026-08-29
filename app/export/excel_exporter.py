from pathlib import Path
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    Alignment,
    PatternFill,
    Border,
    Side
)


EXPORT_DIR = Path("data/exports")


def ensure_export_directory():
    """
    Excel dosyalarının kaydedileceği
    klasörü oluşturur.
    """

    EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def normalize_activity(activity) -> str:
    """
    Etkinlik string veya dict olarak
    gelirse okunabilir metne dönüştürür.
    """

    if isinstance(activity, str):
        return activity

    if isinstance(activity, dict):

        activity_name = (
            activity.get("activity")
            or activity.get("title")
            or "Etkinlik"
        )

        description = activity.get(
            "description",
            ""
        )

        text = str(activity_name)

        if description:
            text += f": {description}"

        visual_aids = activity.get(
            "visual_aids"
        )

        if visual_aids:
            text += (
                f"\nGörsel destek: {visual_aids}"
            )

        return text

    return str(activity)


def list_to_text(items) -> str:
    """
    Liste içeriğini Excel hücresine
    uygun çok satırlı metne dönüştürür.
    """

    if not items:
        return "-"

    result = []

    for item in items:

        if isinstance(item, dict):
            result.append(
                normalize_activity(item)
            )
        else:
            result.append(str(item))

    return "\n".join(
        f"• {item}"
        for item in result
    )


def style_header(cell):
    """
    Başlık hücrelerinin görünümünü ayarlar.
    """

    cell.font = Font(
        bold=True,
        color="FFFFFF"
    )

    cell.fill = PatternFill(
        fill_type="solid",
        fgColor="4472C4"
    )

    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )


def export_plan_to_excel(
    plan: dict,
    filename_prefix: str = "ders_plani"
) -> str:
    """
    Normal veya uyarlanmış ders planını
    Excel dosyasına dönüştürür.
    """

    ensure_export_directory()

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "Ders Planı"

    # -----------------------------
    # PLAN BİLGİLERİ
    # -----------------------------

    sheet["A1"] = plan.get(
        "title",
        "EduGuide AI Ders Planı"
    )

    sheet["A1"].font = Font(
        bold=True,
        size=16
    )

    sheet.merge_cells(
        "A1:H1"
    )

    sheet["A1"].alignment = Alignment(
        horizontal="center",
        vertical="center"
    )

    sheet["A3"] = "Sınıf"
    sheet["B3"] = plan.get(
        "grade",
        "-"
    )

    sheet["A4"] = "Konu"
    sheet["B4"] = plan.get(
        "topic",
        "-"
    )

    sheet["A5"] = "Kaynak Sayfa"
    sheet["B5"] = plan.get(
        "source_page",
        "-"
    )

    info_end_row = 5

    support_need = plan.get(
        "student_support_need"
    )

    if support_need:

        sheet["A6"] = (
            "Eğitimsel Destek İhtiyacı"
        )

        sheet["B6"] = support_need

        sheet["B6"].alignment = Alignment(
            wrap_text=True,
            vertical="top"
        )

        info_end_row = 6

    for row in range(
        3,
        info_end_row + 1
    ):
        sheet.cell(
            row=row,
            column=1
        ).font = Font(
            bold=True
        )

    # -----------------------------
    # GENEL DESTEKLER
    # -----------------------------

    supports = plan.get(
        "general_supports",
        []
    )

    current_row = info_end_row + 2

    if supports:

        sheet.cell(
            row=current_row,
            column=1,
            value="Genel Öğretimsel Destekler"
        )

        sheet.cell(
            row=current_row,
            column=1
        ).font = Font(
            bold=True
        )

        sheet.cell(
            row=current_row + 1,
            column=1,
            value=list_to_text(supports)
        )

        sheet.merge_cells(
            start_row=current_row + 1,
            start_column=1,
            end_row=current_row + 1,
            end_column=8
        )

        sheet.cell(
            row=current_row + 1,
            column=1
        ).alignment = Alignment(
            wrap_text=True,
            vertical="top"
        )

        current_row += 3

    # -----------------------------
    # HAFTALIK PLAN TABLOSU
    # -----------------------------

    headers = [
        "Hafta",
        "Konu",
        "Kazanımlar",
        "Öğrenme Amacı",
        "Etkinlikler",
        "Öğretim Desteği",
        "Materyaller",
        "Değerlendirme"
    ]

    for column_index, header in enumerate(
        headers,
        start=1
    ):

        cell = sheet.cell(
            row=current_row,
            column=column_index,
            value=header
        )

        style_header(cell)

    thin_border = Border(
        left=Side(
            style="thin",
            color="BFBFBF"
        ),
        right=Side(
            style="thin",
            color="BFBFBF"
        ),
        top=Side(
            style="thin",
            color="BFBFBF"
        ),
        bottom=Side(
            style="thin",
            color="BFBFBF"
        )
    )

    weeks = plan.get(
        "weeks",
        []
    )

    for week in weeks:

        current_row += 1

        activities = (
            week.get(
                "adapted_activities"
            )
            or week.get(
                "activities"
            )
            or []
        )

        row_values = [
            week.get(
                "week",
                "-"
            ),
            week.get(
                "topic",
                "-"
            ),
            list_to_text(
                week.get(
                    "outcomes",
                    []
                )
            ),
            week.get(
                "objective",
                "-"
            ),
            list_to_text(
                activities
            ),
            week.get(
                "instruction_support",
                "-"
            ),
            list_to_text(
                week.get(
                    "materials",
                    []
                )
            ),
            week.get(
                "assessment",
                "-"
            )
        ]

        for column_index, value in enumerate(
            row_values,
            start=1
        ):

            cell = sheet.cell(
                row=current_row,
                column=column_index,
                value=value
            )

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

            cell.border = thin_border

    # -----------------------------
    # SÜTUN GENİŞLİKLERİ
    # -----------------------------

    column_widths = {
        "A": 10,
        "B": 25,
        "C": 22,
        "D": 35,
        "E": 45,
        "F": 35,
        "G": 30,
        "H": 35
    }

    for column, width in (
        column_widths.items()
    ):
        sheet.column_dimensions[
            column
        ].width = width

    sheet.freeze_panes = (
        f"A{current_row - len(weeks) + 1}"
    )

    # -----------------------------
    # DOSYAYI KAYDET
    # -----------------------------

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = (
        f"{filename_prefix}_{timestamp}.xlsx"
    )

    output_path = (
        EXPORT_DIR / filename
    )

    workbook.save(
        str(output_path)
    )

    return str(output_path)