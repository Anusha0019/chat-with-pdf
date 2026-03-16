# 📄 Chat with PDF — Vision-Enabled RAG Pipeline

A production-style AI application that lets you upload any PDF and ask questions about it — including content from **images, tables, charts, and diagrams** — powered by a vision-enabled Retrieval-Augmented Generation (RAG) pipeline.

> Most RAG tutorials only handle plain text. This project uses a **vision LLM to process each page as an image**, making it capable of understanding figures, diagrams, and complex layouts that text extraction would miss.

---

## 🏗️ Architecture
```
PDF Upload
    │
    ▼
Convert each page → Image (PyMuPDF)
    │
    ▼
Groq Vision LLM (Llama 4 Scout)
→ Extracts text, tables, figures, diagrams per page
    │
    ▼
LangChain Text Splitter → Chunks
    │
    ▼
Sentence Transformers → Embeddings
    │
    ▼
ChromaDB → Vector Store
    │
    ▼
User Question
    │
    ▼
Semantic Retrieval (Top 4 chunks)
    │
    ▼
Groq LLM (Llama 3.3 70B) → Answer with page sources
```

---

## ✨ Features

- 📸 **Vision-enabled** — reads text, tables, charts, figures and diagrams
- ⚡ **Fast responses** — powered by Groq's ultra-fast LLM inference
- 🔍 **Semantic search** — finds relevant content even if you don't use exact words
- 📖 **Source citations** — every answer includes the page numbers it came from
- 🔄 **Background processing** — upload doesn't block, polls until ready
- 💬 **Chat interface** — multi-turn conversation UI via Streamlit
- 🐳 **Docker ready** — containerized for easy deployment

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI + Python |
| Vision Extraction | Groq Llama 4 Scout (vision) |
| LLM Answering | Groq Llama 3.3 70B |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) |
| Vector Store | ChromaDB (local) |
| PDF Processing | PyMuPDF |
| Frontend UI | Streamlit |
| Containerization | Docker |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- A free [Groq API key](https://console.groq.com)

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/chat-with-pdf.git
cd chat-with-pdf
```

### 2. Create virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
```bash
cp .env.example .env
```
Open `.env` and add your Groq API key:
```
GROQ_API_KEY=your_groq_api_key_here
```

### 5. Run the application

**Terminal 1 — Start the backend:**
```bash
uvicorn app.main:app --reload
```

**Terminal 2 — Start the frontend:**
```bash
streamlit run streamlit_app.py
```

Open your browser at **http://localhost:8501**

---

## 📁 Project Structure
```
chat-with-pdf/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes
│   ├── rag.py           # RAG pipeline logic
│   └── config.py        # Configuration & model settings
├── streamlit_app.py     # Streamlit frontend UI
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── .gitignore
└── README.md
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/upload` | Upload a PDF, starts background processing |
| `GET` | `/status/{session_id}` | Check processing status |
| `POST` | `/chat` | Ask a question about the uploaded PDF |
| `GET` | `/docs` | Auto-generated Swagger UI |

### Example Usage

**Upload a PDF:**
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@your_document.pdf"
```

**Ask a question:**
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "your-session-id", "question": "What is the main topic?"}'
```

---

## ⚙️ Configuration

All settings are in `app/config.py`:

| Setting | Default | Description |
|---|---|---|
| `EMBEDDING_MODEL` | all-MiniLM-L6-v2 | Sentence transformer model |
| `LLM_MODEL` | llama-3.3-70b-versatile | Groq model for answering |
| `VISION_MODEL` | llama-4-scout-17b | Groq model for page extraction |
| `CHUNK_SIZE` | 500 | Characters per chunk |
| `CHUNK_OVERLAP` | 50 | Overlap between chunks |

---

## 💡 Why Vision-Enabled RAG?

Standard RAG pipelines use text extraction (PyPDF, pdfplumber) which:
- ❌ Completely misses content inside images
- ❌ Breaks on complex table layouts
- ❌ Cannot read charts, graphs or diagrams
- ❌ Fails on scanned PDFs

This project renders each page as a high-resolution image and passes it to a vision LLM, which:
- ✅ Reads all text including headers and footnotes
- ✅ Extracts table data row by row
- ✅ Describes charts and graphs with their data points
- ✅ Interprets diagrams and figures
- ✅ Works on scanned PDFs






---

