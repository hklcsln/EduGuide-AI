import json
import re


from app.llm.foundry_service import initialize_foundry
import app.llm.foundry_service as foundry_service


def validate_question(
    data: dict,
    outcome_code: str
) -> tuple[bool, str]:
    """
    Üretilen çoktan seçmeli sorunun
    temel kalite kurallarını kontrol eder.
    """

    required_keys = [
        "question",
        "options",
        "correct_answer",
        "explanation",
        "outcome_code",
        "source_page"
    ]

    for key in required_keys:
        if key not in data:
            return False, f"Eksik alan: {key}"

    question = str(data["question"]).strip()
    question_lower = question.lower()

    options = data["options"]

    correct_answer = str(
        data["correct_answer"]
    ).strip().upper()

    if not isinstance(options, dict):
        return False, "options alanı sözlük olmalı."

    if set(options.keys()) != {"A", "B", "C", "D"}:
        return (
            False,
            "A, B, C ve D olmak üzere tam 4 seçenek olmalı."
        )

    if correct_answer not in {"A", "B", "C", "D"}:
        return (
            False,
            "correct_answer A, B, C veya D olmalı."
        )

    if outcome_code.lower() in question_lower:
        return (
            False,
            "Kazanım kodu soru kökünde bulunuyor."
        )

    forbidden_phrases = [
        "tanımlayın",
        "açıklayın",
        "yazınız",
        "belirtiniz"
    ]

    if any(
        phrase in question_lower
        for phrase in forbidden_phrases
    ):
        return (
            False,
            "Soru kökü açık uçlu biçimde oluşturulmuş."
        )

    awkward_phrases = [
        "tanımlamayı açıklar",
        "açıklamayı tanımlar",
        "hangisi algoritmayı tanımlamayı"
    ]

    if any(
        phrase in question_lower
        for phrase in awkward_phrases
    ):
        return (
            False,
            "Soru kökü Türkçe açısından doğal değil."
        )

    question_patterns = [
        "hangisi",
        "aşağıdakilerden",
        "hangi ",
        "nedir",
        "ne demektir",
        "ne anlama gelir",
        "doğrudur",
        "uygundur",
        "örnektir",
        "ifade eder",
        "ifade etmektedir"
    ]

    if not any(
        pattern in question_lower
        for pattern in question_patterns
    ):
        return (
            False,
            "Soru kökü uygun soru biçiminde değil."
        )

    if len(question) < 15:
        return False, "Soru kökü çok kısa."

    outcome_repeat_phrases = [
        "algoritma geliştirir",
        "algoritma geliştirme",
        "algoritma oluşturma",
        "algoritma uygulama",
        "algoritma tanıtma"
    ]

    for option in options.values():
        option_lower = str(option).lower()

        if any(
            phrase in option_lower
            for phrase in outcome_repeat_phrases
        ):
            return (
                False,
                "Seçenekler kazanım cümlesini tekrar ediyor."
            )

    option_texts = []

    for key in ["A", "B", "C", "D"]:
        value = str(options[key]).strip()

        if len(value) < 3:
            return (
                False,
                f"{key} seçeneği çok kısa."
            )

        option_texts.append(value.lower())

    if len(set(option_texts)) != 4:
        return (
            False,
            "Bazı seçenekler birbirinin aynısı."
        )

    if correct_answer not in options:
        return (
            False,
            "Doğru cevap seçenekler arasında bulunamadı."
        )

    definition_patterns = [
        r"bir problemi çözmek.*sıralı adım",
        r"bir işi yapmak.*sıralı adım"
    ]

    for pattern in definition_patterns:
        if re.search(pattern, question_lower):
            return (
                False,
                "Doğru cevap soru kökünde verilmiş."
            )

    return True, "OK"

