from app.database import get_all_chunks

from app.rag.retriever import (
    semantic_search_from_database,
    rerank_results
)


def filter_outcomes_by_topic(
    query: str,
    text: str
) -> str:
    """
    Bazı bilinen konularda context içindeki
    daha alakalı satırları seçmeye çalışır.
    """

    query_lower = query.lower()

    topic_keywords = []

    if "algoritma" in query_lower:
        topic_keywords = [
            "algoritma",
            "akış şeması",
            "hata ayık",
            "test ederek"
        ]

    # Konuya özel filtre yoksa
    # metni değiştirmeden döndür.
    if not topic_keywords:
        return text

    lines = text.splitlines()

    filtered_lines = []

    for line in lines:

        line_lower = line.lower()

        if any(
            keyword in line_lower
            for keyword in topic_keywords
        ):
            filtered_lines.append(
                line.strip()
            )

    # İlgili satırlar bulunduysa onları kullan.
    if filtered_lines:
        return "\n".join(
            filtered_lines
        )

    # Hiç eşleşme bulunmazsa
    # orijinal metni koru.
    return text


def limit_chunk_text(
    text: str,
    max_chars: int = 1000
) -> str:
    """
    Tek bir RAG parçasının modele gönderilen
    uzunluğunu sınırlar.

    Tüm kaynakların korunmasını sağlar;
    yalnızca her kaynağın kendi metni kısaltılır.
    """

    if len(text) <= max_chars:
        return text

    return text[:max_chars]


def build_context(
    query: str,
    top_k: int = 5
):
    """
    SQLite'taki embeddinglerden en alakalı
    parçaları bulur ve LLM için context oluşturur.
    """

    stored_chunks = get_all_chunks()

    if not stored_chunks:
        return {
            "success": False,
            "context": "",
            "sources": []
        }

    # Önce daha geniş aday havuzu buluyoruz.
    candidate_count = max(
        top_k * 2,
        10
    )

    candidates = (
        semantic_search_from_database(
            query=query,
            stored_chunks=stored_chunks,
            top_k=candidate_count
        )
    )

    # Adayları anahtar kelime eşleşmeleriyle
    # tekrar sıralıyoruz.
    results = rerank_results(
        query=query,
        results=candidates,
        top_k=top_k
    )

    context_parts = []

    sources = []

    for result in results:

        filtered_text = (
            filter_outcomes_by_topic(
                query=query,
                text=result["text"]
            )
        )

        # Her kaynağı ayrı ayrı kısalt.
        # Böylece son sıradaki kaynak da
        # context içerisinde kalır.
        filtered_text = limit_chunk_text(
            text=filtered_text,
            max_chars=1000
        )

        context_parts.append(
            f"""
--- Kaynak ---
Sayfa: {result["page"]}
Chunk ID: {result["chunk_id"]}

{filtered_text}
""".strip()
        )

        sources.append(
            {
                "chunk_id": result["chunk_id"],
                "page": result["page"],
                "score": result["score"]
            }
        )

    context = "\n\n".join(
        context_parts
    )

    return {
        "success": True,
        "context": context,
        "sources": sources
    }