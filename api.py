from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from access import authenticate, set_role
from agent.agent import ask_with_citations
from vision.schemas import Reponse


class UTF8JSONResponse(JSONResponse):
    media_type = "application/json; charset=utf-8"


app = FastAPI(title="MaintiDoc API", version="0.1",
              default_response_class=UTF8JSONResponse)


class AskIn(BaseModel):
    question: str
    thread_id: str = "default"


class Citation(BaseModel):
    source: str
    page: int
    passage: str


class AskOut(BaseModel):
    answer: str
    pages: list[int]
    images: list[str]
    tools: list[str]
    citations: list[Citation] = Field(default_factory=list)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskOut)
def ask_endpoint(body: AskIn, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    text, pages, images, tools, citations = ask_with_citations(
        body.question, thread_id=f"{user['user']}:{body.thread_id}")
    return AskOut(answer=text, pages=pages, images=images, tools=tools, citations=citations)


@app.post("/analyze", response_model=Reponse)
def analyze_endpoint(photo: UploadFile = File(...), question: str = Form(...),
                     x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])

    from pathlib import Path
    from tempfile import TemporaryDirectory
    from PIL import Image, UnidentifiedImageError
    from vision.photo import answer

    with TemporaryDirectory() as directory:
        path = Path(directory) / "photo.jpg"
        try:
            with Image.open(photo.file) as image:
                image.convert("RGB").save(path, format="JPEG")
        except (UnidentifiedImageError, OSError, ValueError):
            raise HTTPException(status_code=400, detail="Image illisible")
        return answer(path, question).model_dump()



@app.get("/equipment/{equipment_id}/history")
def equipment_history(equipment_id: str, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    from workflow_ticket import call
    return call("get_equipment_history", equipment_id=equipment_id)


@app.get("/equipment/{equipment_id}/tickets")
def equipment_tickets(equipment_id: str, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    from workflow_ticket import call
    return call("get_open_tickets", equipment_id=equipment_id)
