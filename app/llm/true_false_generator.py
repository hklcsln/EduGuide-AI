import json

from app.llm.foundry_service import initialize_foundry
import app.llm.foundry_service as foundry_service


def validate_true_false_question(
    data: dict,
    outcome_code: str
) -> tuple[bool, str]:
    """
    Üretilen doğru/yanlış sorusunun
    temel yapısını kontrol eder.
    """

    required_keys = [
        "statement",
        "answer",
        "explanation",
        "outcome_code",
        "source_page"
    ]

    for key in required_keys:
        if key not in data:
            return False, f"Eksik alan: {key}"

    statement = str(data["statement"]).strip()

    if len(statement) < 10:
        return False, "İfade çok kısa."

    if not isinstance(data["answer"], bool):
        return False, "answer alanı true veya false olmalı."

    if str(data["outcome_code"]).strip() != outcome_code:
        return False, "Kazanım kodu uyuşmuyor."

    if outcome_code.lower() in statement.lower():
        return False, "Kazanım kodu öğrenci ifadesinde bulunuyor."

    return True, "OK"


def create_true_false_prompt(
    outcome_code: str,
    outcome_description: str,
    page: int,
    previous_error: str = ""
) -> str:
    """
    Tek bir kazanıma göre doğru/yanlış
    sorusu oluşturmak için prompt hazırlar.
    """

    retry_text = ""

    if previous_error:
        retry_text = f"""
ÖNCEKİ DENEME REDDEDİLDİ.

Sebep:
{previous_error}

Yeni soruda bu hatayı tekrar etme.
"""

    return f"""
Sen EduGuide AI adlı bir öğretmen asistanısın.

Aşağıdaki müfredat kazanımına göre
5. sınıf düzeyinde 1 adet doğru/yanlış sorusu oluştur.

Kazanım kodu:
{outcome_code}

Kazanım:
{outcome_description}

Kaynak sayfa:
{page}

{retry_text}

ZORUNLU KURALLAR:

1. Soru yalnızca verilen kazanımı ölçsün.
2. Öğrencinin göreceği ifadede kazanım kodunu yazma.
3. İfade açık, doğal ve kısa Türkçe ile yazılsın.
4. 5. sınıf öğrencisinin anlayacağı düzeyde olsun.
5. Kazanımın dışına çıkma.
6. Gerçekte olmayan bilgi, kavram veya terim uydurma.
7. İfade doğru da yanlış da olabilir.
8. Yanlış bir ifade oluşturursan hata açık ve öğretici olsun.
9. Aşırı kolay veya anlamsız ifadeler üretme.
10. Açıklama doğru cevabın nedenini kısa şekilde anlatsın.
11. answer alanı yalnızca true veya false olsun.
12. outcome_code alanında verilen kazanım kodunu aynen kullan.
13. source_page alanında verilen sayfa numarasını kullan.
14. Yalnızca geçerli JSON döndür.
15. Markdown veya kod bloğu kullanma.
16. JSON öncesinde veya sonrasında hiçbir açıklama yazma.

JSON biçimi:

{{
  "statement": "Doğru veya yanlış olarak değerlendirilecek ifade",
  "answer": true,
  "explanation": "Kısa açıklama",
  "outcome_code": "{outcome_code}",
  "source_page": {page}
}}
"""


def generate_true_false_question(
    outcome_code: str,
    outcome_description: str,
    page: int,
    max_attempts: int = 2
) -> dict:
    """
    Tek bir kazanım için doğru/yanlış sorusu üretir.
    """

    initialize_foundry()

    previous_error = ""

    for attempt in range(1, max_attempts + 1):

        prompt = create_true_false_prompt(
            outcome_code=outcome_code,
            outcome_description=outcome_description,
            page=page,
            previous_error=previous_error
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "Verilen müfredat kazanımına göre "
                    "kaliteli doğru/yanlış soruları üret. "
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
                "error": "Doğru/yanlış sorusu üretilirken model hatası oluştu.",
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

        valid, validation_message = validate_true_false_question(
            data=data,
            outcome_code=outcome_code
        )

        if valid:
            data["attempt"] = attempt
            return data

        previous_error = validation_message

    return {
        "success": False,
        "error": (
            f"{max_attempts} denemede geçerli "
            "doğru/yanlış sorusu üretilemedi."
        ),
        "last_error": previous_error
    }