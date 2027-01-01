from typing import Literal
from uuid import UUID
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


class DraftIn(BaseModel):
    equipment_id: str
    probleme: str


class DraftDecision(BaseModel):
    decision: Literal["oui", "non"]


@app.post("/ticket-drafts")
def prepare_ticket(body: DraftIn, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    from uuid import uuid4
    from workflow_ticket import app as workflow

    draft_id = str(uuid4())
    cfg = {"configurable": {"thread_id": f"{user['user']}:{draft_id}"}}
    result = workflow.invoke({"user": user["user"], "equipment_id": body.equipment_id,
                              "probleme": body.probleme}, cfg)
    interrupts = result.get("__interrupt__", [])
    if not interrupts:
        raise HTTPException(status_code=409, detail="Brouillon indisponible")
    return {"draft_id": draft_id, **interrupts[0].value}


@app.post("/ticket-drafts/{draft_id}/decision")
def decide_ticket(draft_id: UUID, body: DraftDecision, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    from langgraph.types import Command
    from workflow_ticket import app as workflow

    cfg = {"configurable": {"thread_id": f"{user['user']}:{draft_id}"}}
    state = workflow.get_state(cfg)
    if not state.next:
        raise HTTPException(status_code=409, detail="Brouillon absent ou deja traite")
    result = workflow.invoke(Command(resume=body.decision), cfg)
    return {"resultat": result.get("resultat")}