def create_prompt(
    outcome_code: str,
    outcome_description: str,
    page: int,
    previous_error: str = ""
) -> str:
    """
    Tek soru üretimi için prompt hazırlar.
    """

    retry_text = ""

    if previous_error:
        retry_text = f"""
ÖNCEKİ DENEME REDDEDİLDİ.

Sebep:
{previous_error}

Yeni soruda bu hatayı kesinlikle tekrarlama.
"""

    return f"""
Sen EduGuide AI adlı bir öğretmen asistanısın.

Aşağıdaki müfredat kazanımına göre
5. sınıf düzeyinde 1 adet çoktan seçmeli soru oluştur.

Kazanım kodu:
{outcome_code}

Kazanım:
{outcome_description}

Kaynak sayfa:
{page}

{retry_text}

ZORUNLU KURALLAR:

1. Soru yalnızca verilen kazanımı ölçsün.
2. Öğrencinin göreceği soru kökünde kazanım kodunu yazma.
3. "Tanımlayın", "açıklayın", "yazınız", "belirtiniz"
   gibi açık uçlu ifadeler kullanma.
4. Soru doğal bir çoktan seçmeli soru biçiminde olsun.
5. Doğru cevabı soru kökünde verme.
6. A, B, C ve D olmak üzere tam 4 seçenek oluştur.
7. Yalnızca 1 doğru seçenek olsun.
8. Doğru seçenek açık, doğal ve doğru bilgi içersin.
9. Yanlış seçenekler mantıklı çeldiriciler olsun.
10. Anlamsız veya çelişkili seçenekler üretme.
11. 5. sınıf öğrencisinin anlayacağı sade Türkçe kullan.
12. Verilen kazanımın dışına çıkma.
13. Kazanım kodunu yalnızca outcome_code alanında kullan.
14. Açıklama kısa ve öğretici olsun.
15. Doğru cevabı soru kökünde açıklama.
16. Yalnızca geçerli JSON döndür.
17. Markdown kullanma.
18. Gerçekte var olmayan kavram, kişi, formül,
    terim veya teknoloji uydurma.
19. Çeldiriciler anlamlı ve öğrenci düzeyine uygun olsun.
20. Soru kazanımda belirtilen beceriyi ölçsün.
21. Kazanım "açıklar" içeriyorsa:
    - Öğrenciye kavramın doğru anlamını seçtir.
    - Doğal soru kalıbı kullan:
      "Aşağıdakilerden hangisi ...?"
      veya
      "... nedir?"
    - Kazanım cümlesini soru köküne aynen kopyalama.
22. Kazanım "geliştirir" içeriyorsa:
    - Kesinlikle tanım sorusu sorma.
    - Basit ve gerçekçi bir günlük yaşam problemi ver.
    - Öğrenciden doğru adım sırasını seçmesini iste.
    - Her seçenek gerçek bir adım sırası olmalı.
    - Seçeneklerde
      "algoritma geliştirir",
      "algoritma oluşturma",
      "algoritma uygulama"
      gibi kazanım cümlesini tekrar eden ifadeler kullanma.
23. "Bir problemin çözümü için algoritma geliştirir"
    kazanımına örnek soru biçimi:

    "Ece bir bardak limonata hazırlamak istiyor.
    Aşağıdaki adım sıralamalarından hangisi doğrudur?"

    Seçenekler birer işlem sırası olmalıdır.
    Örneğin:
    "Bardağı hazırla → suyu ekle → limonu sık → karıştır"

    Bu örneği aynen kopyalama;
    benzer sadelikte farklı ve mantıklı bir durum oluştur.
24. Anlamsız, gerçek hayatta karşılığı olmayan,
    bozuk veya çelişkili senaryolar üretme.
25. Soru kökü dil bilgisi açısından doğal bir Türkçe cümle olmalı.
26. Seçenekler kazanım açıklamasını tekrar etmemeli;
    öğrencinin gerçekten düşünmesini gerektirmeli.
27. Seçeneklerden yalnızca biri tartışmasız doğru olmalı.

28. İki seçenek aynı anlama gelmemeli veya birbirinin
    farklı biçimde yazılmış hâli olmamalı.

29. Doğru seçenek ile çeldiriciler arasında açık bir
    anlam farkı bulunmalı.

30. "geliştirir" kazanımında seçenekleri tanım cümleleri
    biçiminde verme. Seçeneklerde gerçek işlem sıraları kullan.

31. JSON dışında hiçbir karakter yazma.
    Cevap doğrudan {{ ile başlamalı ve }} ile bitmelidir.
32. Eğer kazanım
    "Bir problemin çözümü için algoritma geliştirir."
    ise soru mutlaka bir günlük yaşam durumu içermelidir
33. Günlük yaşam senaryosu kullanılacaksa:
    - 5. sınıf öğrencisine uygun, basit ve doğal bir durum seç.
    - Düğün, evlilik, iş hayatı gibi gereksiz veya yaş grubuyla ilgisiz bağlamlar kullanma.
    - Okula hazırlanma, sandviç yapma, kitap düzenleme, bilgisayarı açma gibi basit örnekler tercih et.

34. Adım sıralaması sorularında:
    - Her adım yalnızca bir kez kullanılmalı.
    - Aynı işlem farklı kelimelerle tekrar edilmemeli.
    - Adımlar açık ve birbirinden farklı olmalı.
    - Doğru seçenekte sıra mantıksal olarak tamamen doğru olmalı.
    - Yanlış seçeneklerde yalnızca sıra değiştirilerek çeldirici oluşturulmalı.

35. Soru ve seçenekler doğal Türkçe olmalı.
    - Anlamsız, çelişkili veya tekrar eden ifadeler üretme.

    Örnek yapı:

    "Mert okul çantasını hazırlayacaktır.
    Aşağıdaki adım sıralamalarından hangisi
    bu işi doğru şekilde tamamlar?"

    Seçeneklerin HER BİRİ gerçek işlem adımlarından oluşmalıdır.

    "algoritma nedir",
    "algoritma geliştirmek nedir",
    "adım sırası nedir"
    biçiminde tanım sorusu oluşturma.
    
Algoritma kavramının temel anlamı:

Bir problemi çözmek veya bir işi gerçekleştirmek için
izlenen mantıklı ve sıralı adımlar.

JSON biçimi:

{{
  "question": "Soru metni",
  "options": {{
    "A": "Seçenek",
    "B": "Seçenek",
    "C": "Seçenek",
    "D": "Seçenek"
  }},
  "correct_answer": "A",
  "explanation": "Kısa açıklama",
  "outcome_code": "{outcome_code}",
  "source_page": {page}
}}
"""


