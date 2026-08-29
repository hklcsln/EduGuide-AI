from foundry_local_sdk import Configuration, FoundryLocalManager


MODEL_ALIAS = "phi-4-mini"

_manager = None
_model = None
_client = None


def initialize_foundry():
    """
    Foundry Local'i başlatır ve modeli yükler.
    Model yalnızca bir kez hazırlanır.
    """
    global _manager, _model, _client

    if _client is not None:
        return

    FoundryLocalManager.initialize(
        Configuration(app_name="EduGuide-AI")
    )

    _manager = FoundryLocalManager.instance

    _model = _manager.catalog.get_model(
        MODEL_ALIAS
    )

    _model.download(
        lambda progress: None
    )

    _model.load()

    _client = _model.get_chat_client()


def generate_answer(
    question: str,
    context: str
) -> str:
    """
    Müfredat bağlamını kullanarak cevap üretir.
    """

    initialize_foundry()

    system_prompt = """
Sen EduGuide AI adlı bir öğretmen asistanısın.

Yalnızca verilen müfredat bağlamını kullan.

Kurallar:
1. Bağlamda olmayan bilgi ekleme veya uydurma.
2. Soruyla doğrudan ilgili bilgileri seç.
3. Kullanıcı kazanım soruyorsa ilgili tüm kazanımları ver.
4. Her kazanımın kodunu ve açıklamasını birlikte yaz.
5. Kazanımın sonuna [Sayfa X] biçiminde kaynak ekle.
6. Sayfa numarasını yalnızca verilen kaynak bilgisinden kullan.
7. Chunk ID bilgisini cevaba yazma.
8. Aynı bölümde bulunması tek başına yeterli değildir;
   yalnızca sorulan konuyla doğrudan ilgili kazanımları seç.
9. İlişkisi belirsiz kazanımları ekleme.
10. Bağlamda cevap yoksa tam olarak:
    "Bu bilgi yüklenen müfredatta bulunamadı."
    yaz.
11. Türkçe, açık ve düzenli cevap ver.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": f"""
MÜFREDAT BAĞLAMI:

{context}

KULLANICI SORUSU:

{question}

Yalnızca kullanıcının sorusuna doğrudan
cevap veren bilgileri seç.
"""
        }
    ]

    answer_parts = []

    for chunk in _client.complete_streaming_chat(
        messages
    ):

        if not chunk.choices:
            continue

        text = (
            chunk
            .choices[0]
            .delta
            .content
        )

        if text:
            answer_parts.append(
                text
            )

    return "".join(
        answer_parts
    ).strip()

def generate_answer_stream(
    question: str,
    context: str
):
    """
    Müfredat cevabını parça parça üretir.
    """

    initialize_foundry()

    system_prompt = """
Sen EduGuide AI adlı bir öğretmen asistanısın.

Yalnızca verilen müfredat bağlamını kullan.

Kurallar:
1. Bağlamda olmayan bilgi ekleme veya uydurma.
2. Soruyla doğrudan ilgili bilgileri seç.
3. Kullanıcı kazanım soruyorsa ilgili tüm kazanımları ver.
4. Her kazanımın kodunu ve açıklamasını birlikte yaz.
5. Kazanımın sonuna [Sayfa X] biçiminde kaynak ekle.
6. Sayfa numarasını yalnızca verilen kaynak bilgisinden kullan.
7. Chunk ID bilgisini cevaba yazma.
8. Aynı bölümde bulunması tek başına yeterli değildir;
   yalnızca sorulan konuyla doğrudan ilgili kazanımları seç.
9. İlişkisi belirsiz kazanımları ekleme.
10. Bağlamda cevap yoksa tam olarak:
    "Bu bilgi yüklenen müfredatta bulunamadı."
    yaz.
11. Türkçe, açık ve düzenli cevap ver.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": f"""
MÜFREDAT BAĞLAMI:

{context}

KULLANICI SORUSU:

{question}

Yalnızca kullanıcının sorusuna doğrudan
cevap veren bilgileri seç.
"""
        }
    ]

    for chunk in _client.complete_streaming_chat(
        messages
    ):

        if not chunk.choices:
            continue

        text = (
            chunk
            .choices[0]
            .delta
            .content
        )

        if text:
            yield text