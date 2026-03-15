# FAQ Chat UI

Web chat UI connected to an agent that answers questions using a local PDF (Harvest Table FAQ). The backend retrieves relevant context from the PDF via embeddings, then streams answers from OpenAI.

## Prerequisites

- Python 3.10+
- PDF file in this folder: `Harvest Table — Frequently Asked Questions (FAQ).pdf`
- OpenAI API key (set as `OPENAI_API_KEY`)

## Backend (Python)

1. Create a virtual environment and install dependencies:

```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

2. Set your OpenAI API key:

```bash
set OPENAI_API_KEY=sk-your-key-here
# export OPENAI_API_KEY=sk-your-key-here   # macOS/Linux
```

3. Optional: override PDF path (default is the FAQ file in the project folder, e.g. `Restaurant chat-ui`):

```bash
set PDF_PATH=C:\path\to\your\file.pdf
```

4. Run the API (localhost only):

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Check health: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

## Frontend

The UI must be served over HTTP (not opened as `file://`) so it can call the backend.

From the **project folder** (parent of `backend`, e.g. `Restaurant chat-ui`):

```bash
# Python
python -m http.server 8080

# Or Node
npx serve . -p 8080
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080) (or the port you used). CORS is allowed for `localhost` and `127.0.0.1` on common dev ports.

## Flow

1. User types a question and sends.
2. Backend embeds the question, retrieves top chunks from the PDF index, and builds a prompt with context + chat history + new message.
3. OpenAI streams the reply; the UI shows it word-by-word.
4. Conversation history is sent with each request for follow-up questions.

## Project layout

- `index.html`, `styles.css`, `app.js` — chat UI (FAQ Assistant).
- `backend/` — FastAPI app:
  - `main.py` — `/chat` (streaming) and `/health`.
  - `pdf_loader.py` — load PDF, chunk text.
  - `retriever.py` — embed chunks (OpenAI), in-memory vector search.
  - `config.py` — `PDF_PATH`, `OPENAI_API_KEY`, chunk/API settings.