def generate_multiple_choice_question(
    outcome_code: str,
    outcome_description: str,
    page: int,
    max_attempts: int = 3
) -> dict:
    """
    Tek bir kazanım için soru üretir.
    Geçersiz soru gelirse max_attempts kadar dener.
    """

    initialize_foundry()

    previous_error = ""

    for attempt in range(1, max_attempts + 1):

        prompt = create_prompt(
            outcome_code=outcome_code,
            outcome_description=outcome_description,
            page=page,
            previous_error=previous_error
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "Yalnızca verilen kazanıma dayalı "
                    "kaliteli çoktan seçmeli eğitim soruları üret. "
                    "Cevabın yalnızca tek bir geçerli JSON nesnesi olmalı. "
                    "JSON öncesinde veya sonrasında hiçbir açıklama yazma. "
                    "Markdown ve kod bloğu kullanma."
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
                "error": "Soru üretilirken model hatası oluştu.",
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
            previous_error = (
                "Model geçerli JSON üretmedi."
            )
            continue

        valid, validation_message = validate_question(
            data=data,
            outcome_code=outcome_code
        )

        print("\n===== QUESTION DEBUG =====")
        print("DENEME:", attempt)
        print("KAZANIM:", outcome_code)
        print("MODEL CEVABI:", data)
        print("VALID:", valid)
        print("RED NEDENİ:", validation_message)
        print("==========================\n")

        if valid:
            data["attempt"] = attempt
            return data

        previous_error = validation_message

    return {
        "success": False,
        "error": f"{max_attempts} denemede geçerli bir soru üretilemedi.",
        "last_error": previous_error
    }


def generate_quiz_questions(
    outcomes: list[dict],
    page: int
) -> dict:
    """
    Birden fazla kazanım için soruları
    tek model çağrısında üretir.
    """

    initialize_foundry()

    outcomes_text = ""

    for index, outcome in enumerate(
        outcomes,
        start=1
    ):
        outcomes_text += (
            f"\n{index}. Kazanım kodu: "
            f"{outcome['code']}\n"
            f"Kazanım: "
            f"{outcome['description']}\n"
        )

    prompt = f"""
Sen EduGuide AI adlı bir öğretmen asistanısın.

Aşağıdaki kazanımların HER BİRİ için
1 adet çoktan seçmeli soru oluştur.

KAZANIMLAR:

{outcomes_text}

Kaynak sayfa:
{page}

KURALLAR:

1. Her kazanım için tam 1 soru oluştur.
2. Her soru kendi kazanımını ölçsün.
3. Her soruda A, B, C ve D olmak üzere 4 seçenek olsun.
4. Yalnızca 1 doğru seçenek olsun.
5. 5. sınıf düzeyinde sade Türkçe kullan.
6. Kazanım kodunu soru kökünde kullanma.
7. Açık uçlu soru oluşturma.
8. Doğru cevabı soru kökünde verme.
9. Gerçekte var olmayan kavram veya terim uydurma.
10. Çeldiriciler anlamlı olsun.
11. Her soru farklı bir beceriyi veya durumu ölçsün.
12. "Açıklar" kazanımında kavramı anlamaya yönelik soru üret.
13. "Geliştirir" kazanımında basit bir problem veya
    günlük yaşam durumu kullan.
14. "Çizer" kazanımında akış şeması uygulaması kullan.
15. "Test eder" veya "hataları ayıklar" kazanımında
    hatalı bir süreci değerlendir.
16. Yalnızca geçerli JSON döndür.
17. Markdown kullanma.

JSON biçimi:

{{
  "questions": [
    {{
      "question": "Soru metni",
      "options": {{
        "A": "Seçenek",
        "B": "Seçenek",
        "C": "Seçenek",
        "D": "Seçenek"
      }},
      "correct_answer": "A",
      "explanation": "Kısa açıklama",
      "outcome_code": "Kazanım kodu",
      "source_page": {page}
    }}
  ]
}}
"""

    messages = [
        {
            "role": "system",
            "content": (
                "Verilen müfredat kazanımlarına göre "
                "çoktan seçmeli sorular üret. "
                "Yalnızca geçerli JSON döndür."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    # Toplu üretimde streaming kullanmıyoruz.
    try:
        response = (
            foundry_service
            ._client
            .complete_chat(messages)
        )

        if not response.choices:
            return {
                "success": False,
                "error": "Model cevap üretmedi."
            }

        raw_answer = (
            response
            .choices[0]
            .message
            .content
            .strip()
        )

    except Exception as error:
        return {
            "success": False,
            "error": "Model çalışırken hata oluştu.",
            "detail": str(error)
        }

    raw_answer = (
        raw_answer
        .replace("```json", "")
        .replace("```", "")
        .strip()
    )

    try:
        data = json.loads(raw_answer)

    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "Model geçerli JSON üretmedi.",
            "raw_answer": raw_answer
        }

    if "questions" not in data:
        return {
            "success": False,
            "error": "Model questions listesini üretmedi."
        }

    if not isinstance(data["questions"], list):
        return {
            "success": False,
            "error": "questions alanı liste biçiminde değil."
        }

    valid_questions = []
    rejected_questions = []

    allowed_codes = {
        outcome["code"]
        for outcome in outcomes
    }

    for question in data["questions"]:

        outcome_code = str(
            question.get(
                "outcome_code",
                ""
            )
        ).strip()

        if outcome_code not in allowed_codes:
            rejected_questions.append({
                "question": question,
                "reason": "Geçersiz kazanım kodu."
            })
            continue

        valid, validation_message = validate_question(
            data=question,
            outcome_code=outcome_code
        )

        if valid:
            valid_questions.append(question)

        else:
            rejected_questions.append({
                "question": question,
                "reason": validation_message
            })

    return {
        "success": True,
        "questions": valid_questions,
        "rejected_questions": rejected_questions,
        "requested_count": len(outcomes),
        "generated_count": len(data["questions"]),
        "valid_count": len(valid_questions)
    }