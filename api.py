from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from access import authenticate, set_role
from agent.agent import ask


class UTF8JSONResponse(JSONResponse):
    media_type = "application/json; charset=utf-8"


app = FastAPI(title="MaintiDoc API", version="0.1",
              default_response_class=UTF8JSONResponse)


class AskIn(BaseModel):
    question: str
    thread_id: str = "default"


class AskOut(BaseModel):
    answer: str
    pages: list[int]
    images: list[str]
    tools: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskOut)
def ask_endpoint(body: AskIn, x_api_key: str = Header(default="")):
    user = authenticate(x_api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Cle invalide")
    set_role(user["role"])
    text, pages, images, tools = ask(body.question, thread_id=f"{user['user']}:{body.thread_id}")
    return AskOut(answer=text, pages=pages, images=images, tools=tools)

