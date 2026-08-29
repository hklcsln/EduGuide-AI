from sentence_transformers import SentenceTransformer


# Kullanacağımız yerel embedding modeli
MODEL_NAME = "intfloat/multilingual-e5-small"


# Modeli bir kez yükle
model = SentenceTransformer(MODEL_NAME)


def create_embeddings(texts: list[str]):
    """
    Verilen metinlerin embedding vektörlerini oluşturur.
    """

    # E5 modellerinde dokümanlar için passage: kullanıyoruz.
    passages = [
        f"passage: {text}"
        for text in texts
    ]

    embeddings = model.encode(
        passages,
        normalize_embeddings=True
    )

    return embeddings


def create_query_embedding(query: str):
    """
    Kullanıcının sorusunun embedding vektörünü oluşturur.
    """

    query_text = f"query: {query}"

    embedding = model.encode(
        query_text,
        normalize_embeddings=True
    )

    return embedding