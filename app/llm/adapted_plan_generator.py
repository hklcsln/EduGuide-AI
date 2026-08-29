import json

from app.llm.foundry_service import initialize_foundry
import app.llm.foundry_service as foundry_service


def distribute_outcomes(
    outcomes: list[dict],
    week_count: int
) -> list[list[dict]]:
    """
    Kazanımları haftalara sıralı ve dengeli biçimde dağıtır.
    """

    weeks = [[] for _ in range(week_count)]

    if not outcomes:
        return weeks

    base_count = len(outcomes) // week_count
    extra = len(outcomes) % week_count

    start = 0

    for week_index in range(week_count):

        count = base_count

        if week_index < extra:
            count += 1

        if count > 0:
            weeks[week_index] = outcomes[
                start:start + count
            ]

            start += count

    # Hafta sayısı kazanım sayısından fazlaysa
    # boş haftalara en yakın kazanımı tekrar ata.
    for week_index in range(week_count):

        if not weeks[week_index]:

            source_index = min(
                week_index,
                len(outcomes) - 1
            )

            weeks[week_index] = [
                outcomes[source_index]
            ]

    return weeks


def validate_week(
    data: dict,
    allowed_outcome_codes: set[str]
) -> tuple[bool, str]:
    """
    Tek haftalık uyarlanmış planı kontrol eder.
    """

    required_keys = [
        "week",
        "topic",
        "outcomes",
        "objective",
        "adapted_activities",
        "instruction_support",
        "materials",
        "assessment"
    ]

    for key in required_keys:
        if key not in data:
            return False, f"Eksik alan: {key}"

    if not isinstance(data["outcomes"], list):
        return False, "outcomes alanı liste olmalı."

    if not isinstance(
        data["adapted_activities"],
        list
    ):
        return (
            False,
            "adapted_activities alanı liste olmalı."
        )

    if not isinstance(data["materials"], list):
        return False, "materials alanı liste olmalı."

    if len(data["adapted_activities"]) < 2:
        return (
            False,
            "En az 2 uyarlanmış etkinlik olmalı."
        )

    returned_codes = set(
        str(code).strip()
        for code in data["outcomes"]
    )

    if not returned_codes.issubset(
        allowed_outcome_codes
    ):
        return (
            False,
            "Model verilen kazanımlar dışında "
            "kazanım kullandı."
        )

    return True, "OK"


def create_week_prompt(
    query: str,
    outcomes: list[dict],
    support_need: str,
    week_number: int,
    week_count: int,
    source_page: int,
    previous_error: str = ""
) -> str:
    """
    Sadece tek haftalık plan için
    kısa bir prompt oluşturur.
    """

    outcomes_text = ""

    for outcome in outcomes:
        outcomes_text += (
            f"- {outcome['code']}: "
            f"{outcome['description']}\n"
        )

    retry_text = ""

    if previous_error:
        retry_text = f"""
ÖNCEKİ DENEME REDDEDİLDİ.

Sebep:
{previous_error}

Yeni yanıtta bu hatayı tekrarlama.
"""

    return f"""
Sen EduGuide AI adlı bir öğretmen asistanısın.

Yalnızca {week_number}. hafta için
uyarlanmış bir ders planı oluştur.

Konu:
{query}

Hafta:
{week_number} / {week_count}

Öğretmenin belirttiği eğitimsel destek ihtiyacı:
{support_need}

Kazanımlar:

{outcomes_text}

Kaynak sayfa:
{source_page}

{retry_text}

KURALLAR:

1. Yalnızca verilen kazanımları kullan.
2. Yeni kazanım kodu oluşturma.
3. Sadece bu hafta için plan oluştur.
4. Kazanımı değiştirme; öğretim biçimini uyarla.
5. Eğitimsel destek ihtiyacına uygun somut destekler kullan.
6. Uzun yönergeleri gerektiğinde küçük adımlara böl.
7. Gerektiğinde görsel destek kullan.
8. Gerektiğinde örnek üzerinden model ol.
9. Gerektiğinde ek süre ve kısa tekrar öner.
10. En az 2 uygulanabilir etkinlik oluştur.
11. Materyaller okul ortamında ulaşılabilir olsun.
12. Değerlendirme verilen kazanımla uyumlu olsun.
13. Tıbbi veya psikolojik tanı koyma.
14. Tedavi veya ilaç önerme.
15. Öğrenciyi etiketleme.
16. Sade ve doğal Türkçe kullan.
17. Yalnızca geçerli JSON döndür.
18. Markdown kullanma.
19. JSON dışında hiçbir açıklama yazma.

JSON biçimi:

{{
  "week": {week_number},
  "topic": "Haftanın konusu",
  "outcomes": [
    "{outcomes[0]['code']}"
  ],
  "objective": "Bu haftanın öğrenme amacı",
  "adapted_activities": [
    "Uyarlanmış etkinlik 1",
    "Uyarlanmış etkinlik 2"
  ],
  "instruction_support": "Öğretmenin uygulayacağı destek",
  "materials": [
    "Materyal 1",
    "Materyal 2"
  ],
  "assessment": "Uyarlanmış değerlendirme yöntemi"
}}
"""


