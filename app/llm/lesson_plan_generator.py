import json

from app.llm.foundry_service import initialize_foundry
import app.llm.foundry_service as foundry_service


def validate_lesson_plan(data: dict) -> tuple[bool, str]:
    """
    Oluşturulan ders planının temel yapısını kontrol eder.
    """

    required_keys = [
        "title",
        "grade",
        "topic",
        "weeks"
    ]

    for key in required_keys:
        if key not in data:
            return False, f"Eksik alan: {key}"

    if not isinstance(data["weeks"], list):
        return False, "weeks alanı liste olmalı."

    if not data["weeks"]:
        return False, "En az 1 haftalık plan bulunmalı."

    for index, week in enumerate(data["weeks"], start=1):

        required_week_keys = [
            "week",
            "topic",
            "outcomes",
            "objective",
            "activities",
            "assessment"
        ]

        for key in required_week_keys:
            if key not in week:
                return (
                    False,
                    f"{index}. haftada eksik alan: {key}"
                )

        if not isinstance(week["outcomes"], list):
            return (
                False,
                f"{index}. haftanın outcomes alanı liste olmalı."
            )

        if not isinstance(week["activities"], list):
            return (
                False,
                f"{index}. haftanın activities alanı liste olmalı."
            )

    return True, "OK"


def create_lesson_plan_prompt(
    query: str,
    outcomes: list[dict],
    week_count: int,
    source_page: int,
    previous_error: str = ""
) -> str:
    """
    Yıllık/haftalık ders planı üretmek için prompt oluşturur.
    """

    outcome_text = ""

    for outcome in outcomes:
        outcome_text += (
            f"- {outcome['code']}: "
            f"{outcome['description']}\n"
        )

    retry_text = ""

    if previous_error:
        retry_text = f"""
ÖNCEKİ DENEME REDDEDİLDİ.

Sebep:
{previous_error}

Yeni planda bu hatayı tekrarlama.
"""

    return f"""
Sen EduGuide AI adlı bir öğretmen asistanısın.

Aşağıdaki müfredat kazanımlarına göre
5. sınıf düzeyinde bir ders planı oluştur.

Konu / kullanıcı isteği:
{query}

Hafta sayısı:
{week_count}

Kaynak sayfa:
{source_page}

KAZANIMLAR:

{outcome_text}

{retry_text}

ZORUNLU KURALLAR:

1. Yalnızca verilen kazanımları kullan.
2. Müfredatta bulunmayan kazanım uydurma.
3. Plan tam {week_count} hafta içersin.
4. Kazanımları haftalara mantıklı sırayla dağıt.
5. Bir kazanım gerektiğinde birden fazla haftada desteklenebilir.
6. Her hafta için açık bir konu başlığı oluştur.
7. Her hafta için kısa ve anlaşılır bir öğrenme amacı yaz.
8. Etkinlikler 5. sınıf düzeyine uygun olsun.
9. Etkinlikler uygulanabilir ve sınıf ortamına uygun olsun.
10. Gereksiz karmaşık araç veya teknoloji önerme.
11. Her hafta en az 2 etkinlik öner.
12. Her hafta için uygun bir değerlendirme yöntemi belirt.
13. Değerlendirme kazanımla uyumlu olsun.
14. Kazanım kodlarını değiştirme.
15. Verilen kazanımlar dışında yeni kod üretme.
16. Sade ve doğal Türkçe kullan.
17. Yalnızca geçerli JSON döndür.
18. Markdown kullanma.
19. JSON dışında hiçbir açıklama yazma.

JSON biçimi:

{{
  "title": "Ders planı başlığı",
  "grade": 5,
  "topic": "{query}",
  "source_page": {source_page},
  "weeks": [
    {{
      "week": 1,
      "topic": "Haftanın konusu",
      "outcomes": [
        "BT.5.5.1.12"
      ],
      "objective": "Öğrenme amacı",
      "activities": [
        "Etkinlik 1",
        "Etkinlik 2"
      ],
      "assessment": "Değerlendirme yöntemi"
    }}
  ]
}}
"""


def generate_lesson_plan(
    query: str,
    outcomes: list[dict],
    week_count: int,
    source_page: int,
    max_attempts: int = 2
) -> dict:
    """
    Verilen kazanımlara göre haftalık ders planı üretir.
    """

    initialize_foundry()

    previous_error = ""

    for attempt in range(1, max_attempts + 1):

        prompt = create_lesson_plan_prompt(
            query=query,
            outcomes=outcomes,
            week_count=week_count,
            source_page=source_page,
            previous_error=previous_error
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "Verilen müfredat kazanımlarına göre "
                    "uygulanabilir ders planları oluştur. "
                    "Yalnızca tek bir geçerli JSON nesnesi döndür."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        answer_parts = []

        try:
            for chunk in (
                foundry_service
                ._client
                .complete_streaming_chat(messages)
            ):
                if not chunk.choices:
                    continue

                text = chunk.choices[0].delta.content

                if text:
                    answer_parts.append(text)

        except Exception as error:
            return {
                "success": False,
                "error": "Ders planı üretilirken model hatası oluştu.",
                "detail": str(error)
            }

        raw_answer = "".join(answer_parts).strip()

        raw_answer = (
            raw_answer
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

        try:
            data = json.loads(raw_answer)

        except json.JSONDecodeError:
            previous_error = "Model geçerli JSON üretmedi."
            continue

        valid, validation_message = validate_lesson_plan(
            data=data
        )

        if valid:
            data["attempt"] = attempt
            return data

        previous_error = validation_message

    return {
        "success": False,
        "error": (
            f"{max_attempts} denemede geçerli "
            "ders planı üretilemedi."
        ),
        "last_error": previous_error
    }