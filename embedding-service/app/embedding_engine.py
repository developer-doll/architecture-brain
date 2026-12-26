from app.model_loader import get_model


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    model = get_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embeddings.tolist()