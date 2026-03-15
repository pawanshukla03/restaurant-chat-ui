"""
Embed PDF chunks with OpenAI and retrieve relevant context for a query.
"""
import numpy as np
from openai import OpenAI

from config import CHUNK_OVERLAP, CHUNK_SIZE, OPENAI_API_KEY, TOP_K_CHUNKS
from pdf_loader import chunk_text, load_pdf_text

EMBEDDING_MODEL = "text-embedding-3-small"


def get_embedding(client: OpenAI, text: str) -> list[float]:
    resp = client.embeddings.create(model=EMBEDDING_MODEL, input=text.strip())
    return resp.data[0].embedding


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    a = np.array(a, dtype=float)
    b = np.array(b, dtype=float)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


class PDFRetriever:
    def __init__(self, pdf_path: str):
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.chunks: list[str] = []
        self.embeddings: np.ndarray | None = None
        self._build_index(pdf_path)

    def _build_index(self, pdf_path: str) -> None:
        text = load_pdf_text(pdf_path)
        self.chunks = chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        if not self.chunks:
            return
        vecs = [get_embedding(self.client, c) for c in self.chunks]
        self.embeddings = np.array(vecs, dtype=float)

    def get_relevant_context(self, query: str, top_k: int = TOP_K_CHUNKS) -> str:
        if not self.chunks or self.embeddings is None:
            return ""
        q_embedding = np.array(
            get_embedding(self.client, query), dtype=float
        ).reshape(1, -1)
        sims = np.dot(self.embeddings, q_embedding.T).flatten()
        top_indices = np.argsort(sims)[::-1][:top_k]
        return "\n\n---\n\n".join(self.chunks[i] for i in top_indices)
