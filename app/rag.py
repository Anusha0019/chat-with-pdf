from dotenv import load_dotenv
load_dotenv()

import os
import base64
import fitz  # pymupdf
from PIL import Image
import io
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from groq import Groq
from app.config import (
    GROQ_API_KEY, CHROMA_DIR, EMBEDDING_MODEL,VISION_MODEL,
    LLM_MODEL, CHUNK_SIZE, CHUNK_OVERLAP
)

# Initialize models
embeddings = SentenceTransformerEmbeddings(model_name=EMBEDDING_MODEL)
groq_client = Groq(api_key=GROQ_API_KEY)

VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"


def pdf_page_to_base64(page) -> str:
    """Convert a single PDF page to a base64 encoded image string."""
    # Render page to image at 2x zoom for better quality
    mat = fitz.Matrix(2.0, 2.0)
    pix = page.get_pixmap(matrix=mat)
    
    # Convert to PIL Image then to base64
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


def extract_text_from_page_image(base64_image: str, page_num: int) -> str:
    """Send a page image to Groq Vision LLM and extract all content."""
    response = groq_client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    },
                    {
                        "type": "text",
                        "text": (
                            "You are a document parser. Extract ALL content from this page carefully:\n"
                            "1. Extract all text exactly as written\n"
                            "2. For tables: extract all rows and columns with their values\n"
                            "3. For charts/graphs: describe the type, title, axes, and key data points\n"
                            "4. For images/figures: describe what is shown and any labels or captions\n"
                            "5. For diagrams: explain the structure and what it represents\n"
                            "Output everything as clean readable text. Do not add commentary."
                        )
                    }
                ]
            }
        ],
        temperature=0.1,
        max_tokens=2000
    )
    return response.choices[0].message.content


def process_pdf(pdf_path: str, session_id: str) -> int:
    """
    Process PDF using vision — converts each page to image,
    extracts text+figures via Groq Vision, then stores in ChromaDB.
    """
    pdf_document = fitz.open(pdf_path)
    documents = []

    print(f"Processing {len(pdf_document)} pages with vision model...")

    for page_num in range(len(pdf_document)):
        page = pdf_document[page_num]
        print(f"  → Extracting page {page_num + 1}/{len(pdf_document)}...")

        # Convert page to base64 image
        base64_image = pdf_page_to_base64(page)

        # Extract all content via vision LLM
        page_text = extract_text_from_page_image(base64_image, page_num)

        if page_text.strip():
            documents.append(Document(
                page_content=page_text,
                metadata={
                    "page": page_num,
                    "page_number": page_num + 1,
                    "source": os.path.basename(pdf_path)
                }
            ))

    pdf_document.close()

    if not documents:
        return 0

    # Chunk the extracted content
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(documents)

    # Store in ChromaDB
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
        collection_name=session_id
    )

    print(f"✅ Done! Created {len(chunks)} chunks from {len(documents)} pages.")
    return len(chunks)


def answer_question(question: str, session_id: str) -> dict:
    """Retrieve relevant chunks and answer the question using Groq LLM."""
    vectorstore = Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=embeddings,
        collection_name=session_id
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    relevant_docs = retriever.invoke(question)

    if not relevant_docs:
        return {
            "answer": "No relevant content found in the document.",
            "sources": []
        }

    context = "\n\n".join([doc.page_content for doc in relevant_docs])
    sources = list(set([
        doc.metadata.get("page_number", "unknown")
        for doc in relevant_docs
    ]))

    response = groq_client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. Answer the user's question "
                    "using ONLY the context provided below. The context may include "
                    "descriptions of charts, figures, tables and diagrams extracted "
                    "from a PDF — use all of it to answer accurately.\n"
                    "If the answer is not in the context, say "
                    "'I could not find this in the document.'\n\n"
                    f"Context:\n{context}"
                )
            },
            {"role": "user", "content": question}
        ],
        temperature=0.2
    )

    return {
        "answer": response.choices[0].message.content,
        "sources": [f"Page {p}" for p in sorted(sources) if isinstance(p, int)]
    }