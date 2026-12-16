from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader

from app.auth.dependencies import get_current_admin
import app.services.rag_service as rag_service_module

router = APIRouter(prefix="/knowledge", tags=["Knowledge management"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class TextKnowledgeUpload(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=200_000)


def add_to_knowledge(title: str, content: str, source_type: str, admin: dict):
    rag_instance = rag_service_module.rag_instance
    if rag_instance is None:
        raise HTTPException(status_code=503, detail="RAG index is still starting")
    characters = rag_instance.add_knowledge(title, content, source_type, str(admin["_id"]))
    return {"status": "indexed", "title": title, "characters": characters}


@router.post("/text")
def upload_text(payload: TextKnowledgeUpload, admin=Depends(get_current_admin)):
    return add_to_knowledge(payload.title.strip(), payload.text.strip(), "text", admin)


@router.post("/pdf")
async def upload_pdf(file: UploadFile = File(...), admin=Depends(get_current_admin)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF file")
    data = await file.read()
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="PDF must be between 1 byte and 10 MB")
    try:
        reader = PdfReader(BytesIO(data))
        content = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception as error:
        raise HTTPException(status_code=400, detail="The PDF could not be read") from error
    if not content:
        raise HTTPException(status_code=400, detail="No extractable text was found in this PDF")
    title = (file.filename or "Uploaded PDF").rsplit(".", 1)[0]
    return add_to_knowledge(title[:160], content[:200_000], "pdf", admin)
