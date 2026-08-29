import fitz


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    PDF'nin tamamındaki metni çıkarır.
    """

    pdf = fitz.open(pdf_path)

    text = ""

    for page_number, page in enumerate(pdf, start=1):

        page_text = page.get_text()

        text += f"\n--- Sayfa {page_number} ---\n"
        text += page_text

    pdf.close()

    return text


def extract_pages_from_pdf(pdf_path: str):
    """
    PDF'yi sayfa sayfa okur.
    """

    pdf = fitz.open(pdf_path)

    pages = []

    for page_number, page in enumerate(pdf, start=1):

        text = page.get_text()

        if text.strip():

            pages.append({
                "page": page_number,
                "text": text.strip()
            })

    pdf.close()

    return pages


def create_chunks(pages, chunk_size=1500, overlap=200):
    """
    Sayfalardan RAG için metin parçaları oluşturur.
    """

    chunks = []

    chunk_id = 1

    for page in pages:

        text = page["text"]
        page_number = page["page"]

        start = 0

        while start < len(text):

            end = start + chunk_size

            chunk_text = text[start:end]

            chunks.append({
                "chunk_id": chunk_id,
                "page": page_number,
                "text": chunk_text
            })

            chunk_id += 1

            start += chunk_size - overlap

    return chunks