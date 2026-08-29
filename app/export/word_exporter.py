from pathlib import Path
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Pt


EXPORT_DIR = Path("data/exports")


def ensure_export_directory():
    """
    Word dosyalarının kaydedileceği klasörü oluşturur.
    """

    EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def set_default_font(document: Document):
    """
    Belgedeki Normal stilinin varsayılan
    yazı tipini ve boyutunu ayarlar.
    """

    style = document.styles["Normal"]

    style.font.name = "Arial"
    style.font.size = Pt(11)


def add_title(
    document: Document,
    title: str
):
    """
    Belge başlığını ekler.
    """

    paragraph = document.add_paragraph()

    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run(title)

    run.bold = True
    run.font.size = Pt(16)


def add_info_table(
    document: Document,
    plan: dict
):
    """
    Planın temel bilgilerini tablo halinde ekler.
    """

    table = document.add_table(
        rows=0,
        cols=2
    )

    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    info_rows = [
        (
            "Sınıf",
            str(plan.get("grade", "-"))
        ),
        (
            "Konu",
            str(plan.get("topic", "-"))
        ),
        (
            "Kaynak Sayfa",
            str(plan.get("source_page", "-"))
        )
    ]

    if plan.get("student_support_need"):
        info_rows.append(
            (
                "Eğitimsel Destek İhtiyacı",
                str(
                    plan.get(
                        "student_support_need"
                    )
                )
            )
        )

    for label, value in info_rows:

        row_cells = table.add_row().cells

        row_cells[0].text = label
        row_cells[1].text = value

        row_cells[0].paragraphs[0].runs[0].bold = True


def normalize_activity(
    activity
) -> str:
    """
    Model etkinliği bazen string,
    bazen JSON nesnesi olarak döndürüyor.

    Bu fonksiyon her ikisini de
    Word'e uygun metne çevirir.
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

        text = activity_name

        if description:
            text += f": {description}"

        visual_aids = activity.get(
            "visual_aids"
        )

        if visual_aids:
            text += (
                f" Görsel destek: "
                f"{visual_aids}"
            )

        return text

    return str(activity)


def add_general_supports(
    document: Document,
    plan: dict
):
    """
    Uyarlanmış plandaki genel destekleri ekler.
    """

    supports = plan.get(
        "general_supports",
        []
    )

    if not supports:
        return

    document.add_heading(
        "Genel Öğretimsel Destekler",
        level=1
    )

    for support in supports:

        document.add_paragraph(
            str(support),
            style="List Bullet"
        )


def add_week(
    document: Document,
    week: dict
):
    """
    Tek haftalık plan bilgisini Word'e ekler.
    """

    week_number = week.get(
        "week",
        "-"
    )

    topic = week.get(
        "topic",
        "Konu belirtilmedi"
    )

    document.add_heading(
        f"{week_number}. Hafta - {topic}",
        level=1
    )

    outcomes = week.get(
        "outcomes",
        []
    )

    document.add_heading(
        "Kazanımlar",
        level=2
    )

    if outcomes:

        for outcome in outcomes:
            document.add_paragraph(
                str(outcome),
                style="List Bullet"
            )

    else:
        document.add_paragraph(
            "Kazanım belirtilmedi."
        )

    document.add_heading(
        "Öğrenme Amacı",
        level=2
    )

    document.add_paragraph(
        str(
            week.get(
                "objective",
                "-"
            )
        )
    )

    activities = (
        week.get("adapted_activities")
        or week.get("activities")
        or []
    )

    document.add_heading(
        "Etkinlikler",
        level=2
    )

    if activities:

        for activity in activities:

            activity_text = normalize_activity(
                activity
            )

            document.add_paragraph(
                activity_text,
                style="List Bullet"
            )

    else:
        document.add_paragraph(
            "Etkinlik belirtilmedi."
        )

    instruction_support = week.get(
        "instruction_support"
    )

    if instruction_support:

        document.add_heading(
            "Öğretim Desteği",
            level=2
        )

        document.add_paragraph(
            str(instruction_support)
        )

    materials = week.get(
        "materials",
        []
    )

    if materials:

        document.add_heading(
            "Materyaller",
            level=2
        )

        for material in materials:

            document.add_paragraph(
                str(material),
                style="List Bullet"
            )

    document.add_heading(
        "Değerlendirme",
        level=2
    )

    document.add_paragraph(
        str(
            week.get(
                "assessment",
                "-"
            )
        )
    )


def export_plan_to_word(
    plan: dict,
    filename_prefix: str = "ders_plani"
) -> str:
    """
    Normal veya uyarlanmış ders planını
    Word dosyasına dönüştürür.

    Oluşturulan dosyanın yolunu döndürür.
    """

    ensure_export_directory()

    document = Document()

    set_default_font(document)

    title = plan.get(
        "title",
        "EduGuide AI Ders Planı"
    )

    add_title(
        document=document,
        title=title
    )

    document.add_paragraph()

    add_info_table(
        document=document,
        plan=plan
    )

    document.add_paragraph()

    add_general_supports(
        document=document,
        plan=plan
    )

    weeks = plan.get(
        "weeks",
        []
    )

    for week in weeks:

        add_week(
            document=document,
            week=week
        )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = (
        f"{filename_prefix}_{timestamp}.docx"
    )

    output_path = EXPORT_DIR / filename

    document.save(
        str(output_path)
    )

    return str(output_path)