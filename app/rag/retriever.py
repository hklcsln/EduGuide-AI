import numpy as np

from app.rag.embedding_service import (
    create_embeddings,
    create_query_embedding
)


def semantic_search(query: str, chunks: list, top_k: int = 5):
    """
    Kullanıcı sorgusuna en yakın chunk'ları bulur.
    """

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    # Tüm chunk embedding'leri
    chunk_embeddings = create_embeddings(texts)

    # Kullanıcı sorgusunun embedding'i
    query_embedding = create_query_embedding(query)

    # Normalize embedding kullandığımız için
    # dot product = cosine similarity
    scores = np.dot(
        chunk_embeddings,
        query_embedding
    )

    # En yüksek skorlu sonuçları bul
    best_indexes = np.argsort(scores)[::-1][:top_k]

    results = []

    for index in best_indexes:

        chunk = chunks[index]

        results.append({
            "chunk_id": chunk["chunk_id"],
            "page": chunk["page"],
            "text": chunk["text"],
            "score": float(scores[index])
        })

    return results

def semantic_search_from_database(query: str, stored_chunks: list, top_k: int = 5):
    """
    SQLite'tan alınan kayıtlı embedding'ler üzerinde arama yapar.
    """

    if not stored_chunks:
        return []

    query_embedding = create_query_embedding(query)

    stored_embeddings = np.array([
        chunk["embedding"]
        for chunk in stored_chunks
    ])

    scores = np.dot(
        stored_embeddings,
        query_embedding
    )

    best_indexes = np.argsort(scores)[::-1][:top_k]

    results = []

    for index in best_indexes:
        chunk = stored_chunks[index]

        results.append({
            "chunk_id": chunk["chunk_id"],
            "page": chunk["page"],
            "text": chunk["text"],
            "score": float(scores[index])
        })

    return results

def rerank_results(query: str, results: list, top_k: int = 5):
    """
    Semantic search sonuçlarını sorgudaki önemli kelimelere göre
    tekrar sıralar.
    """

    query_words = [
        word.lower().strip(".,?!:;")
        for word in query.split()
        if len(word) >= 4
    ]

    topic_words = [
        word.lower().strip(".,?!:;")
        for word in query.split()
        if len(word) >= 5
    ]

    reranked = []

    for result in results:
        text_lower = result["text"].lower()

        keyword_matches = sum(
            1 for word in query_words
            if word in text_lower
        )

        topic_matches = sum(
            1 for word in topic_words
            if word in text_lower
        )

        final_score = (
            result["score"]
            + (keyword_matches * 0.03)
            + (topic_matches * 0.05)
)

        reranked.append({
            **result,
            "keyword_matches": keyword_matches,
            "final_score": final_score
        })

    reranked.sort(
        key=lambda item: item["final_score"],
        reverse=True
    )

    return reranked[:top_k]