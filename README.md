# EduGuide AI - Intelligent Teacher Assistant

EduGuide AI is an AI-powered teacher assistant based on Retrieval-Augmented Generation (RAG), designed to support teachers in working with curriculum documents more efficiently.

The system can analyze uploaded curriculum documents, answer curriculum-related questions, generate assessment questions based on learning outcomes, and support lesson planning processes.

## Features

- Upload and index curriculum documents in PDF format
- Semantic curriculum search using RAG
- Natural language question answering based on curriculum content
- Source page references in generated answers
- Streaming AI responses
- Multiple-choice question generation
- True/False question generation
- Weekly lesson plan generation
- Adapted lesson plans based on observed educational support needs
- Export lesson plans to Word, PDF, and Excel formats

## How It Works

1. The user uploads a curriculum document in PDF format.
2. Text is extracted from the document and divided into smaller chunks.
3. Embeddings are generated for each text chunk.
4. The text and embedding data are stored in a SQLite database.
5. Semantic search is performed based on the user's query.
6. The most relevant curriculum sections are retrieved and used as RAG context.
7. A local language model generates a response using the retrieved curriculum context.
8. The generated response is presented together with relevant source page information.

## Technologies Used

- Python
- FastAPI
- Microsoft Foundry Local
- Phi-4-mini
- Sentence Transformers
- multilingual-e5-small
- SQLite
- NumPy
- HTML
- CSS
- JavaScript
- python-docx
- ReportLab
- openpyxl

## RAG Architecture

EduGuide AI uses a Retrieval-Augmented Generation architecture to generate curriculum-grounded responses.

The basic workflow is:

PDF -> Text Extraction -> Chunking -> Embedding -> SQLite -> Semantic Search -> Context -> Local LLM -> Response

Instead of relying solely on the general knowledge of the language model, this architecture allows the system to retrieve relevant information from the uploaded curriculum and use it as context when generating responses.

## Assessment Tools

EduGuide AI can generate curriculum-based assessment materials, including:

- Multiple-choice questions
- True/False questions
- Correct answers
- Explanations

The generated content is based on learning outcomes extracted from the curriculum.

## Lesson Planning

The system can generate weekly lesson plans based on the selected topic, curriculum learning outcomes, and number of weeks.

EduGuide AI can also generate adapted lesson plans according to educational support needs observed by the teacher.

The adapted planning feature is intended solely for educational support purposes and is not designed for diagnosis.

## Local AI

The language model used by EduGuide AI runs locally through Microsoft Foundry Local.

This approach enables the project to explore the use of local language models together with Retrieval-Augmented Generation in educational technology applications.

## Project Structure

EduGuide-AI/

    app/
        export/
        llm/
        rag/
        database.py
        main.py

    frontend/
        images/
        index.html
        style.css
        app.js

    .gitignore
    test_foundry.py

## Project Goal

The main goal of EduGuide AI is to provide teachers with AI-powered tools that support curriculum analysis, assessment material generation, and lesson planning within a single application.

The project also demonstrates the integration of local language models, semantic search, document processing, and Retrieval-Augmented Generation within an educational technology application.
