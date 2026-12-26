from fastapi import FastAPI, HTTPException

from app.embedding_engine import generate_embeddings
from app.schemas import EmbeddingRequest, EmbeddingResponse

app = FastAPI(title="Architecture Brain Embedding Service")


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/embeddings", response_model=EmbeddingResponse)
def create_embeddings(request: EmbeddingRequest):

    try:
        embeddings = generate_embeddings(request.texts)

        return EmbeddingResponse(
            model="all-MiniLM-L6-v2",
            dimensions=384,
            embeddings=embeddings
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )