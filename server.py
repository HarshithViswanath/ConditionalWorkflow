"""FastAPI server: serves the web UI and exposes the LangGraph assistant at /api/chat.
Run:  uvicorn server:app --reload   then open http://127.0.0.1:8000
"""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from college_assistant import build_graph, ask

app = FastAPI()
graph = build_graph("academics_handbook.pdf", "fee_structure.pdf")  # built once at startup


class Chat(BaseModel):
    programme: str = "BCA"
    message: str


@app.post("/api/chat")
def chat(body: Chat):
    text = body.message.strip()
    if not text:
        raise HTTPException(400, "Message is empty")
    try:
        out = ask(graph, body.programme, text)
    except Exception as e:  # missing GROQ_API_KEY, network, etc.
        raise HTTPException(500, str(e))
    return {"answer": out["answer"], "route": out["route"]}


app.mount("/", StaticFiles(directory="static", html=True), name="static")