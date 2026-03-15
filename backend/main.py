"""
Agent orchestrator: retrieve context from PDF, then stream OpenAI chat completion.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import OpenAI
from pydantic import BaseModel

from config import MAX_HISTORY_MESSAGES, OPENAI_API_KEY, OPENAI_MODEL, PDF_PATH, SYSTEM_PROMPT_TEMPLATE
from retriever import PDFRetriever
from bookings import (
    create_booking as do_create_booking,
    get_bookings,
    get_open_close,
    get_available_slots,
)

retriever: PDFRetriever | None = None
pdf_load_error: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global retriever, pdf_load_error
    pdf_load_error = None
    try:
        retriever = PDFRetriever(PDF_PATH)
    except Exception as e:
        retriever = None
        pdf_load_error = str(e)
        print(f"Warning: Could not load PDF index: {e}")
    yield
    retriever = None
    pdf_load_error = None


app = FastAPI(title="FAQ Chat API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500", "http://127.0.0.1:8080", "http://localhost:8080", "http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


def build_messages(context: str, history: list[ChatMessage], new_message: str) -> list[dict]:
    system = SYSTEM_PROMPT_TEMPLATE.format(context=context or "(No context available)")
    messages = [{"role": "system", "content": system}]
    for m in history[-MAX_HISTORY_MESSAGES:]:
        if m.role in ("user", "assistant") and m.content.strip():
            messages.append({"role": m.role, "content": m.content.strip()})
    messages.append({"role": "user", "content": new_message.strip()})
    return messages


def stream_chat(message: str, history: list[ChatMessage]):
    if not OPENAI_API_KEY:
        yield "Error: OPENAI_API_KEY is not set."
        return
    if not retriever:
        yield "Error: PDF could not be loaded. Check PDF_PATH and server logs."
        return

    context = retriever.get_relevant_context(message)
    messages = build_messages(context, history, message)
    client = OpenAI(api_key=OPENAI_API_KEY)

    try:
        stream = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            stream=True,
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except Exception as e:
        yield f"Error: {str(e)}"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "pdf_loaded": retriever is not None,
        "pdf_path": PDF_PATH,
        "pdf_error": pdf_load_error,
    }


@app.post("/chat")
def chat(request: ChatRequest):
    return StreamingResponse(
        stream_chat(request.message, request.history),
        media_type="text/plain; charset=utf-8",
    )


# --- Restaurant & bookings API ---


class CreateBookingRequest(BaseModel):
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    guest_name: str = "Guest"
    party_size: int = 1
    duration_minutes: int | None = None


@app.get("/api/restaurant/hours")
def restaurant_hours():
    open_t, close_t = get_open_close()
    return {"open": open_t, "close": close_t}


@app.get("/api/restaurant/slots")
def available_slots(
    date: str = Query(..., description="YYYY-MM-DD"),
    duration_minutes: int | None = Query(None),
):
    slots = get_available_slots(date, duration_minutes)
    return {"date": date, "slots": slots}


@app.get("/api/bookings")
def list_bookings(
    date: str | None = Query(None, description="YYYY-MM-DD"),
    from_date: str | None = Query(None),
    to_date: str | None = Query(None),
):
    if date:
        bookings = get_bookings(date=date)
    elif from_date and to_date:
        bookings = get_bookings(from_date=from_date, to_date=to_date)
    else:
        bookings = get_bookings()
    return {"bookings": bookings}


@app.post("/api/bookings")
def create_booking_endpoint(body: CreateBookingRequest):
    result = do_create_booking(
        date=body.date,
        start_time=body.start_time,
        guest_name=body.guest_name,
        party_size=body.party_size,
        duration_minutes=body.duration_minutes,
    )
    if isinstance(result, str):
        raise HTTPException(status_code=400, detail=result)
    return result
