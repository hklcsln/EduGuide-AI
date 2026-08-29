from fastapi import FastAPI, UploadFile, File
from pathlib import Path
import shutil
import json

from app.rag.document_loader import (
    extract_text_from_pdf,
    extract_pages_from_pdf,
    create_chunks
)

from fastapi.responses import StreamingResponse

from app.rag.embedding_service import create_embeddings

from app.export.word_exporter import export_plan_to_word

from app.llm.foundry_service import initialize_foundry
from contextlib import asynccontextmanager

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.export.pdf_exporter import export_plan_to_pdf

from app.export.excel_exporter import export_plan_to_excel

from app.llm.adapted_plan_generator import (
    generate_adapted_plan
)

from app.llm.lesson_plan_generator import (
    generate_lesson_plan
)

from app.llm.question_generator import (
    generate_multiple_choice_question
)

from app.rag.outcome_extractor import (
    extract_outcomes,
    filter_outcomes_by_topic
)

from app.llm.true_false_generator import (
    generate_true_false_question
)

from app.rag.retriever import (
    semantic_search,
    semantic_search_from_database
)

from app.database import (
    create_tables,
    clear_curriculum_chunks,
    save_chunks,
    get_all_chunks
)

from app.rag.context_builder import build_context

from app.llm.foundry_service import (
    generate_answer,
    generate_answer_stream
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_foundry()
    yield

app = FastAPI(
    title="EduGuide AI",
    description="Müfredat tabanlı akıllı öğretmen asistanı",
    version="1.0.0",
    lifespan=lifespan
)


create_tables()

# PDF dosyalarının kaydedileceği klasör
UPLOAD_DIR = Path("data/documents")

# Klasör yoksa otomatik oluştur
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/")
def home():
    return {
        "message": "EduGuide AI çalışıyor!"
    }


@app.post("/upload-curriculum")
async def upload_curriculum(file: UploadFile = File(...)):

    # Sadece PDF kabul et
    if not file.filename.lower().endswith(".pdf"):
        return {
            "success": False,
            "message": "Sadece PDF dosyaları yüklenebilir."
        }

    # Dosyanın kaydedileceği konum
    file_path = UPLOAD_DIR / file.filename

    # PDF'yi kaydet
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {
        "success": True,
        "message": "Müfredat başarıyla yüklendi.",
        "filename": file.filename,
        "path": str(file_path)
    }

@app.get("/read-curriculum")
def read_curriculum():

    pdf_files = list(UPLOAD_DIR.glob("*.pdf"))

    if not pdf_files:

        return {
            "success": False,
            "message": "Henüz PDF yüklenmemiş."
        }

    # Şimdilik ilk PDF'yi kullanıyoruz
    pdf_path = pdf_files[0]

    text = extract_text_from_pdf(str(pdf_path))

    return {
        "success": True,
        "filename": pdf_path.name,
        "character_count": len(text),
        "text": text[:5000]
    }

@app.get("/test-chunks")
def test_chunks():

    pdf_files = list(UPLOAD_DIR.glob("*.pdf"))

    if not pdf_files:
        return {
            "success": False,
            "message": "Henüz PDF yüklenmemiş."
        }

    pdf_path = pdf_files[0]

    # PDF'yi sayfa sayfa oku
    pages = extract_pages_from_pdf(str(pdf_path))

    # Chunk'lara ayır
    chunks = create_chunks(
        pages,
        chunk_size=1500,
        overlap=200
    )

    return {
        "success": True,
        "filename": pdf_path.name,
        "page_count": len(pages),
        "chunk_count": len(chunks),
        "first_chunks": chunks[:5]
    }

@app.get("/test-embedding")
def test_embedding():

    pdf_files = list(UPLOAD_DIR.glob("*.pdf"))

    if not pdf_files:
        return {
            "success": False,
            "message": "Henüz PDF yüklenmemiş."
        }

    pdf_path = pdf_files[0]

    # PDF'yi sayfa sayfa oku
    pages = extract_pages_from_pdf(str(pdf_path))

    # Chunk oluştur
    chunks = create_chunks(
        pages,
        chunk_size=1500,
        overlap=200
    )

    # İlk 5 chunk'ı test ediyoruz
    test_chunks = chunks[:5]

    texts = [
        chunk["text"]
        for chunk in test_chunks
    ]

    # Embedding oluştur
    embeddings = create_embeddings(texts)

    return {
        "success": True,
        "chunk_count": len(test_chunks),
        "embedding_dimension": len(embeddings[0]),
        "first_embedding": embeddings[0].tolist()
    }

@app.get("/search-curriculum")
def search_curriculum(query: str, top_k: int = 5):

    stored_chunks = get_all_chunks()

    if not stored_chunks:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    results = semantic_search_from_database(
        query=query,
        stored_chunks=stored_chunks,
        top_k=top_k
    )

    return {
        "success": True,
        "query": query,
        "result_count": len(results),
        "results": results
    }

@app.post("/index-curriculum")
def index_curriculum():
    pdf_files = list(UPLOAD_DIR.glob("*.pdf"))

    if not pdf_files:
        return {
            "success": False,
            "message": "Henüz PDF yüklenmemiş."
        }

    pdf_path = pdf_files[0]

    pages = extract_pages_from_pdf(str(pdf_path))

    chunks = create_chunks(
        pages,
        chunk_size=1500,
        overlap=200
    )

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = create_embeddings(texts)

    clear_curriculum_chunks()

    save_chunks(
        filename=pdf_path.name,
        chunks=chunks,
        embeddings=embeddings
    )

    return {
        "success": True,
        "filename": pdf_path.name,
        "chunk_count": len(chunks),
        "message": "Müfredat başarıyla indekslendi ve SQLite'a kaydedildi."
    }

@app.get("/test-context")
def test_context(query: str, top_k: int = 5):

    result = build_context(
        query=query,
        top_k=top_k
    )

    if not result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    return {
        "success": True,
        "query": query,
        "context": result["context"],
        "sources": result["sources"]
    }

@app.get("/ask-curriculum")
def ask_curriculum(question: str, top_k: int = 5):

    context_result = build_context(
        query=question,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    answer = generate_answer(
        question=question,
        context=context_result["context"]
    )

    return {
        "success": True,
        "question": question,
        "answer": answer,
        "sources": context_result["sources"]
    }

@app.get("/ask-curriculum-stream")
def ask_curriculum_stream(
    question: str,
    top_k: int = 5
):
    context_result = build_context(
        query=question,
        top_k=top_k
    )

    if not context_result["success"]:

        def error_stream():
            yield (
                json.dumps(
                    {
                        "type": "error",
                        "message":
                            "Müfredat henüz indekslenmemiş."
                    },
                    ensure_ascii=False
                )
                + "\n"
            )

        return StreamingResponse(
            error_stream(),
            media_type="application/x-ndjson"
        )

    def event_stream():

        # Önce kaynakları gönderiyoruz.
        yield (
            json.dumps(
                {
                    "type": "sources",
                    "sources":
                        context_result["sources"]
                },
                ensure_ascii=False
            )
            + "\n"
        )

        # Sonra model cevabını parça parça gönderiyoruz.
        for text in generate_answer_stream(
            question=question,
            context=context_result["context"]
        ):

            yield (
                json.dumps(
                    {
                        "type": "token",
                        "content": text
                    },
                    ensure_ascii=False
                )
                + "\n"
            )

        # Akışın tamamlandığını bildiriyoruz.
        yield (
            json.dumps(
                {
                    "type": "done"
                },
                ensure_ascii=False
            )
            + "\n"
        )

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson"
    )

@app.get("/test-outcomes")
def test_outcomes(query: str, top_k: int = 5):

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    return {
        "success": True,
        "query": query,
        "outcomes": filtered_outcomes,
        "sources": context_result["sources"]
    }

@app.get("/generate-question")
def generate_question(
    query: str,
    top_k: int = 5
):
    """
    Kullanıcının istediği konuya göre ilgili kazanımı bulur
    ve 1 adet çoktan seçmeli soru üretir.
    """

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun bir kazanım bulunamadı."
        }

    selected_outcome = filtered_outcomes[0]

    # Şimdilik ilgili ilk kaynağın sayfasını kullanıyoruz.
    source_page = context_result["sources"][-1]["page"]

    question = generate_multiple_choice_question(
        outcome_code=selected_outcome["code"],
        outcome_description=selected_outcome["description"],
        page=source_page
    )

    return {
        "success": True,
        "query": query,
        "selected_outcome": selected_outcome,
        "generated_question": question
    }