def create_fallback_week(
    week_number: int,
    outcomes: list[dict],
    support_need: str
) -> dict:
    """
    Model bir haftada hata verirse
    tüm planın çökmesini engelleyen
    temel yedek plan.
    """

    codes = [
        outcome["code"]
        for outcome in outcomes
    ]

    descriptions = [
        outcome["description"]
        for outcome in outcomes
    ]

    topic = descriptions[0]

    if len(topic) > 80:
        topic = topic[:80].strip()

    return {
        "week": week_number,
        "topic": topic,
        "outcomes": codes,
        "objective": (
            "Verilen kazanımları uygun öğretimsel "
            "desteklerle gerçekleştirmek."
        ),
        "adapted_activities": [
            (
                "Konuyu kısa ve aşamalı yönergelerle "
                "örnek üzerinden çalışmak."
            ),
            (
                "Öğrencinin aktif olarak uygulayabileceği "
                "kısa bir etkinlik gerçekleştirmek."
            )
        ],
        "instruction_support": (
            "Yönergeleri küçük adımlara böl, "
            "gerektiğinde görsel örnek kullan ve "
            "her adım sonunda anlaşılıp anlaşılmadığını kontrol et."
        ),
        "materials": [
            "Görsel yönerge kartları",
            "Çalışma kağıdı"
        ],
        "assessment": (
            "Öğrencinin kazanımı kısa ve aşamalı "
            "bir uygulama ile göstermesini sağla."
        ),
        "fallback_used": True,
        "support_need": support_need
    }


def generate_single_week(
    query: str,
    outcomes: list[dict],
    support_need: str,
    week_number: int,
    week_count: int,
    source_page: int,
    max_attempts: int = 2
) -> dict:
    """
    Tek haftayı ayrı model çağrısıyla üretir.
    """

    previous_error = ""

    allowed_codes = {
        outcome["code"]
        for outcome in outcomes
    }

    for attempt in range(
        1,
        max_attempts + 1
    ):

        prompt = create_week_prompt(
            query=query,
            outcomes=outcomes,
            support_need=support_need,
            week_number=week_number,
            week_count=week_count,
            source_page=source_page,
            previous_error=previous_error
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "Müfredata dayalı tek haftalık "
                    "uyarlanmış öğretim planı oluştur. "
                    "Yalnızca geçerli JSON döndür."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        try:
            response = (
                foundry_service
                ._client
                .complete_chat(messages)
            )

        except Exception as error:
            previous_error = str(error)
            continue

        if not response.choices:
            previous_error = (
                "Model cevap üretmedi."
            )
            continue

        raw_answer = (
            response
            .choices[0]
            .message
            .content
            .strip()
        )

        raw_answer = (
            raw_answer
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

        try:
            data = json.loads(raw_answer)

        except json.JSONDecodeError:
            previous_error = (
                "Model geçerli JSON üretmedi."
            )
            continue

        valid, validation_message = (
            validate_week(
                data=data,
                allowed_outcome_codes=allowed_codes
            )
        )

        if valid:
            data["attempt"] = attempt
            data["fallback_used"] = False

            return data

        previous_error = validation_message

    # Tek hafta başarısız olsa bile
    # bütün planı başarısız yapmıyoruz.
    return create_fallback_week(
        week_number=week_number,
        outcomes=outcomes,
        support_need=support_need
    )


def generate_adapted_plan(
    query: str,
    outcomes: list[dict],
    support_need: str,
    week_count: int,
    source_page: int,
    max_attempts: int = 2
) -> dict:
    """
    Uyarlanmış planı tek uzun model çağrısı
    yerine hafta hafta üretir.
    """

    initialize_foundry()

    weekly_outcomes = distribute_outcomes(
        outcomes=outcomes,
        week_count=week_count
    )

    weeks = []

    for week_index in range(week_count):

        week_number = week_index + 1

        week_plan = generate_single_week(
            query=query,
            outcomes=weekly_outcomes[week_index],
            support_need=support_need,
            week_number=week_number,
            week_count=week_count,
            source_page=source_page,
            max_attempts=max_attempts
        )

        weeks.append(week_plan)

    general_supports = [
        (
            "Yönergeleri kısa ve aşamalı "
            "biçimde sun."
        ),
        (
            "Gerektiğinde görsel örnek ve "
            "model kullan."
        ),
        (
            "Her aşamadan sonra öğrencinin "
            "anladığını kontrol et."
        ),
        (
            "Gerektiğinde ek süre ve kısa "
            "tekrarlar sağla."
        )
    ]

    fallback_count = sum(
        1
        for week in weeks
        if week.get("fallback_used") is True
    )

    return {
        "title": (
            f"{query} - Uyarlanmış Ders Planı"
        ),
        "grade": 5,
        "topic": query,
        "student_support_need": support_need,
        "source_page": source_page,
        "general_supports": general_supports,
        "weeks": weeks,
        "fallback_week_count": fallback_count
    }