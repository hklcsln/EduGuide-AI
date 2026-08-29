from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics


EXPORT_DIR = Path("data/exports")


def ensure_export_directory():
    EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def register_fonts():
    """
    Windows'taki Arial fontlarını kullanmaya çalışır.
    Türkçe karakter desteği için gereklidir.
    """

    regular_font = Path(
        "C:/Windows/Fonts/arial.ttf"
    )

    bold_font = Path(
        "C:/Windows/Fonts/arialbd.ttf"
    )

    if regular_font.exists():
        pdfmetrics.registerFont(
            TTFont(
                "EduGuideArial",
                str(regular_font)
            )
        )

    if bold_font.exists():
        pdfmetrics.registerFont(
            TTFont(
                "EduGuideArialBold",
                str(bold_font)
            )
        )


def get_font_name():
    """
    Arial bulunamazsa Helvetica kullanır.
    """

    if "EduGuideArial" in pdfmetrics.getRegisteredFontNames():
        return "EduGuideArial"

    return "Helvetica"


def get_bold_font_name():
    if "EduGuideArialBold" in pdfmetrics.getRegisteredFontNames():
        return "EduGuideArialBold"

    return "Helvetica-Bold"


def normalize_activity(activity) -> str:
    """
    Etkinlik bazen string bazen dict geliyor.
    İkisini de metne dönüştürür.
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
                f" Görsel destek: {visual_aids}"
            )

        return text

    return str(activity)


def build_styles():
    font_name = get_font_name()
    bold_font = get_bold_font_name()

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "EduGuideTitle",
        parent=styles["Title"],
        fontName=bold_font,
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        spaceAfter=16
    )

    heading_style = ParagraphStyle(
        "EduGuideHeading",
        parent=styles["Heading1"],
        fontName=bold_font,
        fontSize=13,
        leading=16,
        spaceBefore=10,
        spaceAfter=6
    )

    subheading_style = ParagraphStyle(
        "EduGuideSubheading",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=11,
        leading=14,
        spaceBefore=7,
        spaceAfter=4
    )

    body_style = ParagraphStyle(
        "EduGuideBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=10,
        leading=14,
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        "EduGuideBullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-7,
        bulletIndent=5,
        spaceAfter=3
    )

    return {
        "title": title_style,
        "heading": heading_style,
        "subheading": subheading_style,
        "body": body_style,
        "bullet": bullet_style
    }


def add_info_table(
    story: list,
    plan: dict,
    styles: dict
):
    info_rows = [
        [
            Paragraph(
                "<b>Sınıf</b>",
                styles["body"]
            ),
            Paragraph(
                str(plan.get("grade", "-")),
                styles["body"]
            )
        ],
        [
            Paragraph(
                "<b>Konu</b>",
                styles["body"]
            ),
            Paragraph(
                str(plan.get("topic", "-")),
                styles["body"]
            )
        ],
        [
            Paragraph(
                "<b>Kaynak Sayfa</b>",
                styles["body"]
            ),
            Paragraph(
                str(
                    plan.get(
                        "source_page",
                        "-"
                    )
                ),
                styles["body"]
            )
        ]
    ]

    support_need = plan.get(
        "student_support_need"
    )

    if support_need:
        info_rows.append(
            [
                Paragraph(
                    "<b>Eğitimsel Destek İhtiyacı</b>",
                    styles["body"]
                ),
                Paragraph(
                    str(support_need),
                    styles["body"]
                )
            ]
        )

    table = Table(
        info_rows,
        colWidths=[
            130,
            365
        ]
    )

    table.setStyle(
        TableStyle(
            [
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.whitesmoke
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                )
            ]
        )
    )

    story.append(table)
    story.append(Spacer(1, 12))


def add_general_supports(
    story: list,
    plan: dict,
    styles: dict
):
    supports = plan.get(
        "general_supports",
        []
    )

    if not supports:
        return

    story.append(
        Paragraph(
            "Genel Öğretimsel Destekler",
            styles["heading"]
        )
    )

    for support in supports:
        story.append(
            Paragraph(
                f"- {support}",
                styles["bullet"]
            )
        )


def add_week(
    story: list,
    week: dict,
    styles: dict
):
    week_number = week.get(
        "week",
        "-"
    )

    topic = week.get(
        "topic",
        "Konu belirtilmedi"
    )

    story.append(
        Paragraph(
            f"{week_number}. Hafta - {topic}",
            styles["heading"]
        )
    )

    story.append(
        Paragraph(
            "Kazanımlar",
            styles["subheading"]
        )
    )

    outcomes = week.get(
        "outcomes",
        []
    )

    if outcomes:
        for outcome in outcomes:
            story.append(
                Paragraph(
                    f"- {outcome}",
                    styles["bullet"]
                )
            )
    else:
        story.append(
            Paragraph(
                "Kazanım belirtilmedi.",
                styles["body"]
            )
        )

    story.append(
        Paragraph(
            "Öğrenme Amacı",
            styles["subheading"]
        )
    )

    story.append(
        Paragraph(
            str(
                week.get(
                    "objective",
                    "-"
                )
            ),
            styles["body"]
        )
    )

    activities = (
        week.get("adapted_activities")
        or week.get("activities")
        or []
    )

    story.append(
        Paragraph(
            "Etkinlikler",
            styles["subheading"]
        )
    )

    if activities:

        for activity in activities:

            activity_text = normalize_activity(
                activity
            )

            story.append(
                Paragraph(
                    f"- {activity_text}",
                    styles["bullet"]
                )
            )

    else:
        story.append(
            Paragraph(
                "Etkinlik belirtilmedi.",
                styles["body"]
            )
        )

    instruction_support = week.get(
        "instruction_support"
    )

    if instruction_support:

        story.append(
            Paragraph(
                "Öğretim Desteği",
                styles["subheading"]
            )
        )

        story.append(
            Paragraph(
                str(instruction_support),
                styles["body"]
            )
        )

    materials = week.get(
        "materials",
        []
    )

    if materials:

        story.append(
            Paragraph(
                "Materyaller",
                styles["subheading"]
            )
        )

        for material in materials:

            story.append(
                Paragraph(
                    f"- {material}",
                    styles["bullet"]
                )
            )

    story.append(
        Paragraph(
            "Değerlendirme",
            styles["subheading"]
        )
    )

    story.append(
        Paragraph(
            str(
                week.get(
                    "assessment",
                    "-"
                )
            ),
            styles["body"]
        )
    )

    story.append(
        Spacer(
            1,
            8
        )
    )


def export_plan_to_pdf(
    plan: dict,
    filename_prefix: str = "ders_plani"
) -> str:
    """
    Normal veya uyarlanmış ders planını
    PDF dosyasına dönüştürür.
    """

    ensure_export_directory()

    register_fonts()

    styles = build_styles()

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = (
        f"{filename_prefix}_{timestamp}.pdf"
    )

    output_path = EXPORT_DIR / filename

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45,
        title=str(
            plan.get(
                "title",
                "EduGuide AI Ders Planı"
            )
        )
    )

    story = []

    title = plan.get(
        "title",
        "EduGuide AI Ders Planı"
    )

    story.append(
        Paragraph(
            str(title),
            styles["title"]
        )
    )

    add_info_table(
        story=story,
        plan=plan,
        styles=styles
    )

    add_general_supports(
        story=story,
        plan=plan,
        styles=styles
    )

    weeks = plan.get(
        "weeks",
        []
    )

    for week in weeks:

        add_week(
            story=story,
            week=week,
            styles=styles
        )

    document.build(story)

    return str(output_path)