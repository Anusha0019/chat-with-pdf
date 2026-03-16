import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.rag import process_pdf, answer_question

app = FastAPI(
    title="Chat with PDF",
    description="Upload a PDF and ask questions about it",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Track processing status per session
processing_status = {}


class QuestionRequest(BaseModel):
    session_id: str
    question: str


def process_in_background(file_path: str, session_id: str):
    """Run PDF processing in background and update status."""
    try:
        processing_status[session_id] = {"status": "processing", "chunks": 0}
        chunk_count = process_pdf(file_path, session_id)
        processing_status[session_id] = {"status": "done", "chunks": chunk_count}
    except Exception as e:
        processing_status[session_id] = {"status": "error", "message": str(e)}


@app.get("/")
def root():
    return {"message": "Chat with PDF API is running 🚀"}


@app.post("/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload a PDF and start processing it in the background."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    session_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{session_id}.pdf")

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Start processing in background — no timeout issues
    background_tasks.add_task(process_in_background, file_path, session_id)

    return {
        "message": "PDF uploaded. Processing started.",
        "session_id": session_id
    }


@app.get("/status/{session_id}")
def check_status(session_id: str):
    """Check if PDF processing is complete."""
    status = processing_status.get(session_id)
    if not status:
        raise HTTPException(status_code=404, detail="Session not found.")
    return status


@app.post("/chat")
def chat(request: QuestionRequest):
    """Ask a question about the uploaded PDF."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    # Check if still processing
    status = processing_status.get(request.session_id, {})
    if status.get("status") == "processing":
        raise HTTPException(status_code=400, detail="PDF is still being processed. Please wait.")
    if status.get("status") == "error":
        raise HTTPException(status_code=500, detail=f"Processing failed: {status.get('message')}")

    result = answer_question(request.question, request.session_id)
    return result