@app.get("/generate-quiz")
def generate_quiz(
    query: str,
    top_k: int = 5,
    question_count: int = 5
):
    """
    İstenen konuya ait kazanımlardan
    ayrı ayrı çoktan seçmeli sorular üretir.

    Quiz üretiminde her soru için yalnızca
    1 model denemesi yapılır.
    """

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    selected_outcomes = filtered_outcomes[:question_count]

    questions = []
    failed_questions = []

    for outcome in selected_outcomes:

        # Şimdilik algoritma kazanımlarının bulunduğu sayfa.
        source_page = 20

        generated_question = generate_multiple_choice_question(
            outcome_code=outcome["code"],
            outcome_description=outcome["description"],
            page=source_page,
            max_attempts=2
        )

        if generated_question.get("success") is False:
            failed_questions.append({
                "outcome": outcome,
                "error": generated_question
            })
        else:
            questions.append({
                "outcome": outcome,
                "question": generated_question
            })

    return {
        "success": True,
        "query": query,
        "requested_question_count": question_count,
        "generated_question_count": len(questions),
        "failed_question_count": len(failed_questions),
        "questions": questions,
        "failed_questions": failed_questions
    }

@app.get("/generate-true-false")
def generate_true_false(
    query: str,
    top_k: int = 5,
    question_count: int = 5
):
    """
    İstenen konuya ait kazanımlardan
    doğru/yanlış soruları üretir.
    """

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    selected_outcomes = filtered_outcomes[:question_count]

    questions = []
    failed_questions = []

    for outcome in selected_outcomes:

        # Şimdilik algoritma kazanımlarının bulunduğu sayfa.
        source_page = 20

        generated_question = generate_true_false_question(
            outcome_code=outcome["code"],
            outcome_description=outcome["description"],
            page=source_page,
            max_attempts=2
        )

        if generated_question.get("success") is False:
            failed_questions.append({
                "outcome": outcome,
                "error": generated_question
            })
        else:
            questions.append({
                "outcome": outcome,
                "question": generated_question
            })

    return {
        "success": len(questions) > 0,
        "query": query,
        "requested_question_count": question_count,
        "generated_question_count": len(questions),
        "failed_question_count": len(failed_questions),
        "questions": questions,
        "failed_questions": failed_questions
    }

