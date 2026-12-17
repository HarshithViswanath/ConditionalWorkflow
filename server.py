
"""
FastAPI server for College Assistant.

Run:
    uvicorn server:app --reload

Open:
    http://127.0.0.1:8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from college_assistant import build_graph, ask


# ---------- Application Startup ----------

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("\nInitializing College Assistant...")

    try:
        app.state.graph = build_graph(
            "academics_handbook.pdf",
            "fee_structure.pdf"
        )

        print("College Assistant initialized successfully!")

    except Exception as e:
        print(f"Initialization failed: {e}")
        raise

    yield

    print("College Assistant shutting down...")


# ---------- FastAPI Application ----------

app = FastAPI(
    title="College Assistant API",
    description="LangGraph-powered College RAG Assistant",
    version="1.0.0",
    lifespan=lifespan
)


# ---------- Request Model ----------

class Chat(BaseModel):

    programme: str = Field(
        default="BCA",
        min_length=1
    )

    message: str = Field(
        min_length=1
    )


# ---------- Health Check ----------

@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "service": "College Assistant API"
    }


# ---------- Chat API ----------

@app.post("/api/chat")
def chat(body: Chat):

    message = body.message.strip()
    programme = body.programme.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    if not programme:
        raise HTTPException(
            status_code=400,
            detail="Programme cannot be empty"
        )

    try:

        graph = app.state.graph

        result = ask(
            graph,
            programme,
            message
        )

        return {
            "answer": result["answer"],
            "route": result["route"]
        }

    except Exception as e:

        print(f"Chat API Error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to process your question"
        )


# ---------- Frontend Static Files ----------

app.mount(
    "/",
    StaticFiles(
        directory="static",
        html=True
    ),
    name="static"
)