@app.get("/generate-lesson-plan")
def create_lesson_plan(
    query: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    İstenen konuya ait müfredat kazanımlarını kullanarak
    haftalara bölünmüş ders planı oluşturur.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    # Şimdilik kaynak sayfası.
    source_page = 20

    lesson_plan = generate_lesson_plan(
        query=query,
        outcomes=filtered_outcomes,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    if lesson_plan.get("success") is False:
        return {
            "success": False,
            "query": query,
            "error": lesson_plan
        }

    return {
        "success": True,
        "query": query,
        "week_count": week_count,
        "used_outcomes": filtered_outcomes,
        "lesson_plan": lesson_plan
    }

@app.get("/generate-adapted-plan")
def create_adapted_plan(
    query: str,
    support_need: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    Müfredat kazanımlarını kullanarak
    eğitimsel destek ihtiyacına göre
    uyarlanmış ders planı oluşturur.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    if not support_need.strip():
        return {
            "success": False,
            "message": "Eğitimsel destek ihtiyacı boş bırakılamaz."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    # Şimdilik algoritma kazanımlarının bulunduğu sayfa.
    source_page = 20

    adapted_plan = generate_adapted_plan(
        query=query,
        outcomes=filtered_outcomes,
        support_need=support_need,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    if adapted_plan.get("success") is False:
        return {
            "success": False,
            "query": query,
            "error": adapted_plan
        }

    return {
        "success": True,
        "query": query,
        "support_need": support_need,
        "week_count": week_count,
        "used_outcomes": filtered_outcomes,
        "adapted_plan": adapted_plan
    }

@app.get("/export-adapted-plan-word")
def export_adapted_plan_word(
    query: str,
    support_need: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    Uyarlanmış ders planını oluşturur
    ve Word dosyası olarak döndürür.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    if not support_need.strip():
        return {
            "success": False,
            "message": "Eğitimsel destek ihtiyacı boş bırakılamaz."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    source_page = 20

    adapted_plan = generate_adapted_plan(
        query=query,
        outcomes=filtered_outcomes,
        support_need=support_need,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    if adapted_plan.get("success") is False:
        return {
            "success": False,
            "message": "Uyarlanmış ders planı oluşturulamadı.",
            "error": adapted_plan
        }

    file_path = export_plan_to_word(
        plan=adapted_plan,
        filename_prefix="uyarlanmis_ders_plani"
    )

    return FileResponse(
        path=file_path,
        filename="uyarlanmis_ders_plani.docx",
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )
    )

@app.get("/export-lesson-plan-word")
def export_lesson_plan_word(
    query: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    Normal ders planını oluşturur
    ve Word dosyası olarak döndürür.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    source_page = 20

    lesson_plan = generate_lesson_plan(
        query=query,
        outcomes=filtered_outcomes,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    if lesson_plan.get("success") is False:
        return {
            "success": False,
            "message": "Ders planı oluşturulamadı.",
            "error": lesson_plan
        }

    file_path = export_plan_to_word(
        plan=lesson_plan,
        filename_prefix="ders_plani"
    )

    return FileResponse(
        path=file_path,
        filename="ders_plani.docx",
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )
    )

@app.get("/export-adapted-plan-pdf")
def export_adapted_plan_pdf(
    query: str,
    support_need: str,
    week_count: int = 4,
    top_k: int = 5
):
    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    if not support_need.strip():
        return {
            "success": False,
            "message": "Eğitimsel destek ihtiyacı boş bırakılamaz."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    source_page = 20

    adapted_plan = generate_adapted_plan(
        query=query,
        outcomes=filtered_outcomes,
        support_need=support_need,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    file_path = export_plan_to_pdf(
        plan=adapted_plan,
        filename_prefix="uyarlanmis_ders_plani"
    )

    return FileResponse(
        path=file_path,
        filename="uyarlanmis_ders_plani.pdf",
        media_type="application/pdf"
    )

@app.get("/export-lesson-plan-pdf")
def export_lesson_plan_pdf(
    query: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    Normal ders planını oluşturur
    ve PDF dosyası olarak döndürür.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    source_page = 20

    lesson_plan = generate_lesson_plan(
        query=query,
        outcomes=filtered_outcomes,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    if lesson_plan.get("success") is False:
        return {
            "success": False,
            "message": "Ders planı oluşturulamadı.",
            "error": lesson_plan
        }

    file_path = export_plan_to_pdf(
        plan=lesson_plan,
        filename_prefix="ders_plani"
    )

    return FileResponse(
        path=file_path,
        filename="ders_plani.pdf",
        media_type="application/pdf"
    )

@app.get("/export-adapted-plan-excel")
def export_adapted_plan_excel(
    query: str,
    support_need: str,
    week_count: int = 4,
    top_k: int = 5
):
    """
    Uyarlanmış ders planını oluşturur
    ve Excel dosyası olarak döndürür.
    """

    if week_count < 1 or week_count > 36:
        return {
            "success": False,
            "message": "Hafta sayısı 1 ile 36 arasında olmalı."
        }

    if not support_need.strip():
        return {
            "success": False,
            "message": "Eğitimsel destek ihtiyacı boş bırakılamaz."
        }

    context_result = build_context(
        query=query,
        top_k=top_k
    )

    if not context_result["success"]:
        return {
            "success": False,
            "message": "Müfredat henüz indekslenmemiş."
        }

    outcomes = extract_outcomes(
        context_result["context"]
    )

    filtered_outcomes = filter_outcomes_by_topic(
        outcomes=outcomes,
        topic=query
    )

    if not filtered_outcomes:
        return {
            "success": False,
            "message": "Bu konuya ait uygun kazanım bulunamadı."
        }

    source_page = 20

    adapted_plan = generate_adapted_plan(
        query=query,
        outcomes=filtered_outcomes,
        support_need=support_need,
        week_count=week_count,
        source_page=source_page,
        max_attempts=2
    )

    file_path = export_plan_to_excel(
        plan=adapted_plan,
        filename_prefix="uyarlanmis_ders_plani"
    )

    return FileResponse(
        path=file_path,
        filename="uyarlanmis_ders_plani.xlsx",
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

@app.get("/app")
def frontend_app():
    return FileResponse(
        "frontend/index.html"
    )


app.mount(
    "/frontend",
    StaticFiles(directory="frontend"),
    name="frontend"
)